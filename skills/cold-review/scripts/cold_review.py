#!/usr/bin/env python3
"""Concurrent read-only runner for external CLIs in cold-review and dual-plan.

When `~/.cold-review-auto` exists, discovers installed CLIs among `claude`,
`codex`, and `agy`, skips `--me`, and runs the rest in parallel with hard
read-only flags, stdin delivery, recursion protection, and process-group
timeout cleanup. When `~/.cold-review-auto` is absent, exits 0 without scanning.

Usage:
  python3 cold_review.py --workspace DIR --packet FILE --me claude|codex|agy|none
      [--out FILE] [--timeout MINUTES]

Exit codes:
  0  External CLIs disabled (`~/.cold-review-auto` absent) or >= 1 CLI succeeded.
  1  Unusable path, invalid timeout, empty packet, or I/O error.
  2  Command-line usage error (argparse).
  3  `~/.cold-review-auto` exists, but zero external CLIs returned a report.
  5  Recursion guard triggered (`COLD_REVIEW_ACTIVE` is already set).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import math
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator, Sequence
from typing import Optional

ACTIVE_ENV = "COLD_REVIEW_ACTIVE"
SENTINEL_NAME = ".cold-review-auto"

DEFAULT_TIMEOUT_MINUTES = 10.0
HEARTBEAT_SECONDS = 60.0
TERMINATION_GRACE_SECONDS = 3.0
ERROR_TAIL_CHARS = 1000

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NO_RESULTS = 3
EXIT_RECURSION = 5

SUPPORTED_CLIS = ("claude", "codex", "agy")
POSIX_EXTRA_BIN_DIRS = ("/opt/homebrew/bin", "/usr/local/bin")
NESTED_SESSION_VARS = (
    "ANTIGRAVITY_AGENT",
    "ANTIGRAVITY_CONVERSATION_ID",
    "CLAUDECODE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CODEX_THREAD_ID",
    "CODEX_CI",
    "CODEX_SANDBOX",
)

CLAUDE_TOOLS = "Read,Grep,Glob"
# Explicit deny lets headless agy continue with read/search tools instead of
# aborting when an unapproved write or command tool is requested.
AGY_READONLY_SETTINGS = (
    '{"agentMode":"","toolPermission":"request-review","permissions":{"deny":'
    '["write_file(*)","command(*)","mcp(*)","read_url(*)","execute_url(*)"]}}'
)

_ACTIVE_PROCS_LOCK = threading.Lock()
_ACTIVE_PROCS: set[subprocess.Popen[bytes]] = set()


class ColdReviewError(RuntimeError):
    """Raised when paths, packet input, or timeout options are unusable."""


class _SignalInterruptError(BaseException):
    """Internal exception raised by SIGINT/SIGTERM handlers for fast cleanup."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"terminated by signal {signum}")
        self.signum = signum


@dataclasses.dataclass(frozen=True)
class ReviewerResult:
    """Outcome of running one external CLI reviewer."""

    label: str
    status: str  # "ok" or "failed"
    output: str
    reason: str = ""
    seconds: float = 0.0


def resolve_executable(cli_name: str) -> Optional[str]:
    """Locate a supported CLI binary via PATH or common POSIX bin directories."""
    found = shutil.which(cli_name)
    if found is not None:
        return os.path.abspath(found)
    if os.name == "posix":
        home = pathlib.Path.home()
        candidates = [home / ".local" / "bin" / cli_name, home / ".claude" / "local" / cli_name]
        candidates.extend(pathlib.Path(directory) / cli_name for directory in POSIX_EXTRA_BIN_DIRS)
        for candidate in candidates:
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    return None


