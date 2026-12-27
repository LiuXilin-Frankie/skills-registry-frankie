#!/usr/bin/env python3
"""Unit tests for skills/cold-review/scripts/cold_review.py using fake CLI shims."""

from __future__ import annotations

import io
import json
import os
import pathlib
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "cold_review.py"
sys.path.insert(0, str(SCRIPT.parent))
import cold_review  # noqa: E402

FAKE_CLI_BODY = """\
import json, os, pathlib, signal, subprocess, sys, time

argv = sys.argv[1:]
cli = pathlib.Path(sys.argv[0]).name
mode = os.environ.get(f"FAKE_MODE_{cli.upper()}", "normal")
state = pathlib.Path(os.environ["FAKE_STATE"])
record = {
    "argv": argv,
    "stdin": sys.stdin.read(),
    "cwd": os.getcwd(),
    "active": os.environ.get("COLD_REVIEW_ACTIVE"),
    "claudecode": os.environ.get("CLAUDECODE"),
    "codex_thread": os.environ.get("CODEX_THREAD_ID"),
    "agy_agent": os.environ.get("ANTIGRAVITY_AGENT"),
}
(state / f"{cli}.json").write_text(json.dumps(record), encoding="utf-8")


def wait_until(condition):
    deadline = time.monotonic() + 20
    while not condition():
        if time.monotonic() > deadline:
            sys.exit("gave up waiting")
        time.sleep(0.02)


reply = f"report from {cli}"
if mode == "fail":
    print("auth expired", file=sys.stderr)
    sys.exit(3)
if mode == "failok":
    print("OK")
    sys.exit(3)
if mode == "empty":
    reply = ""
if mode == "ok":
    reply = "OK"
if mode == "okdot":
    reply = "OK."
if mode == "barrier":
    wait_until(lambda: len(list(state.glob("*.json"))) >= 2)
if mode == "held":
    wait_until((state / "release").exists)
if mode == "tree":
    child_code = (
        "import pathlib, signal, sys, time; "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "pathlib.Path(sys.argv[1]).touch(); time.sleep(60)"
    )
    child = subprocess.Popen([sys.executable, "-c", child_code, str(state / "child-ready")])
    wait_until((state / "child-ready").exists)
    (state / "child-pid").write_text(str(child.pid), encoding="utf-8")
    time.sleep(60)

if cli == "codex":
    print("noisy progress line")
    pathlib.Path(argv[argv.index("-o") + 1]).write_text(reply, encoding="utf-8")
else:
    print(reply)
"""


def _process_is_running(pid: int) -> bool:
    status = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True, check=False)
    out = status.stdout.strip()
    return bool(out) and not out.startswith("Z")


class ModeAndHostDetectionTest(unittest.TestCase):
    def test_parse_auto_mode(self) -> None:
        self.assertFalse(cold_review.parse_auto_mode(""))
        self.assertFalse(cold_review.parse_auto_mode("   "))
        self.assertTrue(cold_review.parse_auto_mode("auto"))
        self.assertTrue(cold_review.parse_auto_mode(" AUTO "))
        for legacy in ("claude:opus-5-6:high", "claude,codex", "true", "1"):
            with self.subTest(legacy=legacy):
                with self.assertRaises(cold_review.ColdReviewError):
                    cold_review.parse_auto_mode(legacy)

    def test_detect_host_cli_precedence_and_none(self) -> None:
        with unittest.mock.patch.dict(os.environ, {"ANTIGRAVITY_AGENT": "1", "CLAUDECODE": "1"}, clear=True):
            self.assertIsNone(cold_review.detect_host_cli("none"))
            self.assertEqual(cold_review.detect_host_cli("codex"), "codex")
            self.assertEqual(cold_review.detect_host_cli(None), "agy")

        with unittest.mock.patch.dict(os.environ, {"ANTIGRAVITY_AGENT": "  ", "CLAUDECODE": "1"}, clear=True):
            self.assertEqual(cold_review.detect_host_cli(None), "claude")

        with unittest.mock.patch.dict(os.environ, {"CODEX_THREAD_ID": "abc"}, clear=True):
            self.assertEqual(cold_review.detect_host_cli(None), "codex")

        with unittest.mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(cold_review.detect_host_cli(None))


