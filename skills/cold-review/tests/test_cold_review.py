"""Unit tests for skills/cold-review/scripts/cold_review.py using fake CLI shims."""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPT_DIR = pathlib.Path(__file__).resolve().parents[1] / "scripts"
SCRIPT_PATH = SCRIPT_DIR / "cold_review.py"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import cold_review  # noqa: E402

FAKE_CLI_BODY = """#!{python}
import os
import pathlib
import subprocess
import sys
import time

cli = pathlib.Path(sys.argv[0]).name
mode = os.environ.get("FAKE_MODE_" + cli.upper(), "ok")
packet = sys.stdin.read()

if mode == "fail":
    sys.stderr.write("simulated failure for " + cli + "\\n")
    sys.exit(1)

if mode == "empty":
    sys.exit(0)

if mode == "hang":
    pid_file = os.environ.get("FAKE_GRANDCHILD_PID_FILE")
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    if pid_file:
        pathlib.Path(pid_file).write_text(str(child.pid), encoding="utf-8")
    time.sleep(60)
    sys.exit(0)

out_path = None
for index, arg in enumerate(sys.argv):
    if arg == "-o" and index + 1 < len(sys.argv):
        out_path = pathlib.Path(sys.argv[index + 1])

summary = (
    f"CLI={{cli}}\\n"
    f"ACTIVE={{os.environ.get('COLD_REVIEW_ACTIVE', '')}}\\n"
    f"STRIPPED={{os.environ.get('CLAUDECODE', '')}}{{os.environ.get('ANTIGRAVITY_AGENT', '')}}\\n"
    f"ARGV={{' '.join(sys.argv[1:])}}\\n"
    f"STDIN={{packet.strip()}}\\n"
)
if out_path is not None:
    out_path.write_text(summary, encoding="utf-8")
else:
    sys.stdout.write(summary)
"""


def _write_fake_cli(bin_dir: pathlib.Path, name: str) -> pathlib.Path:
    target = bin_dir / name
    target.write_text(FAKE_CLI_BODY.format(python=sys.executable), encoding="utf-8")
    target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return target


def _run_runner(
    args: list[str],
    env_overrides: dict[str, str],
    stdin_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": env_overrides["PATH"],
        "HOME": env_overrides["HOME"],
        "USERPROFILE": env_overrides["HOME"],
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT_PATH), *args],
        env=env,
        input=stdin_text,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=False,
    )


class ColdReviewRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.packet = self.root / "packet.md"
        self.packet.write_text("Review this change.\n", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _enable_auto(self) -> None:
        (self.home / ".cold-review-auto").write_text("", encoding="utf-8")

    def _write_all_fake_clis(self) -> None:
        for name in cold_review.SUPPORTED_CLIS:
            _write_fake_cli(self.bin_dir, name)

    def _base_env(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        env = {"HOME": str(self.home), "PATH": str(self.bin_dir)}
        if extra is not None:
            env.update(extra)
        return env

    def test_disabled_without_sentinel_exits_0_and_never_runs_clis(self) -> None:
        out = self.root / "out.md"
        proc = _run_runner(
            ["--workspace", str(self.workspace), "--packet", str(self.packet), "--me", "none", "--out", str(out)],
            self._base_env(),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("external CLIs disabled", proc.stdout)
        self.assertIn("Finished: external CLIs disabled", out.read_text(encoding="utf-8"))

    def test_recursion_guard_returns_exit_5(self) -> None:
        self._enable_auto()
        proc = _run_runner(
            ["--workspace", str(self.workspace), "--packet", str(self.packet), "--me", "none"],
            self._base_env({"COLD_REVIEW_ACTIVE": "1"}),
        )
        self.assertEqual(proc.returncode, 5)
        self.assertIn("recursion blocked", proc.stderr)

    def test_usage_error_returns_exit_2_and_bad_args_return_exit_1(self) -> None:
        proc_usage = _run_runner(["--workspace", str(self.workspace)], self._base_env())
        self.assertEqual(proc_usage.returncode, 2)

        proc_bad = _run_runner(
            ["--workspace", str(self.root / "missing"), "--packet", str(self.packet), "--me", "none"],
            self._base_env(),
        )
        self.assertEqual(proc_bad.returncode, 1)

    def test_none_installed_and_missing_cli_in_process_isolated(self) -> None:
        self._enable_auto()
        buf = io.StringIO()
        with (
            mock.patch.object(cold_review, "POSIX_EXTRA_BIN_DIRS", ()),
            mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": str(self.bin_dir)}, clear=True),
            contextlib.redirect_stdout(buf),
        ):
            code = cold_review.main(["--workspace", str(self.workspace), "--packet", str(self.packet), "--me", "none"])
        self.assertEqual(code, 3)
        self.assertIn("Not found: claude, codex, agy", buf.getvalue())
        self.assertIn("no other supported CLI installed", buf.getvalue())

    @unittest.skipIf(os.name != "posix", "POSIX fake CLI shims")
    def test_auto_runs_non_host_clis_with_readonly_flags_and_stdin(self) -> None:
        self._enable_auto()
        self._write_all_fake_clis()
        out = self.root / "out.md"
        proc = _run_runner(
            ["--workspace", str(self.workspace), "--packet", str(self.packet), "--me", "agy", "--out", str(out)],
            self._base_env({"CLAUDECODE": "1", "ANTIGRAVITY_AGENT": "1"}),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = out.read_text(encoding="utf-8")
        self.assertIn("Running: claude, codex", report)
        self.assertIn("Skipped (self): agy", report)
        self.assertIn("=== Reviewer: claude (status: ok", report)
        self.assertIn("=== Reviewer: codex (status: ok", report)
        self.assertIn("ACTIVE=1", report)
        self.assertIn("STRIPPED=\n", report)
        self.assertIn("--tools Read,Grep,Glob", report)
        self.assertIn("--sandbox read-only", report)
        self.assertIn("STDIN=Review this change.", report)
        self.assertTrue(report.rstrip().endswith("Finished: 2 of 2 external CLI(s) returned a report."))

    @unittest.skipIf(os.name != "posix", "POSIX fake CLI shims")
    def test_agy_flags_stdin_packet_and_missing_cli_reporting(self) -> None:
        self._enable_auto()
        _write_fake_cli(self.bin_dir, "agy")
        buf = io.StringIO()
        stdin_buf = io.TextIOWrapper(io.BytesIO(b"Reply with the single word OK.\n"), encoding="utf-8")
        with (
            mock.patch.object(cold_review, "POSIX_EXTRA_BIN_DIRS", ()),
            mock.patch.dict(os.environ, {"HOME": str(self.home), "PATH": str(self.bin_dir)}, clear=True),
            mock.patch.object(sys, "stdin", stdin_buf),
            contextlib.redirect_stdout(buf),
        ):
            code = cold_review.main(["--workspace", str(self.workspace), "--packet", "-", "--me", "codex"])
        self.assertEqual(code, 0)
        text = buf.getvalue()
        self.assertIn("Skipped (self): codex", text)
        self.assertIn("Not found: claude", text)
        self.assertIn("=== Reviewer: agy (status: ok", text)
        self.assertIn("--disable-slash-commands", text)
        self.assertIn("write_file(*)", text)
        self.assertIn("STDIN=Reply with the single word OK.", text)

    @unittest.skipIf(os.name != "posix", "POSIX fake CLI shims")
    def test_all_failed_and_empty_output_return_exit_3(self) -> None:
        self._enable_auto()
        self._write_all_fake_clis()
        proc = _run_runner(
            ["--workspace", str(self.workspace), "--packet", str(self.packet), "--me", "agy"],
            self._base_env({"FAKE_MODE_CLAUDE": "fail", "FAKE_MODE_CODEX": "empty"}),
        )
        self.assertEqual(proc.returncode, 3)
        self.assertIn("simulated failure for claude", proc.stdout)
        self.assertIn("Reason: empty output", proc.stdout)

    @unittest.skipIf(os.name != "posix", "POSIX process-group test")
    def test_timeout_kills_process_group_including_grandchild(self) -> None:
        self._enable_auto()
        self._write_all_fake_clis()
        pid_file = self.root / "grandchild.pid"
        proc = _run_runner(
            [
                "--workspace", str(self.workspace),
                "--packet", str(self.packet),
                "--me", "agy",
                "--timeout", "0.04",
            ],
            self._base_env({
                "FAKE_MODE_CLAUDE": "hang",
                "FAKE_MODE_CODEX": "fail",
                "FAKE_GRANDCHILD_PID_FILE": str(pid_file),
            }),
        )
        self.assertEqual(proc.returncode, 3)
        self.assertIn("timed out", proc.stdout)
        self.assertTrue(pid_file.is_file(), "fake CLI did not record grandchild PID before timeout")
        grandchild_pid = int(pid_file.read_text(encoding="utf-8").strip())
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(grandchild_pid, 0)

    @unittest.skipIf(os.name != "posix", "POSIX signal cleanup test")
    def test_sigint_cleans_up_active_children_quickly(self) -> None:
        self._enable_auto()
        self._write_all_fake_clis()
        pid_file = self.root / "sigint-grandchild.pid"
        env = {
            "PATH": str(self.bin_dir),
            "HOME": str(self.home),
            "PYTHONDONTWRITEBYTECODE": "1",
            "FAKE_MODE_CLAUDE": "hang",
            "FAKE_MODE_CODEX": "fail",
            "FAKE_GRANDCHILD_PID_FILE": str(pid_file),
        }
        with subprocess.Popen(
            [
                sys.executable, "-B", str(SCRIPT_PATH),
                "--workspace", str(self.workspace),
                "--packet", str(self.packet),
                "--me", "agy",
                "--timeout", "5",
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as proc:
            deadline = time.monotonic() + 5.0
            while not pid_file.is_file() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(pid_file.is_file(), "fake CLI did not start grandchild in time")
            grandchild_pid = int(pid_file.read_text(encoding="utf-8").strip())

            started = time.monotonic()
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=10)
            self.assertLess(time.monotonic() - started, 6.0)
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(grandchild_pid, 0)


if __name__ == "__main__":
    unittest.main()