def discover_clis(exclude: Optional[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """Return `(targets, not_found)` for installed CLIs in SUPPORTED_CLIS."""
    targets: list[tuple[str, str]] = []
    not_found: list[str] = []
    for cli_name in SUPPORTED_CLIS:
        if cli_name == exclude:
            continue
        executable = resolve_executable(cli_name)
        if executable is not None:
            targets.append((cli_name, executable))
        else:
            not_found.append(cli_name)
    return targets, not_found


def _build_cli_command(
    cli: str,
    executable: str,
    cwd: pathlib.Path,
    codex_output_file: Optional[pathlib.Path],
) -> list[str]:
    """Build the hard read-only argv expecting packet text on stdin."""
    if cli == "claude":
        return [
            executable, "-p", "--no-session-persistence", "--strict-mcp-config",
            "--tools", CLAUDE_TOOLS, "--allowedTools", CLAUDE_TOOLS,
        ]
    if cli == "codex":
        return [
            executable, "exec", "--sandbox", "read-only", "--ephemeral",
            "--skip-git-repo-check", "--color", "never", "-C", str(cwd),
            "-o", str(codex_output_file), "-",
        ]
    return [
        executable, "--input-format", "text", "--disable-slash-commands",
        "--settings", AGY_READONLY_SETTINGS,
    ]


def _signal_group(group_id: int, signal_number: int) -> bool:
    """Send a signal to a POSIX process group; return whether live members remain."""
    try:
        os.killpg(group_id, signal_number)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _terminate_tree(proc: subprocess.Popen[bytes]) -> None:
    """Terminate a child process and its POSIX process group."""
    if os.name != "posix":
        try:
            proc.kill()
        except OSError:
            pass
        return
    _signal_group(proc.pid, signal.SIGTERM)
    deadline = time.monotonic() + TERMINATION_GRACE_SECONDS
    while time.monotonic() < deadline:
        proc.poll()
        if not _signal_group(proc.pid, 0):
            return
        time.sleep(0.05)
    _signal_group(proc.pid, signal.SIGKILL)


def _terminate_all_active() -> None:
    """Terminate every currently tracked child process tree."""
    with _ACTIVE_PROCS_LOCK:
        procs = list(_ACTIVE_PROCS)
    for proc in procs:
        _terminate_tree(proc)


def _run_one_reviewer(
    cli: str,
    executable: str,
    packet: str,
    cwd: pathlib.Path,
    timeout_seconds: float,
) -> ReviewerResult:
    """Execute one discovered CLI with hard read-only isolation."""
    codex_tmp: Optional[pathlib.Path] = None
    if cli == "codex":
        fd, tmp_name = tempfile.mkstemp(prefix="cold-review-codex-", suffix=".md")
        os.close(fd)
        codex_tmp = pathlib.Path(tmp_name)

    started = time.monotonic()
    cmd = _build_cli_command(cli, executable, cwd, codex_tmp)
    env = dict(os.environ)
    for key in NESTED_SESSION_VARS:
        env.pop(key, None)
    env[ACTIVE_ENV] = "1"
    stdin_bytes = packet.encode("utf-8")

    try:
        try:
            with subprocess.Popen(
                cmd,
                cwd=str(cwd),
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=(os.name == "posix"),
            ) as proc:
                with _ACTIVE_PROCS_LOCK:
                    _ACTIVE_PROCS.add(proc)
                try:
                    stdout, stderr = proc.communicate(stdin_bytes, timeout=timeout_seconds)
                    exit_code: Optional[int] = proc.returncode
                except subprocess.TimeoutExpired:
                    _terminate_tree(proc)
                    exit_code = None
                    try:
                        stdout, stderr = proc.communicate(timeout=1)
                    except subprocess.TimeoutExpired as err:
                        stdout = b"" if err.stdout is None else err.stdout
                        stderr = b"" if err.stderr is None else err.stderr
                except BaseException:
                    _terminate_tree(proc)
                    raise
                finally:
                    with _ACTIVE_PROCS_LOCK:
                        _ACTIVE_PROCS.discard(proc)
        except OSError as err:
            return ReviewerResult(cli, "failed", "", f"failed to start {cli}: {err}", time.monotonic() - started)

        elapsed = time.monotonic() - started
        stdout_text = stdout.decode("utf-8", "replace").strip()
        stderr_text = stderr.decode("utf-8", "replace").strip()
        output = stdout_text
        if codex_tmp is not None and codex_tmp.is_file() and exit_code == 0:
            output = codex_tmp.read_text(encoding="utf-8", errors="replace").strip()

        if exit_code == 0 and output:
            return ReviewerResult(cli, "ok", output, seconds=elapsed)

        if exit_code is None:
            reason = f"timed out after {timeout_seconds / 60.0:g} minutes"
        elif exit_code == 0:
            reason = "empty output"
        else:
            reason = f"exit status {exit_code}"
        details = (stderr_text or stdout_text)[-ERROR_TAIL_CHARS:]
        if details:
            reason = f"{reason}: {details}"
        return ReviewerResult(cli, "failed", "", reason, elapsed)
    finally:
        if codex_tmp is not None:
            try:
                codex_tmp.unlink()
            except OSError:
                pass


def iter_reviewer_results(
    targets: Sequence[tuple[str, str]],
    packet: str,
    cwd: pathlib.Path,
    timeout_minutes: float,
) -> Iterator[ReviewerResult]:
    """Run all targets concurrently and yield each result as it finishes."""
    timeout_seconds = timeout_minutes * 60.0
    started = time.monotonic()
    next_heartbeat = started + HEARTBEAT_SECONDS

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=len(targets))
    try:
        pending = {
            executor.submit(_run_one_reviewer, cli, exe, packet, cwd, timeout_seconds): cli
            for cli, exe in targets
        }
        while pending:
            wait_for = max(0.0, next_heartbeat - time.monotonic())
            done, _ = concurrent.futures.wait(
                pending, timeout=wait_for, return_when=concurrent.futures.FIRST_COMPLETED
            )
            for future in done:
                cli = pending.pop(future)
                try:
                    yield future.result()
                except Exception as err:  # Top-level worker isolation.
                    yield ReviewerResult(cli, "failed", "", f"unexpected error: {err}")
            if pending and time.monotonic() >= next_heartbeat:
                elapsed = int(time.monotonic() - started)
                names = ", ".join(pending.values())
                print(
                    f"[cold-review] {elapsed}s elapsed; still waiting on: {names} "
                    f"(timeout {timeout_minutes:g}m); do not re-dispatch.",
                    file=sys.stderr,
                    flush=True,
                )
                next_heartbeat = time.monotonic() + HEARTBEAT_SECONDS
    except BaseException:
        _terminate_all_active()
        executor.shutdown(wait=False)
        raise
    else:
        executor.shutdown(wait=True)


def _format_block(result: ReviewerResult) -> str:
    """Format one reviewer outcome as a delimited report section."""
    header = f"=== Reviewer: {result.label} (status: {result.status}, {result.seconds:.0f}s) ==="
    body = result.output if result.status == "ok" else f"Reason: {result.reason}"
    return f"{header}\n{body}\n"


def _read_packet(packet_arg: str) -> str:
    """Read UTF-8 packet text from a file path or standard input (`-`)."""
    if packet_arg == "-":
        text = sys.stdin.buffer.read().decode("utf-8", "replace")
    else:
        path = pathlib.Path(packet_arg)
        if not path.is_file():
            raise ColdReviewError(f"{packet_arg}: not a regular file")
        data = path.read_bytes()
        if b"\x00" in data:
            raise ColdReviewError(f"{packet_arg}: binary file is not supported")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as err:
            raise ColdReviewError(f"{packet_arg}: not valid UTF-8 text") from err
    if not text.strip():
        raise ColdReviewError("packet content is empty")
    return text


def run_review(args: argparse.Namespace) -> int:
    """Validate inputs, check `~/.cold-review-auto`, and dispatch external CLIs.

    Args:
        args: Parsed CLI arguments.

    Returns:
        EXIT_OK when disabled or >= 1 CLI succeeds; EXIT_NO_RESULTS otherwise.

    Raises:
        ColdReviewError: Workspace, timeout, output path, or packet is invalid.
    """
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.is_dir():
        raise ColdReviewError(f"workspace directory does not exist: {workspace}")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ColdReviewError("--timeout must be a finite positive number of minutes")
    out_path = pathlib.Path(args.out) if args.out is not None else None
    if out_path is not None and not out_path.parent.is_dir():
        raise ColdReviewError(f"output parent directory does not exist: {out_path.parent}")
    packet = _read_packet(args.packet)

    if not (pathlib.Path.home() / SENTINEL_NAME).is_file():
        notice = f"Finished: external CLIs disabled (~/{SENTINEL_NAME} is absent).\n"
        if out_path is not None:
            with out_path.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(f"# External Reviewer Reports\n\n{notice}")
        sys.stdout.write(notice)
        return EXIT_OK

    exclude = None if args.me == "none" else args.me
    targets, not_found = discover_clis(exclude=exclude)
    lines = [
        "# External Reviewer Reports",
        "",
        f"Running: {', '.join(cli for cli, _ in targets) if targets else 'none'}",
    ]
    if exclude is not None:
        lines.append(f"Skipped (self): {exclude}")
    if not_found:
        lines.append(f"Not found: {', '.join(not_found)}")
    header = "\n".join(lines) + "\n\n"

    if not targets:
        summary = "Finished: 0 of 0 external CLIs returned a report (no other supported CLI installed).\n"
        if out_path is not None:
            with out_path.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(header + summary)
        sys.stdout.write(header + summary)
        return EXIT_NO_RESULTS

    succeeded = 0
    report_handle = (
        out_path.open("w", encoding="utf-8", newline="\n") if out_path is not None else sys.stdout
    )
    try:
        report_handle.write(header)
        report_handle.flush()
        for result in iter_reviewer_results(targets, packet, workspace, args.timeout):
            if result.status == "ok":
                succeeded += 1
            report_handle.write(_format_block(result) + "\n")
            report_handle.flush()
            if out_path is not None:
                print(f"{result.label}: {result.status}", flush=True)
        summary = f"Finished: {succeeded} of {len(targets)} external CLI(s) returned a report.\n"
        report_handle.write(summary)
        report_handle.flush()
    finally:
        if out_path is not None:
            report_handle.close()
    if out_path is not None:
        print(summary.rstrip())

    return EXIT_OK if succeeded > 0 else EXIT_NO_RESULTS


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="cold_review.py",
        description="Concurrent read-only runner for external CLIs in cold-review and dual-plan.",
    )
    parser.add_argument("--workspace", required=True, help="Workspace directory passed as cwd.")
    parser.add_argument("--packet", required=True, help="Packet file path, or '-' for stdin.")
    parser.add_argument(
        "--me",
        required=True,
        choices=("claude", "codex", "agy", "none"),
        help="Current host CLI to skip ('none' skips nothing).",
    )
    parser.add_argument("--out", default=None, help="Write per-reviewer reports incrementally to this file.")
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_MINUTES,
        help="Per-reviewer timeout in minutes (default: 10).",
    )
    return parser