class BuildCommandTest(unittest.TestCase):
    def test_hard_readonly_commands_without_model_or_effort(self) -> None:
        cwd = pathlib.Path("/tmp/ws")

        claude_cmd = cold_review.build_cli_command("claude", "/bin/claude", cwd)
        self.assertEqual(
            claude_cmd,
            [
                "/bin/claude", "-p", "--no-session-persistence", "--strict-mcp-config",
                "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob",
            ],
        )
        self.assertNotIn("--model", claude_cmd)
        self.assertNotIn("--effort", claude_cmd)

        out_file = pathlib.Path("/tmp/out.md")
        codex_cmd = cold_review.build_cli_command("codex", "/bin/codex", cwd, codex_output_file=out_file)
        self.assertEqual(
            codex_cmd,
            [
                "/bin/codex", "exec", "--sandbox", "read-only", "--ephemeral",
                "--skip-git-repo-check", "--color", "never", "-C", str(cwd),
                "-o", str(out_file), "-",
            ],
        )
        self.assertNotIn("-m", codex_cmd)

        codex_no_out = cold_review.build_cli_command("codex", "/bin/codex", cwd)
        self.assertNotIn("-o", codex_no_out)

        agy_cmd = cold_review.build_cli_command("agy", "/bin/agy", cwd)
        settings = json.loads(agy_cmd[agy_cmd.index("--settings") + 1])
        self.assertEqual(
            settings["permissions"]["deny"],
            ["write_file(*)", "command(*)", "mcp(*)", "read_url(*)", "execute_url(*)"],
        )
        self.assertNotIn("--model", agy_cmd)
        self.assertNotIn("--effort", agy_cmd)