def _raise_signal_interrupt(signum: int, _frame: object) -> None:
    """Convert SIGINT/SIGTERM to an exception without taking locks."""
    raise _SignalInterruptError(signum)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the CLI and return the process exit code."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    args = build_parser().parse_args(argv)

    if os.environ.get(ACTIVE_ENV, ""):
        print(
            f"error: recursion blocked ({ACTIVE_ENV} is set). "
            "Dispatched reviewers must not invoke cold-review again.",
            file=sys.stderr,
        )
        return EXIT_RECURSION

    previous_handlers: list[tuple[int, object]] = []
    if threading.current_thread() is threading.main_thread():
        for sig_name in ("SIGINT", "SIGTERM"):
            sig_num = getattr(signal, sig_name, None)
            if sig_num is not None:
                previous_handlers.append((sig_num, signal.signal(sig_num, _raise_signal_interrupt)))

    try:
        return run_review(args)
    except (ColdReviewError, OSError) as err:
        print(f"error: {err}", file=sys.stderr)
        return EXIT_ERROR
    except _SignalInterruptError as err:
        _terminate_all_active()
        return 128 + err.signum
    except KeyboardInterrupt:
        _terminate_all_active()
        return 130
    finally:
        for sig_num, handler in previous_handlers:
            signal.signal(sig_num, handler)


if __name__ == "__main__":
    sys.exit(main())