class ScriptBaseTest(unittest.TestCase):
    """Provides isolated workspace, fake CLIs, temp dir, and clean environment."""

    def setUp(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = pathlib.Path(temp_dir.name).resolve()
        for name in ("workspace", "bin", "state", "home", "tmp"):
            (self.root / name).mkdir()
        self.workspace = self.root / "workspace"
        self.state = self.root / "state"
        self.out = self.root / "out.md"
        for cli in ("claude", "codex", "agy"):
            shim = self.root / "bin" / cli
            shim.write_text(f"#!{sys.executable}\n{FAKE_CLI_BODY}", encoding="utf-8")
            shim.chmod(shim.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.env = {
            "PATH": str(self.root / "bin"),
            "HOME": str(self.root / "home"),
            "TMPDIR": str(self.root / "tmp"),
            "FAKE_STATE": str(self.state),
            "SHELL": "/bin/sh",
        }

    def invoke(self, *args: object, stdin: str = "", **extra_env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *(str(item) for item in args)],
            input=stdin,
            capture_output=True,
            text=True,
            env={**self.env, **extra_env},
            cwd=str(self.root),
            timeout=60,
            check=False,
        )

    def record(self, cli: str) -> dict[str, object]:
        return json.loads((self.state / f"{cli}.json").read_text(encoding="utf-8"))


@unittest.skipIf(os.name == "nt", "fake CLI shims use POSIX shebangs")
class RunAndGuardrailsTest(ScriptBaseTest):
    def test_auto_mode_skips_host_delivers_stdin_and_strips_nested_vars(self) -> None:
        packet = "Check $(whoami) and `rm -rf /`.\n"
        result = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--out", self.out,
            stdin=packet, COLD_REVIEW_CLI="auto", CLAUDECODE="1", CODEX_THREAD_ID="t1", ANTIGRAVITY_AGENT="1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = self.out.read_text(encoding="utf-8")
        self.assertIn("Running: claude, codex", report)
        self.assertIn("Skipped (self): agy", report)
        self.assertFalse((self.state / "agy.json").exists())
        for cli in ("claude", "codex"):
            recorded = self.record(cli)
            self.assertEqual(recorded["stdin"], packet)
            self.assertEqual(recorded["cwd"], str(self.workspace))
            self.assertEqual(recorded["active"], "1")
            self.assertIsNone(recorded["claudecode"])
            self.assertIsNone(recorded["codex_thread"])
            self.assertIsNone(recorded["agy_agent"])
            self.assertNotIn("whoami", " ".join(recorded["argv"]))
            self.assertIn(f"report from {cli}", report)
        self.assertNotIn("noisy progress line", report)
        self.assertEqual(report.splitlines()[-1], "Finished: 2 of 2 external CLI(s) returned a report.")
        self.assertEqual(list((self.root / "tmp").iterdir()), [])

    def test_me_none_runs_all_three_and_ignores_host_env(self) -> None:
        result = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--me", "none", "--out", self.out,
            stdin="go", COLD_REVIEW_CLI="auto", ANTIGRAVITY_AGENT="1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = self.out.read_text(encoding="utf-8")
        self.assertIn("Running: claude, codex, agy", report)
        self.assertNotIn("Skipped (self):", report)
        self.assertIsNone(self.record("agy")["agy_agent"])
        self.assertEqual(report.splitlines()[-1], "Finished: 3 of 3 external CLI(s) returned a report.")

    def test_unset_empty_and_legacy_values_invoke_zero_clis(self) -> None:
        # Truly unset (not in os.environ and absent from login shell profile).
        truly_unset = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--out", self.out,
            stdin="go",
        )
        self.assertEqual(truly_unset.returncode, cold_review.EXIT_OK)
        self.assertIn("external CLIs disabled", truly_unset.stdout)

        unset_run = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--out", self.out,
            stdin="go", COLD_REVIEW_CLI="",
        )
        self.assertEqual(unset_run.returncode, cold_review.EXIT_OK)
        self.assertIn("external CLIs disabled", unset_run.stdout)
        self.assertIn("Finished:", self.out.read_text(encoding="utf-8"))

        unset_test = self.invoke("test")
        self.assertEqual(unset_test.returncode, cold_review.EXIT_OK)
        self.assertIn("External CLIs disabled", unset_test.stdout)

        legacy_run = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-",
            stdin="go", COLD_REVIEW_CLI="claude:opus-5-6:high",
        )
        self.assertEqual(legacy_run.returncode, cold_review.EXIT_ERROR)
        self.assertIn("COLD_REVIEW_CLI=auto", legacy_run.stderr)

        legacy_test = self.invoke("test", COLD_REVIEW_CLI="claude:opus-5-6:high")
        self.assertEqual(legacy_test.returncode, cold_review.EXIT_ERROR)
        self.assertEqual(list(self.state.iterdir()), [])

    def test_zero_other_clis_exits_2_with_finished_footer(self) -> None:
        packet_file = self.root / "packet.md"
        packet_file.write_text("review me", encoding="utf-8")
        out_buf = io.StringIO()
        env = {**self.env, "PATH": "", "COLD_REVIEW_CLI": "auto"}
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            with unittest.mock.patch.object(cold_review, "POSIX_EXTRA_BIN_DIRS", ()):
                with unittest.mock.patch.object(sys, "stdout", out_buf):
                    code = cold_review.main(
                        ["run", "--workspace", str(self.workspace), "--packet", str(packet_file), "--me", "agy", "--out", str(self.out)]
                    )
        self.assertEqual(code, cold_review.EXIT_NO_RESULTS)
        report = self.out.read_text(encoding="utf-8")
        self.assertIn("Running: none", report)
        self.assertIn("Skipped (self): agy", report)
        self.assertIn("Not found: claude, codex", report)
        self.assertTrue(report.splitlines()[-1].startswith("Finished:"))

    def test_parallel_barrier_and_incremental_out(self) -> None:
        res = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--me", "codex", "--out", self.out,
            stdin="go", COLD_REVIEW_CLI="auto", FAKE_MODE_CLAUDE="barrier", FAKE_MODE_AGY="barrier",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("2 of 2", res.stdout)

        with subprocess.Popen(
            [sys.executable, str(SCRIPT), "run", "--workspace", str(self.workspace), "--packet", str(SCRIPT), "--me", "codex", "--out", str(self.out)],
            env={**self.env, "COLD_REVIEW_CLI": "auto", "FAKE_MODE_AGY": "held"},
            stdout=subprocess.DEVNULL,
        ) as proc:
            try:
                deadline = time.monotonic() + 20
                partial = ""
                while "report from claude" not in partial and time.monotonic() < deadline:
                    time.sleep(0.05)
                    partial = self.out.read_text(encoding="utf-8") if self.out.exists() else ""
                self.assertIsNone(proc.poll())
                self.assertNotIn("Finished:", partial)
                (self.state / "release").touch()
                self.assertEqual(proc.wait(timeout=20), 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
        self.assertIn("Finished: 2 of 2", self.out.read_text(encoding="utf-8"))

    def test_partial_failure_and_all_failure_exit_codes(self) -> None:
        res = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--me", "none", "--out", self.out,
            stdin="go", COLD_REVIEW_CLI="auto", FAKE_MODE_CODEX="fail", FAKE_MODE_AGY="empty",
        )
        self.assertEqual(res.returncode, 0)
        report = self.out.read_text(encoding="utf-8")
        self.assertIn("report from claude", report)
        self.assertIn("auth expired", report)
        self.assertIn("empty output", report)

        fail_res = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-", "--me", "agy",
            stdin="go", COLD_REVIEW_CLI="auto", FAKE_MODE_CLAUDE="fail", FAKE_MODE_CODEX="empty",
        )
        self.assertEqual(fail_res.returncode, cold_review.EXIT_NO_RESULTS)

    def test_recursion_guard_and_usage_errors(self) -> None:
        rec = self.invoke(
            "run", "--workspace", self.workspace, "--packet", "-",
            stdin="go", COLD_REVIEW_CLI="auto", COLD_REVIEW_ACTIVE="1",
        )
        self.assertEqual(rec.returncode, cold_review.EXIT_RECURSION)
        self.assertEqual(list(self.state.iterdir()), [])

        for bad in ("0", "-1", "nan", "inf", "abc"):
            with self.subTest(bad=bad):
                res = self.invoke(
                    "run", "--workspace", self.workspace, "--packet", "-", f"--timeout={bad}",
                    stdin="go", COLD_REVIEW_CLI="auto",
                )
                self.assertEqual(res.returncode, cold_review.EXIT_ERROR)
        self.assertEqual(self.invoke("run").returncode, cold_review.EXIT_ERROR)

    def test_sigint_terminates_active_child_promptly(self) -> None:
        with subprocess.Popen(
            [sys.executable, str(SCRIPT), "run", "--workspace", str(self.workspace), "--packet", str(SCRIPT), "--me", "codex", "--out", str(self.out)],
            env={**self.env, "COLD_REVIEW_CLI": "auto", "FAKE_MODE_CLAUDE": "tree", "FAKE_MODE_AGY": "held"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as proc:
            deadline = time.monotonic() + 10
            while not (self.state / "child-pid").exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue((self.state / "child-pid").exists())
            child_pid = int((self.state / "child-pid").read_text(encoding="utf-8").strip())
            started = time.monotonic()
            proc.send_signal(signal.SIGINT)
            exit_code = proc.wait(timeout=10)
            elapsed = time.monotonic() - started
        self.assertEqual(exit_code, 130)
        self.assertLess(elapsed, 8.0)
        deadline = time.monotonic() + 5
        while _process_is_running(child_pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertFalse(_process_is_running(child_pid))

    def test_timeout_kills_sigterm_ignoring_descendant_and_emits_heartbeat(self) -> None:
        target = cold_review.CliTarget(cli="claude", executable=str(self.root / "bin" / "claude"))
        with unittest.mock.patch.dict(os.environ, {**self.env, "FAKE_MODE_CLAUDE": "tree"}, clear=True):
            with unittest.mock.patch.object(cold_review, "TERMINATION_GRACE_SECONDS", 0.3):
                stderr_buf = io.StringIO()
                with unittest.mock.patch.object(sys, "stderr", stderr_buf):
                    results = list(
                        cold_review.iter_reviewer_results(
                            [target], "hello", self.workspace, timeout_minutes=0.05, heartbeat_seconds=0.15
                        )
                    )
        self.assertEqual(results[0].status, "failed")
        self.assertIn("timed out", results[0].reason)
        self.assertIn("still waiting on: claude", stderr_buf.getvalue())
        child_pid = int((self.state / "child-pid").read_text(encoding="utf-8").strip())
        deadline = time.monotonic() + 5
        while _process_is_running(child_pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertFalse(_process_is_running(child_pid))

    def test_fallback_local_bin_and_login_shell(self) -> None:
        local_bin = self.root / "home" / ".local" / "bin"
        local_bin.mkdir(parents=True)
        (self.root / "bin" / "claude").rename(local_bin / "claude")
        with unittest.mock.patch.dict(os.environ, {**self.env, "PATH": ""}, clear=True):
            with unittest.mock.patch.object(cold_review, "POSIX_EXTRA_BIN_DIRS", ()):
                self.assertEqual(cold_review.resolve_executable("claude"), str(local_bin / "claude"))

        profile = self.root / "home" / ".profile"
        profile.write_text("echo startup-banner\nexport COLD_REVIEW_CLI=auto\n", encoding="utf-8")
        with unittest.mock.patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(cold_review.resolve_cli_setting(), "auto")

        with unittest.mock.patch.dict(os.environ, {**self.env, "COLD_REVIEW_CLI": ""}, clear=True):
            with unittest.mock.patch.object(cold_review, "_probe_login_shell_var") as probe:
                self.assertEqual(cold_review.resolve_cli_setting(), "")
            probe.assert_not_called()

        profile.write_text("/bin/sleep 30\n", encoding="utf-8")
        with unittest.mock.patch.dict(os.environ, self.env, clear=True):
            with unittest.mock.patch.object(cold_review, "LOGIN_SHELL_TIMEOUT_SECONDS", 0.3):
                self.assertEqual(cold_review.resolve_cli_setting(), "")


@unittest.skipIf(os.name == "nt", "fake CLI shims use POSIX shebangs")
class SmokeTestSubcommandTest(ScriptBaseTest):
    def test_all_pass_from_neutral_dir_and_strips_host_vars(self) -> None:
        result = self.invoke(
            "test",
            COLD_REVIEW_CLI="auto",
            CLAUDECODE="1",
            CODEX_THREAD_ID="t1",
            ANTIGRAVITY_AGENT="1",
            FAKE_MODE_CLAUDE="ok",
            FAKE_MODE_CODEX="okdot",
            FAKE_MODE_AGY="ok",
        )
        self.assertEqual(result.returncode, cold_review.EXIT_OK, result.stdout + result.stderr)
        prefixes = sorted(line.split()[0] for line in result.stdout.splitlines())
        self.assertEqual(prefixes, ["PASS", "PASS", "PASS"])
        for cli in ("claude", "codex", "agy"):
            recorded = self.record(cli)
            self.assertEqual(recorded["stdin"], "Reply with the single word OK.")
            self.assertIsNone(recorded["claudecode"])
            self.assertIsNone(recorded["codex_thread"])
            self.assertIsNone(recorded["agy_agent"])
            self.assertEqual(pathlib.Path(str(recorded["cwd"])).parent, self.root / "tmp")
            self.assertFalse(pathlib.Path(str(recorded["cwd"])).exists())

    def test_partial_fail_exits_2(self) -> None:
        result = self.invoke(
            "test",
            COLD_REVIEW_CLI="auto",
            FAKE_MODE_CLAUDE="ok",
            FAKE_MODE_CODEX="failok",
            FAKE_MODE_AGY="normal",
        )
        self.assertEqual(result.returncode, cold_review.EXIT_NO_RESULTS)
        prefixes = sorted(line.split()[0] for line in result.stdout.splitlines())
        self.assertEqual(prefixes, ["FAIL", "FAIL", "PASS"])

    def test_tmpdir_in_git_refused(self) -> None:
        (self.root / ".git").mkdir()
        refused = self.invoke("test", COLD_REVIEW_CLI="auto")
        self.assertEqual(refused.returncode, cold_review.EXIT_ERROR)
        self.assertEqual(list(self.state.iterdir()), [])


class PacketSubcommandTest(ScriptBaseTest):
    def setUp(self) -> None:
        super().setUp()
        self.env.update({"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"})
        self.questions = self.root / "questions.md"
        self.questions.write_text("Review everything.\n", encoding="utf-8")
        self._git("init", "-q")

    def _git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=t@example.com", *args],
            cwd=str(self.workspace),
            env={**os.environ, **self.env},
            check=True,
            capture_output=True,
        )

    def _commit(self, content: str) -> None:
        (self.workspace / "tracked.py").write_text(content, encoding="utf-8")
        self._git("add", "tracked.py")
        self._git("commit", "-q", "-m", "commit")

    def test_dynamic_fence_diff_unborn_base_and_untracked_dedup(self) -> None:
        (self.workspace / "tracked.py").write_text("a = 1\n", encoding="utf-8")
        self._git("add", "tracked.py")
        (self.workspace / "tracked.py").write_text("a = 2\n", encoding="utf-8")
        unborn = self.invoke(
            "packet", "--workspace", self.workspace, "--diff", "--questions-file", self.questions, "--out", self.out
        )
        self.assertEqual(unborn.returncode, 0, unborn.stderr)
        self.assertIn("+a = 2", self.out.read_text(encoding="utf-8"))

        self._commit("x = 1\n")
        self._commit("x = 2\n")
        (self.workspace / "tracked.py").write_text("x = 3\n", encoding="utf-8")
        (self.workspace / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
        (self.workspace / "new.md").write_text("````text\nnested\n````\n", encoding="utf-8")

        res = self.invoke(
            "packet", "--workspace", self.workspace, "--base", "HEAD~1",
            "--include-file", "new.md", "--questions-file", self.questions, "--out", self.out,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        text = self.out.read_text(encoding="utf-8")
        self.assertIn("-x = 1", text)
        self.assertIn("+x = 3", text)
        self.assertIn("`````text\n````text\nnested\n````\n`````", text)
        self.assertNotIn("TOKEN=secret", text)
        untracked_section = text.split("### Untracked files", 1)[1].split("### File:", 1)[0]
        self.assertIn(".env", untracked_section)
        self.assertNotIn("new.md", untracked_section)

        subdir = self.workspace / "sub"
        subdir.mkdir()
        (subdir / "inner.py").write_text("z = 9\n", encoding="utf-8")
        sub_result = self.invoke(
            "packet", "--workspace", subdir, "--diff",
            "--include-file", "inner.py", "--questions-file", self.questions, "--out", self.out,
        )
        self.assertEqual(sub_result.returncode, 0, sub_result.stderr)
        sub_text = self.out.read_text(encoding="utf-8")
        sub_untracked = sub_text.split("### Untracked files", 1)[1].split("### File:", 1)[0]
        self.assertIn(".env", sub_untracked)
        self.assertNotIn("inner.py", sub_untracked)
        self.assertNotIn("sub/inner.py", sub_untracked)

    def test_include_file_safety_empty_questions_and_base_option_injection(self) -> None:
        self._commit("x = 1\n")
        (self.workspace / "big.txt").write_text("a" * (cold_review.MAX_INCLUDE_BYTES + 1), encoding="utf-8")
        (self.workspace / "bin.dat").write_bytes(b"\x00\x01")
        (self.root / "outside.txt").write_text("nope", encoding="utf-8")

        for bad_path in ("big.txt", "bin.dat", "../outside.txt", "missing.txt"):
            with self.subTest(bad_path=bad_path):
                result = self.invoke(
                    "packet", "--workspace", self.workspace, "--include-file", bad_path,
                    "--questions", "Check", "--out", self.out,
                )
                self.assertEqual(result.returncode, cold_review.EXIT_ERROR)

        if os.name != "nt":
            (self.workspace / "sym.txt").symlink_to(self.root / "outside.txt")
            (self.workspace / "symdir").symlink_to(self.root)
            for sym_path in ("sym.txt", "symdir/outside.txt"):
                with self.subTest(sym_path=sym_path):
                    result = self.invoke(
                        "packet", "--workspace", self.workspace, "--include-file", sym_path,
                        "--questions", "Check", "--out", self.out,
                    )
                    self.assertEqual(result.returncode, cold_review.EXIT_ERROR)

        blank_questions = self.invoke(
            "packet", "--workspace", self.workspace, "--diff", "--questions", "   ", "--out", self.out
        )
        self.assertEqual(blank_questions.returncode, cold_review.EXIT_ERROR)

        option_injection = self.invoke(
            "packet", "--workspace", self.workspace, "--base=--output=x", "--questions", "Check", "--out", self.out
        )
        self.assertEqual(option_injection.returncode, cold_review.EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
