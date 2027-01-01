"""Tests for the compact-output Gradle wrapper."""

from __future__ import annotations

import errno
import importlib.util
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, cast
from unittest import mock


SCRIPT = Path(__file__).with_name("gradle_run.py")
SPEC = importlib.util.spec_from_file_location("gradle_run", SCRIPT)
assert SPEC and SPEC.loader
GRADLE_RUN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GRADLE_RUN
SPEC.loader.exec_module(GRADLE_RUN)


def process_is_running(pid: int) -> bool:
    try:
        stat = (Path("/proc") / str(pid) / "stat").read_text()
    except OSError:
        pass
    else:
        _prefix, separator, fields = stat.rpartition(") ")
        if separator and fields.split()[:1] == ["Z"]:
            return False

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class ProcessAssertionTest(unittest.TestCase):
    @unittest.skipUnless(
        hasattr(os, "fork") and Path("/proc").is_dir(),
        "requires a procfs-backed POSIX process table",
    )
    def test_zombie_is_not_reported_as_running(self) -> None:
        pid = os.fork()
        if pid == 0:
            os._exit(0)

        try:
            status = Path("/proc") / str(pid) / "stat"
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                if status.read_text().rpartition(") ")[2].split()[:1] == ["Z"]:
                    break
                time.sleep(0.01)
            else:
                self.fail(f"process {pid} did not become a zombie")

            self.assertFalse(process_is_running(pid))
        finally:
            os.waitpid(pid, 0)


class GradleRunTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name) / "managed-root"
        self.gradle = self.root.parent / "gradlew"
        self.gradle.write_text(
            "#!/bin/sh\n"
            "while [ \"$1\" != \"--\" ]; do shift; done\n"
            "shift\n"
            "exec \"$@\"\n"
        )
        self.gradle.chmod(0o700)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def invoke(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        argv = ["--root", str(self.root), *arguments]
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            try:
                code = GRADLE_RUN.main(argv)
            except SystemExit as error:
                code = cast(int, error.code)
        return subprocess.CompletedProcess(argv, code, stdout.getvalue(), stderr.getvalue())

    def create_workflow(self) -> str:
        result = self.invoke("create")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["workflow"]

    def assert_process_gone(self, pid: int) -> None:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if not process_is_running(pid):
                return
            time.sleep(0.01)
        self.fail(f"process {pid} is still running")

    def wait_for_pid(self, path: Path) -> int:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try:
                pid = path.read_text()
            except FileNotFoundError:
                pass
            else:
                if pid:
                    return int(pid)
            time.sleep(0.01)
        self.fail("child did not write its PID")

    def run_gradle(
        self, workflow: str, scope: str, question: str, command: str
    ) -> subprocess.CompletedProcess[str]:
        return self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            scope,
            "--question",
            question,
            "--",
            str(self.gradle),
            "--",
            sys.executable,
            "-c",
            command,
        )


class GradleRunProcessTest(GradleRunTestCase):
    def test_signal_during_heartbeat_cancel_preserves_the_child_exit_status(self) -> None:
        workflow = self.create_workflow()
        arguments = GRADLE_RUN.parser().parse_args([
            "run", "--workflow", workflow, "--scope", "targeted", "--question", "Did it pass?",
            "--", str(self.gradle), "--", sys.executable, "-c", "pass",
        ])
        timer = mock.Mock()
        timer.cancel.side_effect = lambda: signal.raise_signal(signal.SIGTERM)
        with mock.patch.object(GRADLE_RUN.threading, "Timer", return_value=timer), mock.patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(GRADLE_RUN.run_command(self.root, arguments), 0)
        run = GRADLE_RUN.require_settled_ledger(self.root / workflow)["runs"][-1]
        self.assertEqual(run["state"], "completed")
        self.assertEqual(run["exit_status"], 0)

    def test_large_output_is_saved_but_stdout_is_bounded(self) -> None:
        workflow = self.create_workflow()
        payload = "x" * 200_000

        result = self.run_gradle(
            workflow, "targeted", "Does the focused task pass?", "print('x' * 200_000)"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLessEqual(len(result.stdout.encode("utf-8")), 16_384)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["log"], "0001.log")
        log = self.root / workflow / summary["log"]
        self.assertNotIn(str(log), result.stdout)
        self.assertTrue(log.is_file())
        self.assertGreater(log.stat().st_size, 100_000)
        self.assertNotIn(payload, result.stdout)

    def test_many_failed_tasks_do_not_exceed_the_summary_bound(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "broad",
            "Which aggregate tasks failed?",
            "[print(f'> Task :task{index} FAILED') for index in range(1000)]",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertLessEqual(len(result.stdout.encode("utf-8")), 16_384)
        self.assertLessEqual(len(summary["failed_tasks"]), 16)
        self.assertTrue(summary["failed_tasks_truncated"])

    def test_oversized_failed_task_name_does_not_exceed_the_summary_bound(self) -> None:
        workflow = self.create_workflow()
        task_name = "a" * 20_000

        result = self.run_gradle(
            workflow,
            "broad",
            "Which oversized task failed?",
            f"print('> Task :{task_name} FAILED')",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertLessEqual(len(result.stdout.encode("utf-8")), 16_384)
        self.assertTrue(summary["failed_tasks_truncated"])
        self.assertLess(len(summary["failed_tasks"][0].encode("utf-8")), 1024)

    def test_child_exit_status_and_failed_tasks_are_reported(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "targeted",
            "Which task failed?",
            "print('> Task :compileKotlin FAILED'); print('FAILURE: Build failed'); raise SystemExit(7)",
        )

        self.assertEqual(result.returncode, 7)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["exit_status"], 7)
        self.assertEqual(summary["failed_tasks"], [":compileKotlin"])
        self.assertTrue(summary["failure_fingerprints"])

    def test_ansi_diagnostics_are_normalized_and_fingerprinted(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "targeted",
            "What warning must be fixed?",
            "print('\\x1b[33mwarning: use the new API\\x1b[0m'); print('warning:   use the new API')",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        warning = json.loads(result.stdout)["warning_fingerprints"]
        self.assertEqual(len(warning), 1)
        self.assertEqual(warning[0]["count"], 2)
        self.assertEqual(len(warning[0]["fingerprint"]), 64)

    def test_kotlin_and_deprecation_warning_formats_are_fingerprinted(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "targeted",
            "Which compiler and Gradle warnings remain?",
            "print('w: src/Main.kt:1:1 This declaration needs opt-in'); print('This API has been deprecated and will be removed')",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        warnings = json.loads(result.stdout)["warning_fingerprints"]
        self.assertEqual(len(warnings), 2)
        self.assertTrue(any(item["excerpt"].startswith("w:") for item in warnings))
        self.assertTrue(any("deprecated" in item["excerpt"] for item in warnings))

    def test_multiline_failure_is_fingerprinted_as_one_diagnostic_block(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "targeted",
            "What source failure occurred?",
            "print('FAILURE: Build failed'); print('* What went wrong:'); print('e: Unresolved reference: missing'); print('  at Source.kt:1'); print('* Try:'); raise SystemExit(1)",
        )

        self.assertEqual(result.returncode, 1)
        failures = json.loads(result.stdout)["failure_fingerprints"]
        self.assertEqual(len(failures), 1)
        self.assertIn("Unresolved reference", failures[0]["excerpt"])

    def test_model_visible_output_and_ledger_redact_credentials(self) -> None:
        workflow = self.create_workflow()
        secret = "top secret tail-marker"

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            f"Does password={secret} stay private?",
            "--",
            str(self.gradle),
            f"-PapiToken={secret}",
            "--",
            sys.executable,
            "-c",
            (
                f"print('warning: authToken={secret}'); "
                f"print('error: password={secret}'); "
                f"print('warning: Authorization: Bearer {secret}')"
            ),
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        ledger = (self.root / workflow / "ledger.json").read_text()
        self.assertNotIn(secret, result.stdout)
        self.assertNotIn(secret, ledger)
        self.assertNotIn("tail-marker", result.stdout)
        self.assertNotIn("tail-marker", ledger)
        self.assertIn("[REDACTED]", result.stdout)
        self.assertIn("[REDACTED]", ledger)

    def test_missing_command_fails_without_fallback(self) -> None:
        workflow = self.create_workflow()

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Can the unavailable command run?",
            "--",
            str(self.root.parent / "missing" / "gradlew"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("launch_error", json.loads(result.stdout))
        self.assertFalse(list((self.root / workflow).glob("*.log")))

    def test_sigterm_reaps_child_and_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        pid_file = self.root.parent / "descendant.pid"
        descendant_code = "import time; time.sleep(60)"
        child_code = (
            "from pathlib import Path; import subprocess, sys, time; "
            f"descendant = subprocess.Popen([sys.executable, '-c', {descendant_code!r}]); "
            f"Path({str(pid_file)!r}).write_text(str(descendant.pid)); "
            "time.sleep(60)"
        )
        wrapper = subprocess.Popen(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Can interruption stop the build safely?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                child_code,
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        child_pid = self.wait_for_pid(pid_file)

        wrapper.send_signal(signal.SIGTERM)
        stdout, stderr = wrapper.communicate(timeout=10)

        self.assertEqual(wrapper.returncode, 128 + signal.SIGTERM, stderr)
        summary = json.loads(stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGTERM)
        self.assertNotIn("launch_error", summary)
        self.assertTrue((self.root / workflow / summary["log"]).is_file())
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGTERM)
        self.assert_process_gone(child_pid)

    def test_signal_during_launch_reaps_the_created_process_group(self) -> None:
        workflow = self.create_workflow()
        arguments = GRADLE_RUN.parser().parse_args(
            [
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Can interruption during launch stop the build safely?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                "import time; time.sleep(60)",
            ]
        )
        real_popen = subprocess.Popen
        started: list[subprocess.Popen[bytes]] = []

        def interrupt_before_returning_child(
            *popen_arguments: Any, **popen_options: Any
        ) -> subprocess.Popen[bytes]:
            child = cast("subprocess.Popen[bytes]", real_popen(*popen_arguments, **popen_options))
            started.append(child)
            signal.raise_signal(signal.SIGINT)
            return child

        output = io.StringIO()
        wrapper_reaped_child = False
        try:
            with (
                mock.patch.object(
                    GRADLE_RUN.subprocess,
                    "Popen",
                    side_effect=interrupt_before_returning_child,
                ),
                mock.patch("sys.stdout", output),
            ):
                result = GRADLE_RUN.run_command(self.root, arguments)
            wrapper_reaped_child = bool(started) and not process_is_running(started[0].pid)
        finally:
            for child in started:
                if process_is_running(child.pid):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()

        self.assertEqual(result, 128 + signal.SIGINT)
        self.assertEqual(json.loads(output.getvalue())["interrupted_signal"], signal.SIGINT)
        self.assertEqual(len(started), 1)
        self.assertTrue(wrapper_reaped_child, "wrapper left the launched child running")

    def test_sigint_reaps_child_and_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        pid_file = self.root.parent / "child.pid"
        child_code = (
            "from pathlib import Path; import os, time; "
            f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
            "time.sleep(60)"
        )
        wrapper = subprocess.Popen(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Can Ctrl-C stop the build safely?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                child_code,
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        child_pid = self.wait_for_pid(pid_file)

        wrapper.send_signal(signal.SIGINT)
        stdout, stderr = wrapper.communicate(timeout=10)

        self.assertEqual(wrapper.returncode, 128 + signal.SIGINT, stderr)
        summary = json.loads(stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)
        self.assert_process_gone(child_pid)

    def test_interrupted_run_preserves_partial_diagnostics(self) -> None:
        workflow = self.create_workflow()
        pid_file = self.root.parent / "diagnostic-child.pid"
        child_code = (
            "from pathlib import Path; import os, time; "
            "print('e: Unresolved reference: missingAfterInterrupt', flush=True); "
            "print('warning: partial warning remains', flush=True); "
            f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
            "time.sleep(60)"
        )
        wrapper = subprocess.Popen(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "What evidence was emitted before interruption?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                child_code,
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.wait_for_pid(pid_file)

        wrapper.send_signal(signal.SIGINT)
        stdout, stderr = wrapper.communicate(timeout=10)

        self.assertEqual(wrapper.returncode, 128 + signal.SIGINT, stderr)
        summary = json.loads(stdout)
        self.assertIn(
            "missingAfterInterrupt", summary["failure_fingerprints"][0]["excerpt"]
        )
        self.assertIn("partial warning", summary["warning_fingerprints"][0]["excerpt"])
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertTrue(ledger["runs"][0]["failure_fingerprints"])
        self.assertTrue(ledger["runs"][0]["warning_fingerprints"])
        self.assertTrue(
            any(
                "missingAfterInterrupt" in item["excerpt"]
                for item in ledger["failure_fingerprints"].values()
            )
        )

    def test_repeated_sigint_during_cleanup_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        pid_file = self.root.parent / "signal-resistant-child.pid"
        child_code = (
            "from pathlib import Path; import os, signal, time; "
            "signal.signal(signal.SIGINT, signal.SIG_IGN); "
            "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
            f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
            "time.sleep(60)"
        )
        cleaning = self.root.parent / "cleaning"
        second_interrupt_sent = self.root.parent / "second-interrupt-sent"
        driver = (
            "import os, signal, sys, time\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "wrapper.POSIX_TERMINATION_GRACE_SECONDS = 0\n"
            "real_killpg = os.killpg\n"
            "def gated_killpg(pid, signum):\n"
            "    if signum == signal.SIGTERM:\n"
            f"        Path({str(cleaning)!r}).touch()\n"
            "        deadline = time.monotonic() + 10\n"
            f"        while not Path({str(second_interrupt_sent)!r}).exists():\n"
            "            if time.monotonic() >= deadline: raise RuntimeError('missing second interrupt')\n"
            "            time.sleep(0.01)\n"
            "    real_killpg(pid, signum)\n"
            "wrapper.os.killpg = gated_killpg\n"
            "raise SystemExit(wrapper.main())\n"
        )
        wrapper = subprocess.Popen(
            [
                sys.executable,
                "-c",
                driver,
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Can repeated Ctrl-C stop the build safely?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                child_code,
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        child_pid: int | None = None
        stdout = ""
        stderr = ""
        try:
            child_pid = self.wait_for_pid(pid_file)

            wrapper.send_signal(signal.SIGINT)
            deadline = time.monotonic() + 5
            while not cleaning.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(cleaning.exists(), "wrapper did not begin cleanup")
            wrapper.send_signal(signal.SIGINT)
            second_interrupt_sent.touch()
            stdout, stderr = wrapper.communicate(timeout=10)
        finally:
            if wrapper.poll() is None:
                wrapper.kill()
                wrapper.communicate()
            if child_pid is not None:
                try:
                    os.kill(child_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

        self.assertEqual(wrapper.returncode, 128 + signal.SIGINT, stderr)
        summary = json.loads(stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)
        assert child_pid is not None
        self.assert_process_gone(child_pid)

    def test_sigint_during_timer_startup_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        driver = (
            "import signal, sys, threading\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "real_timer = wrapper.threading.Timer\n"
            "raised = False\n"
            "class InterruptingTimer(real_timer):\n"
            "    def start(self):\n"
            "        global raised\n"
            "        if not raised:\n"
            "            raised = True\n"
            "            real_set = self._started.set\n"
            "            gate = threading.Event()\n"
            "            def delayed_set():\n"
            "                gate.wait(5)\n"
            "                return real_set()\n"
            "            self._started.set = delayed_set\n"
            "            cond = self._started._cond\n"
            "            real_release_save = cond._release_save\n"
            "            def interrupt_after_release():\n"
            "                saved = real_release_save()\n"
            "                gate.set()\n"
            "                signal.raise_signal(signal.SIGINT)\n"
            "                return saved\n"
            "            cond._release_save = interrupt_after_release\n"
            "        return super().start()\n"
            "wrapper.threading.Timer = InterruptingTimer\n"
            "raise SystemExit(wrapper.main())\n"
        )
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                driver,
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Does SIGINT during timer startup record an interrupted run?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                "import time; time.sleep(60)",
            ],
            text=True,
            capture_output=True,
            timeout=10,
        )

        self.assertEqual(result.returncode, 128 + signal.SIGINT, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["run_count"], 1)
        self.assertEqual(ledger["runs"][0]["state"], "interrupted")
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)

    def test_second_sigint_during_timer_cancel_still_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        waiting_file = self.root.parent / "timer-cancel-child-waiting.pid"
        cancelled_count = self.root.parent / "cancelled-count"
        driver = (
            "import signal, sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "real_timer = wrapper.threading.Timer\n"
            "second_sent = False\n"
            "cancelled = 0\n"
            "class InterruptingCancelTimer(real_timer):\n"
            "    def cancel(self):\n"
            "        global second_sent, cancelled\n"
            "        if not second_sent:\n"
            "            second_sent = True\n"
            "            signal.raise_signal(signal.SIGINT)\n"
            "        result = super().cancel()\n"
            "        cancelled += 1\n"
            f"        Path({str(cancelled_count)!r}).write_text(str(cancelled))\n"
            "        return result\n"
            "wrapper.threading.Timer = InterruptingCancelTimer\n"
            # A child PID alone can precede the timers; signal only once inside the gated wait.
            "real_wait = wrapper.subprocess.Popen.wait\n"
            "def reporting_wait(self, timeout=None):\n"
            "    gate = wrapper._active_wait_gate\n"
            "    if gate is not None and gate.waiting:\n"
            f"        Path({str(waiting_file)!r}).write_text(str(self.pid))\n"
            "    return real_wait(self, timeout)\n"
            "wrapper.subprocess.Popen.wait = reporting_wait\n"
            "raise SystemExit(wrapper.main())\n"
        )
        wrapper = subprocess.Popen(
            [
                sys.executable,
                "-c",
                driver,
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Does a second SIGINT during timer cancel still record an interrupted run?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                "import time; time.sleep(60)",
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        child_pid: int | None = None
        try:
            child_pid = self.wait_for_pid(waiting_file)
            wrapper.send_signal(signal.SIGINT)
            stdout, stderr = wrapper.communicate(timeout=10)
        finally:
            if wrapper.poll() is None:
                wrapper.kill()
                wrapper.communicate()
            if child_pid is not None:
                try:
                    os.kill(child_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

        self.assertEqual(wrapper.returncode, 128 + signal.SIGINT, stderr)
        summary = json.loads(stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
        self.assertEqual(int(cancelled_count.read_text()), len(GRADLE_RUN.HEARTBEAT_DELAYS))
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["run_count"], 1)
        self.assertEqual(ledger["runs"][0]["state"], "interrupted")
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)
        assert child_pid is not None
        self.assert_process_gone(child_pid)

    @staticmethod
    def open_full_pipe() -> tuple[int, int]:
        read_fd, write_fd = os.pipe()
        os.set_blocking(write_fd, False)
        try:
            while True:
                try:
                    os.write(write_fd, b"x" * 65536)
                except BlockingIOError:
                    break
        finally:
            os.set_blocking(write_fd, True)
        return read_fd, write_fd

    def test_sigint_exits_130_before_draining_full_stderr_pipe(self) -> None:
        for signal_count in (1, 2):
            with self.subTest(signals=signal_count):
                workflow = self.create_workflow()
                pid_file = self.root.parent / f"full-stderr-child-{signal_count}.pid"
                heartbeat_started = self.root.parent / f"heartbeat-started-{signal_count}"
                child_code = (
                    "from pathlib import Path; import os, time; "
                    f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
                    "time.sleep(60)"
                )
                driver = (
                    "import sys\n"
                    "from pathlib import Path\n"
                    f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
                    "import gradle_run as wrapper\n"
                    "wrapper.HEARTBEAT_DELAYS = (0.01,)\n"
                    "real_emit = wrapper.emit_heartbeat\n"
                    "def tracked_heartbeat(*args, **kwargs):\n"
                    f"    Path({str(heartbeat_started)!r}).touch()\n"
                    "    return real_emit(*args, **kwargs)\n"
                    "wrapper.emit_heartbeat = tracked_heartbeat\n"
                    "raise SystemExit(wrapper.main())\n"
                )
                read_fd, write_fd = self.open_full_pipe()
                wrapper: subprocess.Popen[str] | None = None
                child_pid: int | None = None
                try:
                    wrapper = subprocess.Popen(
                        [
                            sys.executable,
                            "-c",
                            driver,
                            "--root",
                            str(self.root),
                            "run",
                            "--workflow",
                            workflow,
                            "--scope",
                            "targeted",
                            "--question",
                            "Does SIGINT exit 130 while a heartbeat is blocked on full stderr?",
                            "--",
                            str(self.gradle),
                            "--",
                            sys.executable,
                            "-c",
                            child_code,
                        ],
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=write_fd,
                    )
                    os.close(write_fd)
                    write_fd = -1
                    child_pid = self.wait_for_pid(pid_file)
                    deadline = time.monotonic() + 5
                    while not heartbeat_started.exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(heartbeat_started.exists(), "heartbeat did not start")
                    time.sleep(0.05)
                    for _ in range(signal_count):
                        wrapper.send_signal(signal.SIGINT)
                        time.sleep(0.05)
                    returncode = wrapper.wait(timeout=3)
                    assert wrapper.stdout is not None
                    stdout = wrapper.stdout.read()
                finally:
                    if write_fd >= 0:
                        os.close(write_fd)
                    if wrapper is not None and wrapper.poll() is None:
                        wrapper.kill()
                        wrapper.wait()
                    if wrapper is not None and wrapper.stdout is not None:
                        wrapper.stdout.close()
                    os.close(read_fd)
                    if child_pid is not None:
                        try:
                            os.kill(child_pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass

                self.assertEqual(returncode, 128 + signal.SIGINT)
                summary = json.loads(stdout)
                self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
                ledger = json.loads((self.root / workflow / "ledger.json").read_text())
                self.assertNotIn("active_run", ledger)
                self.assertEqual(ledger["run_count"], 1)
                self.assertEqual(ledger["runs"][0]["state"], "interrupted")
                self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)
                assert child_pid is not None
                self.assert_process_gone(child_pid)

    def test_short_build_exits_cleanly_while_heartbeat_is_blocked_on_full_stderr(self) -> None:
        workflow = self.create_workflow()
        heartbeat_started = self.root.parent / "short-build-heartbeat-started"
        driver = (
            "import sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "wrapper.HEARTBEAT_DELAYS = (0.01,)\n"
            "real_emit = wrapper.emit_heartbeat\n"
            "def tracked_heartbeat(*args, **kwargs):\n"
            f"    Path({str(heartbeat_started)!r}).touch()\n"
            "    return real_emit(*args, **kwargs)\n"
            "wrapper.emit_heartbeat = tracked_heartbeat\n"
            "raise SystemExit(wrapper.main())\n"
        )
        read_fd, write_fd = self.open_full_pipe()
        wrapper: subprocess.Popen[str] | None = None
        try:
            wrapper = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    driver,
                    "--root",
                    str(self.root),
                    "run",
                    "--workflow",
                    workflow,
                    "--scope",
                    "targeted",
                    "--question",
                    "Does a short passing build exit 0 before full stderr is drained?",
                    "--",
                    str(self.gradle),
                    "--",
                    sys.executable,
                    "-c",
                    "import time; time.sleep(0.15)",
                ],
                text=True,
                stdout=subprocess.PIPE,
                stderr=write_fd,
            )
            os.close(write_fd)
            write_fd = -1
            returncode = wrapper.wait(timeout=3)
            assert wrapper.stdout is not None
            stdout = wrapper.stdout.read()
        finally:
            if write_fd >= 0:
                os.close(write_fd)
            if wrapper is not None and wrapper.poll() is None:
                wrapper.kill()
                wrapper.wait()
            if wrapper is not None and wrapper.stdout is not None:
                wrapper.stdout.close()
            os.close(read_fd)

        self.assertTrue(heartbeat_started.exists(), "heartbeat did not fire")
        self.assertEqual(returncode, 0)
        self.assertEqual(json.loads(stdout)["exit_status"], 0)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["run_count"], 1)
        self.assertEqual(ledger["runs"][0]["state"], "completed")

    def test_closed_stderr_during_heartbeat_preserves_passing_build(self) -> None:
        workflow = self.create_workflow()
        heartbeat_started = self.root.parent / "closed-stderr-heartbeat-started"
        driver = (
            "import sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "wrapper.HEARTBEAT_DELAYS = (0.01,)\n"
            "real_emit = wrapper.emit_heartbeat\n"
            "def tracked_heartbeat(*args, **kwargs):\n"
            f"    Path({str(heartbeat_started)!r}).touch()\n"
            "    return real_emit(*args, **kwargs)\n"
            "wrapper.emit_heartbeat = tracked_heartbeat\n"
            "raise SystemExit(wrapper.main())\n"
        )
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        wrapper: subprocess.Popen[str] | None = None
        try:
            wrapper = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    driver,
                    "--root",
                    str(self.root),
                    "run",
                    "--workflow",
                    workflow,
                    "--scope",
                    "targeted",
                    "--question",
                    "Does a closed stderr pipe during a heartbeat preserve exit 0?",
                    "--",
                    str(self.gradle),
                    "--",
                    sys.executable,
                    "-c",
                    "import time; time.sleep(0.15)",
                ],
                text=True,
                stdout=subprocess.PIPE,
                stderr=write_fd,
            )
            os.close(write_fd)
            write_fd = -1
            stdout, _stderr = wrapper.communicate(timeout=5)
            returncode = wrapper.returncode
        finally:
            if write_fd >= 0:
                os.close(write_fd)
            if wrapper is not None and wrapper.poll() is None:
                wrapper.kill()
                wrapper.wait()

        self.assertTrue(heartbeat_started.exists(), "heartbeat did not fire")
        self.assertEqual(returncode, 0)
        self.assertEqual(json.loads(stdout)["exit_status"], 0)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["runs"][0]["state"], "completed")

    def test_sigint_during_timer_startup_with_already_exited_child_records_interrupted_run(self) -> None:
        workflow = self.create_workflow()
        driver = (
            "import signal, sys, time\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "real_timer = wrapper.threading.Timer\n"
            "raised = False\n"
            "class DelayedInterruptTimer(real_timer):\n"
            "    def start(self):\n"
            "        global raised\n"
            "        if not raised:\n"
            "            raised = True\n"
            "            time.sleep(0.2)\n"
            "            signal.raise_signal(signal.SIGINT)\n"
            "        return super().start()\n"
            "wrapper.threading.Timer = DelayedInterruptTimer\n"
            "raise SystemExit(wrapper.main())\n"
        )
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                driver,
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Does SIGINT during timer startup with an already-exited child record an interrupted run?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                "pass",
            ],
            text=True,
            capture_output=True,
            timeout=10,
        )

        self.assertEqual(result.returncode, 128 + signal.SIGINT, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["interrupted_signal"], signal.SIGINT)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["run_count"], 1)
        self.assertEqual(ledger["runs"][0]["state"], "interrupted")
        self.assertEqual(ledger["runs"][0]["interrupted_signal"], signal.SIGINT)

    def test_signal_after_child_exit_preserves_the_completed_run(self) -> None:
        workflow = self.create_workflow()
        arguments = [
            str(SCRIPT),
            "--root",
            str(self.root),
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Can finalization preserve a completed build?",
            "--",
            str(self.gradle),
            "--",
            sys.executable,
            "-c",
            "print('warning: final diagnostic')",
        ]
        extract_diagnostics = GRADLE_RUN.extract_diagnostics

        def interrupt_during_finalization(log: Path):
            signal.raise_signal(signal.SIGINT)
            return extract_diagnostics(log)

        with (
            mock.patch.object(sys, "argv", arguments),
            mock.patch.object(
                GRADLE_RUN,
                "extract_diagnostics",
                side_effect=interrupt_during_finalization,
            ) as extraction,
            mock.patch("sys.stdout", new=io.StringIO()) as stdout,
        ):
            exit_status = GRADLE_RUN.main()

        extraction.assert_called_once()
        self.assertEqual(exit_status, 0)
        self.assertEqual(json.loads(stdout.getvalue())["exit_status"], 0)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual(ledger["run_count"], 1)
        self.assertEqual(ledger["runs"][0]["exit_status"], 0)

    def test_blank_question_fails_without_running_the_command(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(workflow, "targeted", "", "raise SystemExit(99)")

        self.assertEqual(result.returncode, 2)
        self.assertIn("non-empty", result.stderr)
        self.assertFalse(list((self.root / workflow).glob("*.log")))

    def test_non_gradle_command_fails_without_running(self) -> None:
        workflow = self.create_workflow()

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Can a non-Gradle command run?",
            "--",
            sys.executable,
            "-c",
            "raise SystemExit(99)",
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("Gradle launcher", result.stderr)
        self.assertFalse(list((self.root / workflow).glob("*.log")))

    def test_custom_gradle_wrapper_script_is_accepted(self) -> None:
        workflow = self.create_workflow()
        custom_wrapper = self.gradle.with_name("gradlew_custom")
        self.gradle.rename(custom_wrapper)
        self.gradle = custom_wrapper

        result = self.run_gradle(
            workflow,
            "targeted",
            "Does the affected-module check pass?",
            "print('ok')",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["exit_status"], 0)
        self.assertIn("--console=plain", summary["command"])
        self.assertIn("--no-scan", summary["command"])

    def test_gradle_defaults_preserve_an_explicit_scan(self) -> None:
        workflow = self.create_workflow()
        self.gradle.write_text("#!/bin/sh\nprintf 'args: %s\\n' \"$*\"\n")

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Do default console flags preserve scans?",
            "--",
            str(self.gradle),
            "check",
            "--scan",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertIn("--console=plain", summary["command"])
        self.assertIn("--scan", summary["command"])
        self.assertNotIn("--no-scan", summary["command"])

    def test_gradle_defaults_stay_before_a_user_option_separator(self) -> None:
        workflow = self.create_workflow()
        self.gradle.write_text("#!/bin/sh\nprintf 'args: %s\\n' \"$*\"\n")

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Do Gradle defaults stay out of task arguments?",
            "--",
            str(self.gradle),
            "check",
            "--",
            "task-option",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        command = json.loads(result.stdout)["command"].split()
        separator = command.index("--")
        self.assertLess(command.index("--console=plain"), separator)
        self.assertLess(command.index("--no-scan"), separator)

    def test_task_arguments_do_not_override_gradle_defaults(self) -> None:
        workflow = self.create_workflow()
        self.gradle.write_text("#!/bin/sh\nprintf 'args: %s\\n' \"$*\"\n")

        result = self.invoke(
            "run",
            "--workflow",
            workflow,
            "--scope",
            "targeted",
            "--question",
            "Do task arguments leave Gradle defaults intact?",
            "--",
            str(self.gradle),
            "check",
            "--",
            "--scan",
            "--console=verbose",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        command = json.loads(result.stdout)["command"].split()
        separator = command.index("--")
        self.assertLess(command.index("--console=plain"), separator)
        self.assertLess(command.index("--no-scan"), separator)


class GradleRunStatusTest(GradleRunTestCase):
    def tearDown(self) -> None:
        self.doCleanups()
        super().tearDown()

    def status(self, workflow: str) -> dict:
        result = self.invoke("status", "--workflow", workflow)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLessEqual(len(result.stdout.encode()), GRADLE_RUN.MAX_SUMMARY_BYTES)
        def reject_constant(value: str) -> None:
            self.fail(f"status emitted a non-JSON number: {value}")
        return json.loads(result.stdout, parse_constant=reject_constant)

    def test_completion_is_retrievable_without_session_or_log(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(self.status(workflow)["state"], "idle")
        result = self.run_gradle(workflow, "targeted", "Does recovery work?", "print('BUILD SUCCESSFUL')")
        expected = json.loads(result.stdout)
        (self.root / workflow / expected["log"]).unlink()
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()}
        status = self.status(workflow)
        self.assertEqual(status["state"], "completed")
        self.assertEqual(status["result"], expected)
        self.assertEqual(status["result_sequence"], 1)
        self.assertEqual(status["run"]["question"], "Does recovery work?")
        self.assertIsInstance(status["run"]["wrapper_pid"], int)
        self.assertIsInstance(status["run"]["child_pid"], int)
        self.assertTrue(all(status[field] is None for field in GRADLE_RUN.STATUS_OWNER_FIELDS))
        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()})
        self.invoke("finish", "--workflow", workflow)
        self.assertEqual(self.status(workflow)["state"], "finished")

    def test_legacy_summary_does_not_reexpose_a_managed_log_path(self) -> None:
        workflow = self.create_workflow()
        directory = self.root / workflow
        log = directory / "0001.log"
        log.mkdir()
        result = self.run_gradle(workflow, "targeted", "Can the log open?", "raise AssertionError")
        self.assertEqual(result.returncode, 125)
        self.assertNotIn(str(log), result.stdout)
        self.assertIn("0001.log", json.loads(result.stdout)["launch_error"])
        path = directory / "ledger.json"
        ledger = json.loads(path.read_text())
        stored = ledger["runs"][0]["result"]
        stored.update(log=str(log), launch_error=f"Could not open {str(log)!r}")
        path.write_text(json.dumps(ledger))
        before = path.read_bytes()

        status = self.status(workflow)
        self.assertEqual(status["result"]["log"], "0001.log")
        self.assertEqual(status["result"]["launch_error"], "Could not open '0001.log'")
        self.assertNotIn(str(log), json.dumps(status))
        self.assertEqual(path.read_bytes(), before)

    def test_run_retains_the_build_result_when_pruning_a_log_fails(self) -> None:
        workflow = self.create_workflow()
        stale = self.root / workflow / "0099.log"
        stale.touch()
        unlink = Path.unlink

        def fail_pruning(path, *args, **kwargs):
            if path.name == stale.name:
                raise PermissionError(errno.EACCES, "cannot unlink log", str(path))
            return unlink(path, *args, **kwargs)

        with mock.patch.object(Path, "unlink", fail_pruning):
            result = self.run_gradle(workflow, "targeted", "Did the build pass?", "print('ok')")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        summary = json.loads(result.stdout)
        self.assertIn("cannot unlink log", summary["cleanup_error"])
        self.assertIn(stale.name, summary["cleanup_error"])
        self.assertNotIn(str(stale.parent.resolve()), result.stdout)
        self.assertEqual(self.status(workflow)["result"], summary)
        self.assertTrue(stale.exists())

    def test_failed_launch_reports_log_unlink_failure_without_its_path(self) -> None:
        workflow = self.create_workflow()
        log = self.root / workflow / "0001.log"
        unlink = Path.unlink

        def fail_unlink(path, *args, **kwargs):
            if path.name == log.name:
                raise PermissionError(errno.EACCES, "cannot unlink log", str(path))
            return unlink(path, *args, **kwargs)

        with (mock.patch.object(GRADLE_RUN.subprocess, "Popen", side_effect=FileNotFoundError("launch failed")),
              mock.patch.object(Path, "unlink", fail_unlink)):
            result = self.run_gradle(workflow, "targeted", "Did the build start?", "raise AssertionError")
        self.assertEqual((result.returncode, result.stderr), (125, ""))
        summary = json.loads(result.stdout)
        self.assertEqual(summary["launch_error"], "launch failed")
        self.assertIn("cannot unlink log", summary["cleanup_error"])
        self.assertIn(log.name, summary["cleanup_error"])
        self.assertNotIn(str(log.parent.resolve()), result.stdout)
        self.assertEqual(self.status(workflow)["result"], summary)
        self.assertTrue(log.exists())

    def test_failed_build_is_completed_and_result_is_bounded_and_redacted(self) -> None:
        workflow = self.create_workflow()
        result = self.run_gradle(workflow, "targeted", "Does token=secret-canary-42 remain hidden?", "import sys; print('token=secret-canary-42'); print('x' * 200000); sys.exit(7)")
        status = self.status(workflow)
        self.assertEqual(status["state"], "completed")
        self.assertEqual(status["result"]["exit_status"], 7)
        self.assertEqual(status["result"], json.loads(result.stdout))
        self.assertNotIn("secret-canary-42", json.dumps(status))

    def test_real_gradle_failure_fixtures(self) -> None:
        fixtures = Path(__file__).with_name("fixtures")
        cases = (
            ("compile-error.txt", [":compileJava"], "error: cannot find symbol"),
            ("junit-failure.txt", [":test"], "ArithmeticTest > addsTwoNumbers FAILED"),
            ("metalava-api-check.txt", [":checkApi"], "Removed method example.Library.removedMethod()"),
            ("cache-permission.txt", [], "fileHashes.lock (Operation not permitted)"),
        )
        secret = "secret-canary-274"
        for filename, failed_tasks, diagnostic in cases:
            with self.subTest(fixture=filename):
                fixture = fixtures / filename
                self.assertLess(fixture.stat().st_size, 20_000)
                workflow = self.create_workflow()
                result = self.run_gradle(
                    workflow, "targeted", "What failed?",
                    "import sys; from pathlib import Path; "
                    f"sys.stdout.buffer.write(Path({str(fixture)!r}).read_bytes()); "
                    f"sys.stdout.buffer.write(b'warning: token={secret}\\n'); sys.exit(1)",
                )

                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertLessEqual(len(result.stdout.encode()), GRADLE_RUN.MAX_SUMMARY_BYTES)
                summary = json.loads(result.stdout)
                self.assertEqual(summary["exit_status"], 1)
                self.assertEqual(summary["failed_tasks"], failed_tasks)
                self.assertIn(diagnostic, "\n".join(summary["excerpt"]))
                self.assertTrue(summary["failure_fingerprints"])
                self.assertIn("warning: token=[REDACTED]", summary["excerpt"])
                self.assertEqual(summary["log"], "0001.log")
                log = self.root / workflow / summary["log"]
                self.assertTrue(log.is_file())
                status = self.status(workflow)
                self.assertEqual(status["state"], "completed")
                self.assertEqual(status["result"], summary)
                for output in (result.stdout, json.dumps(status)):
                    self.assertNotIn(str(log), output)
                    self.assertNotIn(secret, output)

    def test_identity_is_persisted_before_launch_and_before_wait(self) -> None:
        workflow = self.create_workflow()
        ledger = self.root / workflow / "ledger.json"
        driver = (
            "import json, os, sys\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "launch = wrapper.subprocess.Popen\n"
            "wait = wrapper.wait_for_child\n"
            "def checked_launch(*args, **kwargs):\n"
            f"    active = json.load(open({str(ledger)!r}))['active_run']\n"
            "    assert active['wrapper_pid'] == os.getpid()\n"
            "    assert active['child_pid'] is None\n"
            "    return launch(*args, **kwargs)\n"
            "def checked_wait(child, sequence, workflow):\n"
            f"    active = json.load(open({str(ledger)!r}))['active_run']\n"
            "    assert active['child_pid'] == child.pid\n"
            "    assert active['sequence'] == sequence\n"
            "    return wait(child, sequence, workflow)\n"
            "wrapper.subprocess.Popen = checked_launch\n"
            "wrapper.wait_for_child = checked_wait\n"
            "raise SystemExit(wrapper.main())\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", driver, "--root", str(self.root), "run", "--workflow", workflow,
             "--scope", "targeted", "--question", "Is identity durable before waiting?", "--",
             str(self.gradle), "--", sys.executable, "-c", "print('ok')"],
            text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.status(workflow)["state"], "completed")

    def test_owned_startup_is_running_before_a_child_exists(self) -> None:
        for startup in ("log", "launch"):
            with self.subTest(startup=startup):
                workflow = self.create_workflow()
                ready = self.root.parent / f"startup-{startup}.ready"
                release = self.root.parent / f"startup-{startup}.release"
                driver = (
                    "import sys, time\nfrom pathlib import Path\n"
                    f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
                    "import gradle_run as wrapper\n"
                    "def gate():\n"
                    f"    Path({str(ready)!r}).touch()\n"
                    "    deadline = time.monotonic() + 15\n"
                    f"    while not Path({str(release)!r}).exists() and time.monotonic() < deadline: time.sleep(0.01)\n"
                    + ("original_open = Path.open\n"
                       "def open_log(path, *args, **kwargs):\n"
                       "    if path.name == '0001.log': gate()\n"
                       "    return original_open(path, *args, **kwargs)\n"
                       "Path.open = open_log\n" if startup == "log" else
                       "original_launch = wrapper.subprocess.Popen\n"
                       "def launch(*args, **kwargs):\n"
                       "    gate()\n"
                       "    return original_launch(*args, **kwargs)\n"
                       "wrapper.subprocess.Popen = launch\n")
                    + "raise SystemExit(wrapper.main())\n"
                )
                process = subprocess.Popen(
                    [sys.executable, "-c", driver, "--root", str(self.root), "run", "--workflow", workflow,
                     "--scope", "targeted", "--question", "Is startup owned before launch?", "--", str(self.gradle),
                     "--", sys.executable, "-c", "print('ok')"],
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                try:
                    deadline = time.monotonic() + 5
                    while not ready.exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(ready.exists(), "startup did not reach the gate")
                    status = self.status(workflow)
                    self.assertEqual(status["state"], "running")
                    self.assertEqual(status["run"]["wrapper_pid"], process.pid)
                    self.assertIsNone(status["run"]["child_pid"])
                    ledger_path = self.root / workflow / "ledger.json"
                    original = ledger_path.read_text()
                    for field in ("sequence", "wrapper_pid", "child_pid", "started_at"):
                        ledger = json.loads(original)
                        ledger["active_run"][field] = True
                        ledger_path.write_text(json.dumps(ledger))
                        self.assertEqual(self.status(workflow)["state"], "uncertain", field)
                    ledger_path.write_text(original)
                finally:
                    release.touch()
                    _stdout, stderr = process.communicate(timeout=5)
                self.assertEqual(process.returncode, 0, stderr)
                self.assertEqual(self.status(workflow)["state"], "completed")

    def test_unrecorded_wrapper_failure_is_uncertain(self) -> None:
        workflow = self.create_workflow()
        driver = (
            "import sys\n"
            f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            "import gradle_run as wrapper\n"
            "def fail_after_exit(child, sequence, workflow):\n"
            "    child.wait()\n"
            "    raise RuntimeError('simulated wrapper failure before recording result')\n"
            "wrapper.wait_for_child = fail_after_exit\n"
            "raise SystemExit(wrapper.main())\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", driver, "--root", str(self.root), "run", "--workflow", workflow,
             "--scope", "targeted", "--question", "Can the result survive a wrapper failure?", "--",
             str(self.gradle), "--", sys.executable, "-c", "print('ok')"],
            text=True, capture_output=True, timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)
        status = self.status(workflow)
        self.assertEqual(status["state"], "uncertain")
        self.assertIsNone(status["result"])

    def start_gated_run(self, workflow: str) -> tuple[subprocess.Popen, Path]:
        ready = self.root.parent / "status.ready"
        release = self.root.parent / "status.release"
        child = (
            "from pathlib import Path; import time\n"
            f"Path({str(ready)!r}).touch()\n"
            "deadline = time.monotonic() + 15\n"
            f"while not Path({str(release)!r}).exists() and time.monotonic() < deadline: time.sleep(0.01)\n"
            "print('BUILD SUCCESSFUL')\n"
        )
        wrapper = subprocess.Popen(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "run", "--workflow", workflow,
             "--scope", "targeted", "--question", "Does the gated run finish?", "--", str(self.gradle),
             "--", sys.executable, "-c", child],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.addCleanup(self.release_run, wrapper, release)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if ready.exists():
                status = self.status(workflow)
                if status["state"] == "running" and status["run"]["child_pid"] is not None:
                    return wrapper, release
            time.sleep(0.01)
        self.fail("active identity was not persisted")

    @staticmethod
    def release_run(wrapper: subprocess.Popen, release: Path) -> None:
        if wrapper.poll() is None:
            release.touch()
        wrapper.communicate(timeout=20)

    def test_concurrent_reads_return_active_identity_and_previous_result(self) -> None:
        workflow = self.create_workflow()
        previous = self.run_gradle(workflow, "targeted", "Does the first run pass?", "print('first result')")
        wrapper, release = self.start_gated_run(workflow)
        ledger = self.root / workflow / "ledger.json"
        before = ledger.read_bytes()
        readers = [subprocess.Popen(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "status", "--workflow", workflow],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) for _ in range(8)]
        for reader in readers:
            stdout, stderr = reader.communicate(timeout=5)
            self.assertEqual(reader.returncode, 0, stderr)
            status = json.loads(stdout)
            self.assertEqual(status["state"], "running")
            self.assertEqual(status["run"]["wrapper_pid"], wrapper.pid)
            self.assertGreater(status["run"]["child_pid"], 0)
            self.assertEqual(status["run"]["sequence"], 2)
            self.assertEqual(status["result_sequence"], 1)
            self.assertEqual(status["result"], json.loads(previous.stdout))
        self.assertEqual(ledger.read_bytes(), before)
        self.assertIsNone(wrapper.poll())
        release.touch()
        wrapper.communicate(timeout=5)
        self.assertEqual(self.status(workflow)["state"], "completed")
        self.assertEqual(self.status(workflow)["result_sequence"], 2)

    @unittest.skipUnless(os.name == "posix", "requires POSIX signals")
    def test_interrupted_result_is_retrievable(self) -> None:
        workflow = self.create_workflow()
        wrapper, _release = self.start_gated_run(workflow)
        wrapper.send_signal(signal.SIGTERM)
        stdout, stderr = wrapper.communicate(timeout=10)
        self.assertEqual(wrapper.returncode, 128 + signal.SIGTERM, stderr)
        status = self.status(workflow)
        self.assertEqual(status["state"], "interrupted")
        self.assertEqual(status["result"], json.loads(stdout))
        self.assertEqual(status["result"]["interrupted_signal"], signal.SIGTERM)

    def test_stale_identity_is_uncertain_even_when_pid_exists(self) -> None:
        workflow = self.create_workflow()
        path = self.root / workflow / "ledger.json"
        ledger = json.loads(path.read_text())
        for pid in (os.getpid(), 999999999):
            with self.subTest(pid=pid):
                ledger["active_run"] = {"sequence": 1, "wrapper_pid": pid, "child_pid": pid, "started_at": 1.0}
                path.write_text(json.dumps(ledger))
                self.assertEqual(self.status(workflow)["state"], "uncertain")
                attempted = self.run_gradle(workflow, "targeted", "May this duplicate a build?", "raise Exception('must not launch')")
                self.assertEqual(attempted.returncode, 2)
                self.assertEqual(self.invoke("finish", "--workflow", workflow).returncode, 2)
                self.assertEqual(json.loads(path.read_text()), ledger)

    def test_rejected_writer_cannot_make_a_stale_run_look_running(self) -> None:
        for operation in ("run", "finish"):
            with self.subTest(operation=operation):
                workflow = self.create_workflow()
                path = self.root / workflow / "ledger.json"
                ledger = json.loads(path.read_text())
                ledger["active_run"] = {
                    "sequence": 1, "wrapper_pid": 999999999,
                    "child_pid": 999999998, "started_at": 1.0,
                }
                path.write_text(json.dumps(ledger))
                if operation == "finish":
                    (path.parent / "0001.run.lock").write_bytes(b"\0")
                ready = self.root.parent / f"{operation}.ready"
                release = self.root.parent / f"{operation}.release"
                driver = (
                    "import argparse, sys, time\nfrom pathlib import Path\n"
                    f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
                    "import gradle_run as wrapper\n"
                    f"root = Path({str(self.root)!r})\n"
                    f"with wrapper.WorkflowLock(wrapper.lock_path(root, {workflow!r})):\n"
                    f"    Path({str(ready)!r}).touch()\n"
                    "    deadline = time.monotonic() + 15\n"
                    f"    while not Path({str(release)!r}).exists() and time.monotonic() < deadline: time.sleep(0.01)\n"
                    "    try:\n"
                    + (f"        wrapper.finish_locked(root, {workflow!r})\n" if operation == "finish" else
                       f"        wrapper.run_locked(root, argparse.Namespace(workflow={workflow!r}), ['gradlew'])\n")
                    + "    except ValueError as error:\n        print(error, file=sys.stderr)\n        sys.exit(2)\n"
                )
                holder = subprocess.Popen(
                    [sys.executable, "-c", driver], text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                try:
                    deadline = time.monotonic() + 5
                    while not ready.exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(ready.exists(), "lock holder did not start")
                    self.assertEqual(self.status(workflow)["state"], "uncertain")
                    self.assertEqual(json.loads(path.read_text()), ledger)
                finally:
                    release.touch()
                    _stdout, stderr = holder.communicate(timeout=5)
                self.assertEqual(holder.returncode, 2, stderr)
                self.assertIn("uncertain run", stderr)

    def test_malformed_terminal_collections_are_uncertain(self) -> None:
        workflow = self.create_workflow()
        path = self.root / workflow / "ledger.json"
        ledger = json.loads(path.read_text())
        ledger["run_count"] = 1
        for field in ("excerpt", "warning_fingerprints", "failure_fingerprints", "failed_tasks"):
            for invalid in (None, "wrong collection", [None]):
                with self.subTest(field=field, invalid=invalid):
                    for excerpt in ("ok", "x" * 20000):
                        result = {"exit_status": 0, "excerpt": [excerpt], field: invalid}
                        ledger["runs"] = [{
                            "sequence": 1, "state": "completed", "exit_status": 0, "result": result,
                        }]
                        path.write_text(json.dumps(ledger))
                        self.assertEqual(self.status(workflow)["state"], "uncertain")
                        self.assertEqual(json.loads(path.read_text()), ledger)

    def test_boolean_terminal_numbers_are_uncertain(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(self.run_gradle(workflow, "targeted", "Does validation pass?", "print('warning: sample')").returncode, 0)
        path = self.root / workflow / "ledger.json"
        original = path.read_text()
        for field in ("result_exit", "entry_exit", "both_exits", "sequence", "run_count", "result_signal", "entry_signal", "both_signals", "warning_count"):
            for value in (False, True):
                with self.subTest(field=field, value=value):
                    ledger = json.loads(original)
                    entry = ledger["runs"][-1]
                    if field in ("result_exit", "entry_exit", "both_exits"):
                        entry["exit_status"] = entry["result"]["exit_status"] = int(value)
                        if field != "entry_exit":
                            entry["result"]["exit_status"] = value
                        if field != "result_exit":
                            entry["exit_status"] = value
                    elif field == "sequence":
                        entry["sequence"] = value
                    elif field == "run_count":
                        ledger["run_count"] = value
                    elif field in ("result_signal", "entry_signal", "both_signals"):
                        entry["state"] = "interrupted"
                        entry["exit_status"] = entry["result"]["exit_status"] = 128 + int(value)
                        entry["interrupted_signal"] = entry["result"]["interrupted_signal"] = int(value)
                        if field != "entry_signal":
                            entry["result"]["interrupted_signal"] = value
                        if field != "result_signal":
                            entry["interrupted_signal"] = value
                    else:
                        entry["result"]["warning_fingerprints"][0]["count"] = value
                    path.write_text(json.dumps(ledger))
                    self.assertEqual(self.status(workflow)["state"], "uncertain")
                    self.assertEqual(json.loads(path.read_text()), ledger)

    def test_contradictory_terminal_evidence_is_uncertain(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(self.run_gradle(workflow, "targeted", "Does validation pass?", "print('warning: sample')").returncode, 0)
        path = self.root / workflow / "ledger.json"
        original = path.read_text()
        mutations = (
            "completed_result_signal", "completed_entry_signal", "completed_negative_exit",
            "interrupted_success", "interrupted_mismatched_signals", "interrupted_missing_entry_signal",
            "interrupted_impossible_wrapped_signal", "interrupted_impossible_child_signal",
            "zero_sequence", "negative_sequence", "zero_diagnostic_count", "negative_diagnostic_count",
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                ledger = json.loads(original)
                entry = ledger["runs"][-1]
                if mutation.startswith("interrupted_"):
                    entry["state"] = "interrupted"
                    entry["exit_status"] = entry["result"]["exit_status"] = 143
                    entry["interrupted_signal"] = entry["result"]["interrupted_signal"] = 15
                if mutation == "completed_result_signal":
                    entry["result"]["interrupted_signal"] = True
                elif mutation == "completed_entry_signal":
                    entry["interrupted_signal"] = 15
                elif mutation == "completed_negative_exit":
                    entry["exit_status"] = entry["result"]["exit_status"] = -15
                elif mutation == "interrupted_success":
                    entry["exit_status"] = entry["result"]["exit_status"] = 0
                elif mutation == "interrupted_mismatched_signals":
                    entry["interrupted_signal"] = 2
                elif mutation == "interrupted_missing_entry_signal":
                    del entry["interrupted_signal"]
                elif mutation.startswith("interrupted_impossible_"):
                    invalid_signal = max(signal.valid_signals()) + 1
                    entry["interrupted_signal"] = entry["result"]["interrupted_signal"] = invalid_signal
                    entry["exit_status"] = entry["result"]["exit_status"] = (
                        -invalid_signal if mutation.endswith("child_signal") else 128 + invalid_signal
                    )
                elif mutation in ("zero_sequence", "negative_sequence"):
                    entry["sequence"] = ledger["run_count"] = 0 if mutation == "zero_sequence" else -1
                else:
                    entry["result"]["warning_fingerprints"][0]["count"] = 0 if mutation == "zero_diagnostic_count" else -1
                path.write_text(json.dumps(ledger))
                self.assertEqual(self.status(workflow)["state"], "uncertain")
                self.assertEqual(json.loads(path.read_text()), ledger)

    @unittest.skipUnless(os.name == "posix", "requires POSIX signals")
    def test_child_signal_result_is_retrievable(self) -> None:
        workflow = self.create_workflow()
        result = self.run_gradle(workflow, "targeted", "Can a child signal be recovered?", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)")
        status = self.status(workflow)
        self.assertEqual(status["state"], "interrupted")
        self.assertEqual(status["result"], json.loads(result.stdout))
        self.assertEqual(status["result"]["exit_status"], -signal.SIGTERM)
        self.assertEqual(status["result"]["interrupted_signal"], signal.SIGTERM)

    def test_failed_build_result_is_retrievable(self) -> None:
        workflow = self.create_workflow()
        result = self.run_gradle(workflow, "targeted", "Can a build failure be recovered?", "raise SystemExit(7)")
        self.assertEqual(result.returncode, 7)
        status = self.status(workflow)
        self.assertEqual(status["state"], "completed")
        self.assertEqual(status["result"], json.loads(result.stdout))
        self.assertEqual(status["result"]["exit_status"], 7)

    def test_nonfinite_ledger_numbers_are_uncertain(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(self.run_gradle(workflow, "targeted", "Does recovery stay valid JSON?", "print('ok')").returncode, 0)
        path = self.root / workflow / "ledger.json"
        original = path.read_text()
        for location in ("result", "identity", "nested", "active"):
            for token in ("NaN", "Infinity", "-Infinity", "1e309", "-1e309"):
                with self.subTest(location=location, token=token):
                    ledger = json.loads(original)
                    entry = ledger["runs"][-1]
                    marker = "NONFINITE_NUMBER"
                    if location == "result":
                        entry["result"]["elapsed_seconds"] = marker
                    elif location == "identity":
                        entry["started_at"] = marker
                    elif location == "nested":
                        entry["result"]["details"] = {"samples": [marker]}
                    else:
                        ledger["active_run"] = {
                            "sequence": 2, "wrapper_pid": os.getpid(),
                            "child_pid": None, "started_at": marker,
                        }
                    path.write_text(json.dumps(ledger).replace(json.dumps(marker), token))
                    before = path.read_bytes()
                    self.assertEqual(self.status(workflow)["state"], "uncertain")
                    self.assertEqual(path.read_bytes(), before)

    def test_invalid_identity_in_latest_or_retained_history_blocks_new_runs(self) -> None:
        workflow = self.create_workflow()
        for _ in range(2):
            self.assertEqual(self.run_gradle(workflow, "targeted", "Does it pass?", "pass").returncode, 0)
        directory = self.root / workflow
        path = directory / "ledger.json"
        original = json.loads(path.read_text())
        for index in (0, 1):
            with self.subTest(index=index):
                ledger = json.loads(json.dumps(original))
                ledger["runs"][index]["cwd"] = ""
                path.write_text(json.dumps(ledger))
                self.assertEqual(self.status(workflow)["state"], "uncertain")
                result = self.run_gradle(workflow, "targeted", "Can this run?", "raise AssertionError")
                self.assertIn("uncertain run", result.stderr)
                self.assertEqual(json.loads(path.read_text()), ledger)
        interrupted = {**original["runs"][-1], "state": "interrupted", "exit_status": -signal.SIGINT,
                       "interrupted_signal": signal.SIGINT,
                       "result": {"exit_status": -signal.SIGINT, "interrupted_signal": signal.SIGINT}}
        path.write_text(json.dumps({**original, "runs": [original["runs"][0], interrupted]}))
        self.assertEqual(GRADLE_RUN.require_settled_ledger(directory)["runs"][-1]["state"], "interrupted")
        interrupted["cwd"] = ""
        path.write_text(json.dumps({**original, "runs": [original["runs"][0], interrupted]}))
        self.assertIsInstance(GRADLE_RUN.read_ledger(directory), GRADLE_RUN.UncertainLedger)

    def test_busy_status_reports_the_persisted_idle_or_completed_state(self) -> None:
        workflow = self.create_workflow()
        lock = GRADLE_RUN.lock_path(self.root, workflow)
        with GRADLE_RUN.WorkflowLock(lock):
            self.assertEqual(self.status(workflow)["state"], "idle")
        self.assertEqual(self.run_gradle(workflow, "targeted", "Did it pass?", "pass").returncode, 0)
        with GRADLE_RUN.WorkflowLock(lock):
            status = self.status(workflow)
        self.assertEqual(status["state"], "completed")
        self.assertEqual(status["result"]["exit_status"], 0)

    def test_busy_status_requires_a_valid_active_identity(self) -> None:
        workflow = self.create_workflow()
        directory = self.root / workflow
        path = directory / "ledger.json"
        ledger = json.loads(path.read_text())
        identity = {
            "sequence": 1, "wrapper_pid": os.getpid(), "child_pid": None, "started_at": 1,
            "cwd": str(directory), "scope": "targeted", "question": "Did it pass?", "command": "gradlew",
            "log": "0001.log",
        }
        with GRADLE_RUN.WorkflowLock(GRADLE_RUN.lock_path(self.root, workflow)), GRADLE_RUN.WorkflowLock(directory / "0001.run.lock"):
            ledger["active_run"] = identity
            path.write_text(json.dumps(ledger))
            status = self.status(workflow)
            self.assertEqual(status["state"], "running")
            self.assertIs(status["owner_lock_held"], True)
            self.assertIs(status["recovery_marker_present"], False)
            self.assertEqual(status["wrapper_pid_presence"], "live")
            self.assertIsNone(status["child_pid_presence"])
            for key, value in {"started_at": 0, "child_pid": os.getpid(), "scope": "", "cwd": "",
                               "question": "", "command": "", "log": "bogus"}.items():
                with self.subTest(key=key):
                    ledger["active_run"] = {**identity, key: value}
                    path.write_text(json.dumps(ledger))
                    self.assertEqual(self.status(workflow)["state"], "uncertain")

    def test_unheld_and_unavailable_owner_locks_are_distinguished(self) -> None:
        workflow = self.create_workflow()
        directory = self.root / workflow
        path = directory / "ledger.json"
        ledger = json.loads(path.read_text())
        ledger["active_run"] = {
            "sequence": 1, "wrapper_pid": os.getpid(), "child_pid": None, "started_at": 1,
            "cwd": str(directory), "scope": "targeted", "question": "Did it pass?", "command": "gradlew",
            "log": "0001.log",
        }
        path.write_text(json.dumps(ledger))
        owner_lock = directory / "0001.run.lock"
        snapshot = self.status(workflow)
        self.assertEqual(snapshot["state"], "uncertain")
        self.assertIsNone(snapshot["owner_lock_held"])
        self.assertFalse(owner_lock.exists())
        owner_lock.touch()
        with mock.patch.object(GRADLE_RUN, "process_presence", return_value="unverifiable"):
            snapshot = GRADLE_RUN.status_snapshot(directory, workflow, busy=False)
        self.assertEqual(snapshot["state"], "uncertain")
        self.assertIs(snapshot["owner_lock_held"], False)
        self.assertIs(snapshot["recovery_marker_present"], False)
        self.assertEqual(snapshot["wrapper_pid_presence"], "unverifiable")

    def test_log_open_failure_is_the_latest_recoverable_result(self) -> None:
        for prior_success in (False, True):
            with self.subTest(prior_success=prior_success):
                workflow = self.create_workflow()
                if prior_success:
                    self.assertEqual(self.run_gradle(workflow, "targeted", "Does the first run pass?", "print('ok')").returncode, 0)
                sequence = 2 if prior_success else 1
                (self.root / workflow / f"{sequence:04d}.log").mkdir()
                result = self.run_gradle(workflow, "targeted", "Can this log be opened?", "raise Exception('must not launch')")
                self.assertEqual(result.returncode, 125, result.stderr)
                status = self.status(workflow)
                self.assertEqual(status["state"], "completed")
                self.assertEqual(status["result_sequence"], sequence)
                self.assertEqual(status["result"], json.loads(result.stdout))
                self.assertIn("launch_error", status["result"])
                self.assertEqual(status["result"]["exit_status"], 125)
                self.assertIsNone(status["run"]["child_pid"])
                self.assertEqual(self.run_gradle(workflow, "targeted", "Can the next run recover?", "print('ok')").returncode, 0)

    @unittest.skipUnless(os.name == "posix", "requires POSIX signals")
    def test_interruption_during_startup_failure_is_preserved(self) -> None:
        for failure, signum in (("log", signal.SIGTERM), ("launch", signal.SIGINT)):
            with self.subTest(failure=failure):
                workflow = self.create_workflow()
                driver = (
                    "import signal, sys\nfrom pathlib import Path\n"
                    f"sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
                    "import gradle_run as wrapper\n"
                    "def fail(*args, **kwargs):\n"
                    f"    signal.raise_signal({int(signum)})\n"
                    "    raise PermissionError('simulated startup denial')\n"
                    + ("original_open = Path.open\n"
                       "def open_log(path, *args, **kwargs):\n"
                       "    if path.name == '0001.log': return fail()\n"
                       "    return original_open(path, *args, **kwargs)\n"
                       "Path.open = open_log\n" if failure == "log" else
                       "wrapper.subprocess.Popen = fail\n")
                    + "raise SystemExit(wrapper.main())\n"
                )
                result = subprocess.run(
                    [sys.executable, "-c", driver, "--root", str(self.root), "run", "--workflow", workflow,
                     "--scope", "targeted", "--question", "Is a startup signal preserved?", "--", str(self.gradle)],
                    text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 128 + signum, result.stderr)
                status = self.status(workflow)
                self.assertEqual(status["state"], "interrupted")
                self.assertEqual(status["result"], json.loads(result.stdout))
                self.assertEqual(status["result"]["interrupted_signal"], signum)
                self.assertIn("launch_error", status["result"])
                self.assertIsNone(status["run"]["child_pid"])

    def test_incomplete_state_is_uncertain_and_never_repaired(self) -> None:
        workflow = self.create_workflow()
        path = self.root / workflow / "ledger.json"
        cases = ["{", "[]", json.dumps({"workflow": workflow, "runs": [], "active_run": {}}),
                 json.dumps({"workflow": workflow, "runs": [], "run_count": 1}),
                 json.dumps({"workflow": workflow, "runs": [], "run_count": False}),
                 json.dumps({"workflow": workflow, "runs": [], "run_count": True}),
                 json.dumps({"workflow": workflow, "runs": [{"sequence": 1, "exit_status": 0}]})]
        for content in cases:
            with self.subTest(content=content):
                path.write_text(content)
                self.assertEqual(self.status(workflow)["state"], "uncertain")
                result = self.run_gradle(workflow, "targeted", "May this run?", "raise AssertionError")
                self.assertNotEqual(result.returncode, 0)
                self.assertNotEqual(self.invoke("finish", "--workflow", workflow).returncode, 0)
                self.assertEqual(path.read_text(), content)
        lock = self.root / f"{workflow}.lock"
        lock.unlink()
        self.assertEqual(self.status(workflow)["state"], "uncertain")
        self.assertFalse(lock.exists())

    def test_unknown_and_invalid_ids_do_not_create_files(self) -> None:
        self.root.mkdir()
        for operation in ("status", "finish", "run"):
            for workflow in ("a" * 32, "../escape"):
                args = ("--scope", "targeted", "--question", "Did it pass?", "--", str(self.gradle)) if operation == "run" else ()
                result = self.invoke(operation, "--workflow", workflow, *args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(list(self.root.iterdir()), [])


class GradleRunRecoveryTest(GradleRunTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.workflow = self.create_workflow()
        self.directory = self.root / self.workflow
        self.path = self.directory / "ledger.json"
        self.ledger = json.loads(self.path.read_text())

    def save_active(self, **changes) -> dict:
        sequence = self.ledger["run_count"] + 1
        active = {
            "sequence": sequence, "wrapper_pid": 1200, "child_pid": 1204,
            "started_at": 1.25, "cwd": str(self.root.parent), "scope": "targeted",
            "question": "Does the build pass?", "command": "./gradlew test --no-scan",
            "log": f"{sequence:04d}.log",
        }
        active.update(changes)
        self.ledger["active_run"] = active
        self.path.write_text(json.dumps(self.ledger))
        return active

    def recovery_args(self, **changes) -> list[str]:
        settings = {"workflow": self.workflow, "sequence": "1", "reason": "Ownership investigated"}
        settings.update(changes)
        arguments = ["recover", "--no-live-descendants"]
        for key, value in settings.items():
            if value is not None:
                arguments.extend((f"--{key}", value))
        return arguments

    def recover(self, **changes) -> tuple[int, str, str]:
        args = [str(SCRIPT), "--root", str(self.root), *self.recovery_args(**changes)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "argv", args),
            mock.patch.object(sys, "stdout", stdout),
            mock.patch.object(sys, "stderr", stderr),
        ):
            code = GRADLE_RUN.main()
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_refused(self, message: str, **changes) -> None:
        before = self.path.read_bytes()
        code, output, error = self.recover(**changes)
        self.assertEqual(code, 2, error)
        self.assertEqual(output, "")
        self.assertIn(message, error)
        self.assertEqual(self.path.read_bytes(), before)

    def status(self) -> dict:
        result = self.invoke("status", "--workflow", self.workflow)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_abandonment_preserves_identity_and_log_and_allows_a_later_run(self) -> None:
        previous = self.run_gradle(self.workflow, "targeted", "Previous run?", "raise SystemExit(7)")
        self.assertEqual(previous.returncode, 7, previous.stderr)
        self.ledger = json.loads(self.path.read_text())
        active = self.save_active()
        log = self.directory / active["log"]
        raw_output = b"BUILD SUCCESSFUL\nraw output which proves no outcome\n"
        log.write_bytes(raw_output)
        before = self.path.read_bytes(), self.path.stat().st_mtime_ns

        uncertain = self.status()
        self.assertEqual(uncertain["state"], "uncertain")
        self.assertEqual(uncertain["run"]["sequence"], 2)
        self.assertEqual(uncertain["result_sequence"], 1)
        self.assertEqual(uncertain["result"]["exit_status"], 7)
        refused = self.run_gradle(self.workflow, "targeted", "Would this duplicate?", "print('unexpected')")
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(self.invoke("finish", "--workflow", self.workflow).returncode, 2)
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_mtime_ns), before)

        open_path = Path.open
        write_ledger = GRADLE_RUN.write_ledger

        def fail_on_log_open(path, *args, **kwargs):
            self.assertNotEqual(path.suffix, ".log", "recovery opened a raw log")
            return open_path(path, *args, **kwargs)

        def write_under_both_locks(directory, ledger):
            for lock in (GRADLE_RUN.lock_path(self.root, self.workflow), directory / "0002.run.lock"):
                with self.assertRaises(GRADLE_RUN.WorkflowBusy), GRADLE_RUN.WorkflowLock(lock):
                    self.fail("recovery released a lock before writing")
            write_ledger(directory, ledger)

        reason = "Ownership investigated. " + "é" * 510 + "\ntoken=secret-value"
        with (
            mock.patch.object(Path, "open", fail_on_log_open),
            mock.patch.object(GRADLE_RUN, "write_ledger", side_effect=write_under_both_locks),
            mock.patch.object(GRADLE_RUN, "process_presence", return_value="absent") as probe,
        ):
            code, output, error = self.recover(sequence="2", reason=reason)
        self.assertEqual(code, 0, error)
        self.assertEqual(probe.call_args_list, [mock.call(1200), mock.call(1204)])
        self.assertEqual(json.loads(output)["result"], {"outcome": "unknown"})
        self.assertEqual(log.read_bytes(), raw_output)
        ledger = json.loads(self.path.read_text())
        self.assertNotIn("active_run", ledger)
        self.assertEqual(ledger["run_count"], 2)
        self.assertEqual(ledger["runs"][0], self.ledger["runs"][0])
        entry = ledger["runs"][-1]
        self.assertEqual({key: entry[key] for key in active}, active)
        self.assertNotIn("exit_status", entry)
        self.assertNotIn("interrupted_signal", entry)
        self.assertLessEqual(len(entry["recovery_reason"].encode()), GRADLE_RUN.MAX_RECOVERY_REASON_BYTES)
        self.assertNotIn("secret-value", self.path.read_text())
        abandoned = self.status()
        self.assertEqual(abandoned["state"], "abandoned")
        self.assertEqual(abandoned["result_sequence"], 2)
        self.assertEqual(abandoned["result"], {"outcome": "unknown"})
        self.assert_refused("expected recoverable active run", sequence="2")

        subsequent = self.run_gradle(self.workflow, "targeted", "Subsequent run?", "print('BUILD SUCCESSFUL')")
        self.assertEqual(subsequent.returncode, 0, subsequent.stderr)
        completed = self.status()
        self.assertEqual(completed["state"], "completed")
        self.assertEqual(completed["result_sequence"], 3)
        self.assertEqual(completed["result"]["exit_status"], 0)
        self.assertTrue(log.is_file())
        self.assertEqual(self.invoke("finish", "--workflow", self.workflow).returncode, 0)
        self.assertFalse(log.exists())

    def test_prelaunch_abandonment_preserves_bounded_retention(self) -> None:
        self.save_active(child_pid=None)
        first_log = self.directory / "0001.log"
        first_log.write_bytes(b"partial output")
        with (
            mock.patch.object(GRADLE_RUN, "MAX_LEDGER_RUNS", 2),
            mock.patch.object(GRADLE_RUN, "process_presence", return_value="absent") as probe,
        ):
            for sequence in range(1, 4):
                self.save_active(child_pid=None)
                code, _, error = self.recover(sequence=str(sequence), reason="Checked\ntoken=sensitive")
                self.assertEqual(code, 0, error)
                self.ledger = json.loads(self.path.read_text())
                self.assertEqual(self.ledger["runs"][-1]["recovery_reason"], "Checked\ntoken=[REDACTED]")
                self.assertEqual(first_log.exists(), sequence < 3)
                self.assertEqual((self.directory / "0001.recovery.run.lock").exists(), sequence < 3)
        self.assertEqual(probe.call_args_list, [mock.call(1200)] * 3)
        self.assertEqual(self.ledger["runs_truncated"], 1)
        self.assertEqual([entry["sequence"] for entry in self.ledger["runs"]], [2, 3])

    def test_missing_arguments_wrong_sequence_and_unknown_workflow_refuse(self) -> None:
        self.save_active()
        before = self.path.read_bytes()
        args = self.recovery_args()
        args.remove("--no-live-descendants")
        for command in (args, self.recovery_args(reason=None), self.recovery_args(sequence=None)):
            self.assertEqual(self.invoke(*command).returncode, 2)
            self.assertEqual(self.path.read_bytes(), before)
        self.assert_refused("recovery requires", reason="  ")
        self.assert_refused("recovery requires", sequence="0")
        self.assert_refused("expected recoverable active run", sequence="2")
        before_paths = sorted(self.root.iterdir())
        self.assert_refused("unknown or invalid workflow", workflow="f" * 32)
        self.assertEqual(sorted(self.root.iterdir()), before_paths)

    def test_malformed_identity_and_inconsistent_prior_history_refuse_before_probing(self) -> None:
        with mock.patch.object(GRADLE_RUN, "process_presence") as probe:
            for changes in (
                {"sequence": True}, {"sequence": 2, "log": "0002.log"},
                {"wrapper_pid": True}, {"wrapper_pid": 0}, {"child_pid": -1},
                {"child_pid": 2**32}, {"child_pid": 1200}, {"started_at": True},
                {"started_at": 0}, {"log": "../0001.log"}, {"cwd": ""}, {"scope": "other"},
                {"exit_status": 0},
            ):
                with self.subTest(changes=changes):
                    self.save_active(**changes)
                    sequence = "2" if changes.get("sequence") == 2 else "1"
                    self.assert_refused("expected recoverable active run", sequence=sequence)
            self.save_active().pop("child_pid")
            self.path.write_text(json.dumps(self.ledger))
            self.assert_refused("expected recoverable active run")
            self.ledger["run_count"] = 1
            self.save_active()
            self.assert_refused("expected recoverable active run", sequence="2")
            self.ledger["runs"] = [{"sequence": 1, "state": "completed", "exit_status": 0}]
            self.save_active()
            self.assert_refused("expected recoverable active run", sequence="2")
            probe.assert_not_called()

    def test_held_locks_and_live_or_unverifiable_owners_refuse(self) -> None:
        self.save_active()
        with mock.patch.object(GRADLE_RUN, "process_presence") as probe:
            for lock in (GRADLE_RUN.lock_path(self.root, self.workflow), self.directory / "0001.run.lock"):
                with self.subTest(lock=lock), GRADLE_RUN.WorkflowLock(lock):
                    self.assert_refused("workflow is busy")
            probe.assert_not_called()
            for owner, outcomes in (("wrapper_pid", ["live"]), ("child_pid", ["absent", "unverifiable"])):
                with self.subTest(owner=owner):
                    probe.reset_mock()
                    probe.side_effect = outcomes
                    self.assert_refused(f"{owner} {self.ledger['active_run'][owner]} is {outcomes[-1]}")
                    self.assertEqual(probe.call_count, len(outcomes))

    def test_status_during_recovery_refusal_and_success(self) -> None:
        self.save_active()
        before = self.path.read_bytes()
        for presence, code, final_state in (("live", 2, "uncertain"), ("absent", 0, "abandoned")):
            with self.subTest(presence=presence):
                def probe(_pid):
                    with mock.patch.object(GRADLE_RUN, "process_presence", return_value=presence):
                        status = self.status()
                    self.assertEqual(status["state"], "uncertain")
                    self.assertEqual(status["run"]["sequence"], 1)
                    self.assertIsNone(status["result"])
                    self.assertIs(status["owner_lock_held"], True)
                    self.assertIs(status["recovery_marker_present"], True)
                    self.assertEqual(status["wrapper_pid_presence"], presence)
                    self.assertEqual(status["child_pid_presence"], presence)
                    return presence

                with mock.patch.object(GRADLE_RUN, "process_presence", side_effect=probe) as check:
                    actual, _, error = self.recover()
                self.assertEqual(actual, code, error)
                self.assertEqual(check.call_count, 1 if presence == "live" else 2)
                self.assertEqual(self.status()["state"], final_state)
                if presence == "live":
                    self.assertEqual(self.path.read_bytes(), before)

    def test_recovery_refuses_noncanonical_retained_log_without_probing_or_pruning(self) -> None:
        previous = self.run_gradle(self.workflow, "targeted", "Previous run?", "print('previous')")
        self.assertEqual(previous.returncode, 0, previous.stderr)
        self.ledger = json.loads(self.path.read_text())
        prior = self.ledger["runs"][0]
        canonical = prior.pop("log")
        active = self.save_active()
        active_log = self.directory / active["log"]
        active_log.write_bytes(b"active log")
        prior_log = self.directory / canonical
        before_logs = {path: path.read_bytes() for path in (prior_log, active_log)}
        with (
            mock.patch.object(GRADLE_RUN, "process_presence") as probe,
            mock.patch.object(GRADLE_RUN, "prune_logs") as prune,
        ):
            for log in (None, "0002.log", "./0001.log"):
                with self.subTest(log=log):
                    if log is not None:
                        prior["log"] = log
                    self.save_active()
                    self.assert_refused("expected recoverable active run", sequence="2")
                    self.assertEqual({path: path.read_bytes() for path in before_logs}, before_logs)
            probe.assert_not_called()
            prune.assert_not_called()

    def test_recovery_reports_committed_abandonment_when_pruning_fails(self) -> None:
        self.save_active()
        stale = self.directory / "0099.log"
        stale.touch()
        unlink = Path.unlink

        def fail_pruning(path, *args, **kwargs):
            if path.name != stale.name:
                return unlink(path, *args, **kwargs)
            status = self.status()
            self.assertEqual(status["state"], "abandoned")
            self.assertEqual(status["result_sequence"], 1)
            raise PermissionError(errno.EACCES, "cannot prune old log", str(path))

        with (
            mock.patch.object(GRADLE_RUN, "process_presence", return_value="absent"),
            mock.patch.object(Path, "unlink", fail_pruning),
        ):
            code, output, error = self.recover()
        self.assertEqual(code, 1, error)
        self.assertEqual(json.loads(output), {
            "workflow": self.workflow, "state": "abandoned", "result_sequence": 1,
            "result": {"outcome": "unknown"}, "cleanup_error": "[Errno 13] cannot prune old log: '0099.log'",
        })
        self.assertNotIn(str(stale.parent.resolve()), output)
        self.assertEqual(self.status()["result"], {"outcome": "unknown"})
        self.assert_refused("expected recoverable active run")

    def test_recovery_refuses_escaped_surrogate_in_identity_before_probing(self) -> None:
        with mock.patch.object(GRADLE_RUN, "process_presence") as probe:
            for field in ("cwd", "question", "command"):
                with self.subTest(field=field):
                    self.save_active(**{field: "invalid\ud800"})
                    self.assertIn(b"\\ud800", self.path.read_bytes())
                    self.assert_refused("expected recoverable active run")
                    status = self.status()
                    self.assertEqual(status["state"], "uncertain")
                    self.assertIsNone(status["run"][field])
            probe.assert_not_called()

    def test_contradictory_abandoned_result_stays_uncertain(self) -> None:
        active = self.save_active()
        entry = {**active, "state": "abandoned", "recovery_reason": "Checked", "result": {"outcome": "unknown"}}
        self.ledger.update(run_count=1, runs=[entry])
        del self.ledger["active_run"]
        for changes in (
            {"exit_status": 0}, {"interrupted_signal": 2}, {"recovery_reason": ""},
            {"result": {"outcome": "unknown", "exit_status": 0}}, {"log": "0002.log"},
        ):
            with self.subTest(changes=changes):
                self.ledger["runs"] = [entry | changes]
                self.path.write_text(json.dumps(self.ledger))
                before = self.path.read_bytes()
                status = self.invoke("status", "--workflow", self.workflow)
                self.assertEqual(json.loads(status.stdout)["state"], "uncertain")
                self.assertEqual(self.invoke("finish", "--workflow", self.workflow).returncode, 2)
                self.assertEqual(self.path.read_bytes(), before)


class GradleRunHeartbeatTest(unittest.TestCase):
    def test_wait_blocks_between_a_finite_number_of_heartbeats(self) -> None:
        child = mock.Mock()
        child.wait.return_value = 0
        timers = [mock.Mock() for _ in GRADLE_RUN.HEARTBEAT_DELAYS]

        with mock.patch.object(GRADLE_RUN.threading, "Timer", side_effect=timers) as timer:
            result = GRADLE_RUN.wait_for_child(child, sequence=1)

        self.assertEqual(result, 0)
        child.wait.assert_called_once_with()
        self.assertEqual(timer.call_count, len(GRADLE_RUN.HEARTBEAT_DELAYS))
        for item in timers:
            item.start.assert_called_once_with()
            item.cancel.assert_called_once_with()
            item.join.assert_not_called()

    def test_heartbeat_only_prints_while_the_child_is_running(self) -> None:
        child = mock.Mock()
        child.poll.side_effect = [None, 0]

        with mock.patch.object(GRADLE_RUN.os, "write") as write:
            GRADLE_RUN.emit_heartbeat(child, sequence=1, delay=30.0)
            GRADLE_RUN.emit_heartbeat(child, sequence=1, delay=60.0)

        write.assert_called_once()
        fd, payload = write.call_args.args
        self.assertEqual(fd, 2)
        self.assertEqual(len(payload.decode("utf-8").splitlines()), 1)

    def test_terminate_child_tolerates_killpg_permission_error(self) -> None:
        child = subprocess.Popen(
            [sys.executable, "-c", "pass"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **GRADLE_RUN.process_launch_options(os.name),
        )
        calls = 0
        real_killpg = os.killpg

        def eperm_on_term(pid: int, sig: int) -> None:
            nonlocal calls
            calls += 1
            if sig == signal.SIGTERM:
                raise PermissionError(errno.EPERM, "Operation not permitted")
            real_killpg(pid, sig)

        with mock.patch.object(GRADLE_RUN.os, "killpg", side_effect=eperm_on_term):
            GRADLE_RUN.terminate_child(child, isolated_process_group=True)

        self.assertGreaterEqual(calls, 1)
        self.assertIsNotNone(child.returncode)

    def test_terminate_child_reaps_a_running_process(self) -> None:
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        GRADLE_RUN.terminate_child(child)

        self.assertIsNotNone(child.poll())


class GradleRunProcessPresenceTest(unittest.TestCase):
    def test_posix_presence_checks_never_deliver_a_signal(self) -> None:
        for error, expected in (
            (None, "live"),
            (ProcessLookupError(errno.ESRCH, "missing"), "absent"),
            (PermissionError(errno.EPERM, "denied"), "unverifiable"),
            (OSError(errno.EIO, "unexpected"), "unverifiable"),
        ):
            with (
                self.subTest(expected=expected, error=error),
                mock.patch.object(os, "name", "posix"),
                mock.patch.object(os, "kill", side_effect=error) as kill,
            ):
                self.assertEqual(GRADLE_RUN.process_presence(1200), expected)
                kill.assert_called_once_with(1200, 0)

    def test_simulated_windows_presence_queries_and_closes_without_signalling(self) -> None:
        for handle, error, exit_code, expected in (
            (123, 0, 259, "live"),
            (None, 87, None, "absent"),
            (None, 5, None, "unverifiable"),
            (None, 1234, None, "unverifiable"),
            (123, 0, None, "unverifiable"),
            (123, 0, 0, "unverifiable"),
        ):
            kernel = mock.Mock()
            kernel.OpenProcess.return_value = handle

            def get_exit_code(_handle, output):
                if exit_code is None:
                    return False
                output._obj.value = exit_code
                return True

            kernel.GetExitCodeProcess.side_effect = get_exit_code
            with (
                self.subTest(handle=handle, error=error, exit_code=exit_code),
                mock.patch.object(sys, "platform", "win32"),
                mock.patch.object(os, "kill") as kill,
                mock.patch.object(GRADLE_RUN.ctypes, "WinDLL", create=True, return_value=kernel) as load,
                mock.patch.object(GRADLE_RUN.ctypes, "get_last_error", create=True, return_value=error),
            ):
                self.assertEqual(GRADLE_RUN.process_presence(1200), expected)
                load.assert_called_once_with("kernel32", use_last_error=True)
                kernel.OpenProcess.assert_called_once_with(0x1000, False, 1200)
                kill.assert_not_called()
                if handle is None:
                    kernel.GetExitCodeProcess.assert_not_called()
                    kernel.CloseHandle.assert_not_called()
                else:
                    kernel.GetExitCodeProcess.assert_called_once()
                    kernel.CloseHandle.assert_called_once_with(handle)


class GradleRunWindowsProcessTest(unittest.TestCase):
    def test_windows_readers_use_shared_nonblocking_locks_and_read_only_handles(self) -> None:
        path = mock.Mock()
        kernel = mock.Mock()
        for read_only, flags, mode in ((True, 1, "rb"), (False, 3, "a+b")):
            with (
                self.subTest(read_only=read_only),
                mock.patch.object(sys, "platform", "win32"),
                mock.patch.object(GRADLE_RUN.ctypes, "WinDLL", return_value=kernel, create=True),
                mock.patch.dict(sys.modules, {"msvcrt": mock.Mock(get_osfhandle=lambda fd: 42)}),
            ):
                with GRADLE_RUN.WorkflowLock(path, read_only=read_only):
                    path.open.assert_called_with(mode)
                self.assertEqual(kernel.LockFileEx.call_args.args[:5], (42, flags, 0, 1, 0))
                self.assertEqual(kernel.UnlockFileEx.call_args.args[:4], (42, 0, 1, 0))

    def test_windows_lock_contention_reports_busy_without_unlocking(self) -> None:
        path = mock.Mock()
        kernel = mock.Mock()
        kernel.LockFileEx.return_value = 0
        with (
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.object(GRADLE_RUN.ctypes, "WinDLL", return_value=kernel, create=True),
            mock.patch.object(GRADLE_RUN.ctypes, "get_last_error", return_value=33, create=True),
            mock.patch.dict(sys.modules, {"msvcrt": mock.Mock(get_osfhandle=lambda fd: 42)}),
        ):
            with self.assertRaises(GRADLE_RUN.WorkflowBusy):
                with GRADLE_RUN.WorkflowLock(path, read_only=True):
                    self.fail("contended lock was acquired")
        kernel.UnlockFileEx.assert_not_called()
        path.open.return_value.close.assert_called_once_with()

    def test_windows_launch_uses_a_new_process_group(self) -> None:
        with mock.patch.object(
            GRADLE_RUN.subprocess,
            "CREATE_NEW_PROCESS_GROUP",
            0x00000200,
            create=True,
        ):
            options = GRADLE_RUN.process_launch_options("nt")

        self.assertEqual(options, {"creationflags": 0x00000200})

    def test_windows_cleanup_escalates_to_the_process_tree(self) -> None:
        child = mock.Mock()
        child.pid = 4242
        child.poll.return_value = None
        child.wait.side_effect = [
            subprocess.TimeoutExpired("gradlew", 5),
            0,
        ]

        with (
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.object(
                GRADLE_RUN.signal,
                "CTRL_BREAK_EVENT",
                1,
                create=True,
            ),
            mock.patch.object(GRADLE_RUN.subprocess, "run") as taskkill,
        ):
            GRADLE_RUN.terminate_child(child, isolated_process_group=True)

        child.send_signal.assert_called_once_with(1)
        taskkill.assert_called_once_with(
            ["taskkill", "/PID", "4242", "/T", "/F"],
            check=False,
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            timeout=5,
        )
        child.wait.assert_has_calls([mock.call(timeout=5), mock.call()])

    def test_windows_cleanup_kills_tree_when_launcher_exits_after_ctrl_break(self) -> None:
        child = mock.Mock()
        child.pid = 4242
        child.poll.return_value = None
        child.wait.return_value = 0

        with (
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.object(
                GRADLE_RUN.signal,
                "CTRL_BREAK_EVENT",
                1,
                create=True,
            ),
            mock.patch.object(GRADLE_RUN.subprocess, "run") as taskkill,
        ):
            GRADLE_RUN.terminate_child(child, isolated_process_group=True)

        child.send_signal.assert_called_once_with(1)
        taskkill.assert_called_once_with(
            ["taskkill", "/PID", "4242", "/T", "/F"],
            check=False,
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            timeout=5,
        )


class GradleRunOneCallTest(GradleRunTestCase):
    def one_call(self, command: str, *options: str) -> subprocess.CompletedProcess[str]:
        return self.invoke(
            "run", *options, "--scope", "targeted", "--question", "Does it pass?",
            "--", str(self.gradle), "--", sys.executable, "-c", command,
        )

    def workflows(self) -> list[Path]:
        return [path for path in self.root.glob("*") if path.is_dir()] if self.root.exists() else []

    def test_passing_run_without_workflow_creates_and_finishes_one(self) -> None:
        result = self.one_call("print('ok')")

        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertTrue(summary["finished"])
        self.assertIn(f"gradle-run: workflow {summary['workflow']}", result.stderr)
        self.assertEqual(summary["exit_status"], 0)
        self.assertEqual(self.workflows(), [])
        finish = self.invoke("finish", "--workflow", summary["workflow"])
        self.assertEqual(finish.returncode, 0, finish.stderr)
        self.assertTrue(json.loads(finish.stdout)["already_finished"])

    def test_failing_run_keeps_its_workflow_for_the_next_run(self) -> None:
        failure = "print('e: unresolved reference widget'); raise SystemExit(1)"
        first = self.one_call(failure)

        self.assertEqual(first.returncode, 1)
        summary = json.loads(first.stdout)
        self.assertNotIn("finished", summary)
        workflow = summary["workflow"]
        self.assertEqual(self.workflows(), [self.root / workflow])
        second = self.one_call(failure, "--workflow", workflow)
        self.assertTrue(json.loads(second.stdout)["repeated_primary_failure"])
        self.assertNotIn("workflow", json.loads(second.stdout))
        self.assertEqual(self.invoke("finish", "--workflow", workflow).returncode, 0)

    def test_invalid_run_creates_no_workflow(self) -> None:
        result = self.invoke(
            "run", "--scope", "targeted", "--question", " ", "--", str(self.gradle),
        )

        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.workflows(), [])

    def test_env_file_reaches_gradle_and_its_values_are_masked(self) -> None:
        secret = "s3cr3t-value-from-env-file"
        env_file = self.root.parent / "secrets.env"
        env_file.write_text(
            "# comment\n"
            f"export PUBLISH_KEY='{secret}'\n"
            'export PLAIN="quoted-but-public-ish"\n'
            "SHORT=1\n"
        )
        command = (
            "import os; print('warning: key ' + os.environ['PUBLISH_KEY']); "
            "print('warning: plain ' + os.environ['PLAIN']); "
            "print('warning: short ' + os.environ['SHORT'])"
        )

        result = self.one_call(command, "--env-file", str(env_file))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(secret, result.stdout)
        self.assertNotIn("quoted-but-public-ish", result.stdout)
        self.assertIn("warning: short 1", result.stdout)
        self.assertIn("[REDACTED]", result.stdout)

    def test_env_file_passphrase_with_repeated_spaces_is_masked(self) -> None:
        env_file = self.root.parent / "secrets.env"
        env_file.write_text("export PASSPHRASE='violet  river\tlantern'\n")

        result = self.one_call(
            "import os; print('error: ' + os.environ['PASSPHRASE'])", "--env-file", str(env_file),
        )

        self.assertNotIn("river", result.stdout)
        self.assertIn("[REDACTED]", result.stdout)

    def test_env_file_errors_never_echo_values(self) -> None:
        env_file = self.root.parent / "secrets.env"
        for content, message in (
            ("export TOKEN=$(cat hidden-marker)\n", "TOKEN uses shell expansion"),
            ("not an assignment hidden-marker\n", "line 1 is not NAME=VALUE"),
            ('export TOKEN="hidden-marker\n', "TOKEN has an unterminated quoted value"),
            ("export TOKEN='hidden-marker\n", "TOKEN has an unterminated quoted value"),
            ('export TOKEN="hidden-marker" # prod token\n', "TOKEN has unexpected text after quoted value"),
            ('export TOKEN="hid"den-marker"\n', "TOKEN has unexpected text after quoted value"),
            ("export TOKEN=hidden-marker # prod token\n", "TOKEN has an inline comment"),
            ('export TOKEN=abc"hidden-marker"\n', "TOKEN has unexpected quotes in unquoted value"),
            ('export TOKEN= "hidden-marker"\n', "TOKEN has unexpected quotes in unquoted value"),
            ("export TOKEN=abc'hidden-marker'\n", "TOKEN has unexpected quotes in unquoted value"),
        ):
            with self.subTest(message=message):
                env_file.write_text(content)
                result = self.one_call("print('ok')", "--env-file", str(env_file))
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertNotIn("hidden-marker", result.stderr + result.stdout)
                self.assertEqual(self.workflows(), [])
        missing = self.one_call("print('ok')", "--env-file", str(self.root.parent / "missing.env"))
        self.assertEqual(missing.returncode, 2)
        self.assertIn("cannot read --env-file", missing.stderr)

    def test_env_file_accepts_tab_after_export_and_unquoted_spaces(self) -> None:
        env_file = self.root.parent / "secrets.env"
        env_file.write_text(
            "export\tTAB_KEY=tab-secret-value\n"
            "SPACED_KEY=alpha beta secret\n"
            "HASH_KEY=#hash-secret-value\n"
        )
        command = (
            "import os; print('warning: ' + os.environ['TAB_KEY'] + ' | ' "
            "+ os.environ['SPACED_KEY'] + ' | ' + os.environ['HASH_KEY'])"
        )
        result = self.one_call(command, "--env-file", str(env_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("tab-secret-value", result.stdout)
        self.assertNotIn("alpha beta secret", result.stdout)
        self.assertNotIn("#hash-secret-value", result.stdout)
        self.assertIn("[REDACTED]", result.stdout)

    def test_secret_named_process_variables_are_masked(self) -> None:
        secret = "process-env-secret-value"
        with mock.patch.dict(os.environ, {"MY_API_TOKEN": secret}):
            result = self.one_call("import os; print('error: ' + os.environ['MY_API_TOKEN'])")

        self.assertNotIn(secret, result.stdout)

    def test_known_token_shapes_and_private_keys_are_masked(self) -> None:
        tokens = [
            "ghp_" + "a" * 36,
            "github_pat_" + "B" * 30,
            "AKIA" + "C" * 16,
            "AIza" + "d" * 35,
            "xoxb-" + "1" * 12,
            "eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.abcdefghijk",
        ]
        lines = [f"error: leaked {token}" for token in tokens] + [
            "error: -----BEGIN RSA PRIVATE KEY-----",
            "MIIEowIBAAKCAQEAkeybodymarker",
            "-----END RSA PRIVATE KEY-----",
            "error: after the key",
        ]
        command = "; ".join(f"print({line!r})" for line in lines)

        result = self.one_call(command)

        for token in tokens:
            self.assertNotIn(token, result.stdout)
        self.assertNotIn("keybodymarker", result.stdout)
        self.assertIn("error: after the key", result.stdout)
        self.assertEqual(GRADLE_RUN.redact("x " + tokens[0] + " y"), "x [REDACTED] y")

    def test_heartbeat_names_the_workflow(self) -> None:
        child = mock.Mock()
        child.poll.return_value = None

        with mock.patch.object(GRADLE_RUN.os, "write") as write:
            GRADLE_RUN.emit_heartbeat(child, sequence=1, delay=30.0, workflow="a" * 32)

        write.assert_called_once()
        fd, payload = write.call_args.args
        self.assertEqual(fd, 2)
        self.assertIn("in workflow " + "a" * 32, payload.decode("utf-8"))


class GradleRunWorkflowTest(GradleRunTestCase):
    def test_create_writes_initial_ledger_under_the_workflow_lock(self) -> None:
        write_ledger = GRADLE_RUN.write_ledger

        def verify_lock(directory, ledger):
            with self.assertRaises(GRADLE_RUN.WorkflowBusy):
                with GRADLE_RUN.WorkflowLock(GRADLE_RUN.lock_path(self.root, directory.name)):
                    self.fail("workflow writer lock was released before writing")
            write_ledger(directory, ledger)

        with mock.patch.object(GRADLE_RUN, "write_ledger", side_effect=verify_lock), mock.patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(GRADLE_RUN.create_workflow(self.root), 0)

    def test_ledger_and_tombstone_sync_unique_temps_before_replacing(self) -> None:
        workflow = self.create_workflow()
        directory = self.root / workflow
        ledger = GRADLE_RUN.require_settled_ledger(directory)
        tombstone = GRADLE_RUN.finished_path(self.root, workflow)
        for destination, write in (
            (directory / "ledger.json", lambda: GRADLE_RUN.write_ledger(directory, ledger)),
            (tombstone, lambda: GRADLE_RUN.write_finished(tombstone, workflow)),
        ):
            with self.subTest(destination=destination):
                sentinel = destination.with_name(destination.name + ".tmp")
                sentinel.write_bytes(b"untouched")
                before = set(destination.parent.iterdir())
                with mock.patch.object(GRADLE_RUN.os, "fsync", side_effect=OSError("sync failed")):
                    with self.assertRaises(OSError):
                        write()
                self.assertEqual(set(destination.parent.iterdir()), before)
                with mock.patch.object(GRADLE_RUN.os, "fsync", wraps=os.fsync) as sync:
                    write()
                sync.assert_called_once()
                self.assertEqual(sentinel.read_bytes(), b"untouched")

    def test_different_junit_failures_do_not_repeat_a_generic_gradle_block(self) -> None:
        workflow = self.create_workflow()
        for failure, repeated in (("MyTest > foo() FAILED", False), ("MyTest > bar() FAILED", False),
                                  ("e: unresolved reference widget", False), ("e: unresolved reference widget", True)):
            command = (
                f"print({failure!r}); print('* What went wrong:'); "
                "print('Execution failed for task :check'); raise SystemExit(1)"
            )
            run = self.run_gradle(workflow, "targeted", "What failed?", command)
            self.assertEqual(run.returncode, 1)
            summary = json.loads(run.stdout)
            self.assertEqual(summary["repeated_primary_failure"], repeated)
            self.assertEqual(summary["failure_fingerprints"][0]["excerpt"], failure)

    def test_warning_excerpt_does_not_crowd_out_permission_failure(self) -> None:
        log = self.root.parent / "output.log"
        for failure in (
            "mkdir: Operation not permitted",
            "java.nio.file.AccessDeniedException: cache",
            "/home/u/.gradle/caches/8.5/fileHashes/fileHashes.lock (Permission denied)",
        ):
            with self.subTest(failure=failure):
                log.write_text("\n".join([f"warning {i}" for i in range(12)] + [failure]))
                diagnostics = GRADLE_RUN.extract_diagnostics(log)
                self.assertIn(failure, diagnostics.excerpt)
                self.assertIn("warning 0", diagnostics.excerpt)
                self.assertEqual(next(iter(diagnostics.failure_fingerprints.values()))["excerpt"], failure)

    def test_source_failure_ignores_permission_denied_near_misses(self) -> None:
        for line in (
            "PermissionDeniedHandlerTest > grantsAccess PASSED",
            "checkPermission granted",
            "NoPermission denied",
            "Permission deniedness",
        ):
            with self.subTest(line=line):
                self.assertFalse(GRADLE_RUN.SOURCE_FAILURE.search(line))

    def test_redaction_and_shortening_handle_standalone_credentials_and_surrogates(self) -> None:
        for line in ("url https://:canary@host", "header Bearer canary"):
            self.assertNotIn("canary", GRADLE_RUN.redact(line))
        shortened = GRADLE_RUN.shortened("bad\udcfffile", 64)
        self.assertIn("file", shortened)
        shortened.encode("utf-8")

    def test_redaction_masks_authorization_key_and_separator_forms(self) -> None:
        cases = {
            "Authorization: Bearer canary": "Authorization: [REDACTED]",
            "AUTHORIZATION:\tBasic canary": "AUTHORIZATION:\t[REDACTED]",
            '{"authorization": "Basic dXNlcjpwYXNz"}': '{"authorization": [REDACTED]',
            "{'authorization': 'Bearer canary'}": "{'authorization': [REDACTED]",
            r'{\"Authorization\": \"Basic canary\"}': r'{\"Authorization\": [REDACTED]',
            "authorization = Basic dXNlcjpwYXNz": "authorization = [REDACTED]",
            "authorization=Bearer canary": "authorization=[REDACTED]",
            '"authorization"=Basic canary': '"authorization"=[REDACTED]',
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertEqual(GRADLE_RUN.redact(line), expected)

    def test_redaction_masks_secret_after_bearer_word_before_assignment(self) -> None:
        for line in (
            "Using Bearer token: ghp_abc123",
            "bearer token=ghp_abc123",
            '"Authorization"=ghp_abc123',
            "'AUTHORIZATION':\tghp_abc123",
        ):
            with self.subTest(line=line):
                self.assertNotIn("ghp_abc123", GRADLE_RUN.redact(line))

    def test_redaction_masks_next_line_secret_after_authorization(self) -> None:
        cases = {
            '{"authorization": "Basic x", "password":\n"hunter2"}': '{"authorization": [REDACTED]\n[REDACTED]',
            "authorization=x password\n=LEAK": "authorization=[REDACTED]\n=[REDACTED]",
            '"authorization": "x", authorization\n:\nSECRETX': '"authorization": [REDACTED]\n:\n[REDACTED]',
            "authorization=x api key\r\n=\r\nLEAK": "authorization=[REDACTED]\r\n=\r\n[REDACTED]",
            "Bearer authorization: abc123": "Bearer [REDACTED]: [REDACTED]",
            "https://u:Q0Zhttps://u:x'authorization':@h": "https://u:[REDACTED]@h",
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertEqual(GRADLE_RUN.redact(line), expected)

    def test_redaction_masks_quoted_spaced_key(self) -> None:
        self.assertEqual(GRADLE_RUN.redact('"api key": "hunter2secret"'), '"api key": [REDACTED]')

    def test_redaction_masks_unquoted_spaced_key(self) -> None:
        self.assertEqual(GRADLE_RUN.redact("api key: hunter2secret"), "api key: [REDACTED]")

    def test_redaction_masks_unquoted_spaced_key_with_dotted_suffix(self) -> None:
        self.assertEqual(GRADLE_RUN.redact("api key.foo: x"), "api key.foo: [REDACTED]")
        self.assertEqual(GRADLE_RUN.redact("api key-foo=x"), "api key-foo=[REDACTED]")

    def test_redaction_leaves_spaced_key_prose_without_separator(self) -> None:
        for line in ("the api key.foo is here", "api key.foo", "api key-foo"):
            self.assertEqual(GRADLE_RUN.redact(line), line)

    def test_redaction_masks_escaped_key_quotes(self) -> None:
        self.assertEqual(GRADLE_RUN.redact(r'{\"token\": \"hunter2secret\"}'), r'{\"token\": [REDACTED]')

    def test_redaction_preserves_cross_line_masks_after_unquoted_spaced_key(self) -> None:
        self.assertEqual(GRADLE_RUN.redact("api key:secret\r=CANARY"), "api key:[REDACTED]\r=[REDACTED]")

    def test_redaction_preserves_cross_line_masks_after_escaped_key(self) -> None:
        self.assertEqual(
            GRADLE_RUN.redact(r'\"token\": x secret' + "\n=CANARY"),
            r'\"token\": [REDACTED]' + "\n=[REDACTED]",
        )

    def test_redaction_preserves_cross_line_masks_after_quoted_spaced_key(self) -> None:
        self.assertNotIn("CANARY", GRADLE_RUN.redact('pw "api key": x secret\n=CANARY'))

    def test_redaction_preserves_legacy_url_password_mask_with_escaped_key(self) -> None:
        self.assertEqual(
            GRADLE_RUN.redact(r'https://u:CANARY?\"token\":x@host'),
            'https://u:[REDACTED]@host',
        )

    def test_redaction_preserves_non_assignments(self) -> None:
        for line in (
            "https://host.example.com:8443/path?x=1#frag",
            "Task ':app:generateTokenSecret': up-to-date",
            "token value: x",
            '" token": x',
        ):
            with self.subTest(line=line):
                self.assertEqual(GRADLE_RUN.redact(line), line)

    def test_redaction_scans_long_dotted_keys_quickly(self) -> None:
        line = "a.token" * 400
        started = time.perf_counter()
        redacted = GRADLE_RUN.redact(line)
        elapsed = time.perf_counter() - started
        self.assertEqual(redacted, line)
        self.assertLess(elapsed, 0.5)

    def test_bounded_workflow_summaries_retain_their_schema(self) -> None:
        for state in ("running", "abandoned"):
            with self.subTest(state=state):
                summary = {"workflow": "a" * 32, "state": state, "result_sequence": 1,
                           "result": {"outcome": "unknown"}, "reason": "x" * 20_000}
                if state == "running":
                    summary["run"] = {"sequence": 2, "wrapper_pid": 3}
                bounded = GRADLE_RUN.bounded_summary(summary)
                for key in ("workflow", "state", "result", "result_sequence"):
                    self.assertEqual(bounded[key], summary[key])
                self.assertEqual(bounded.get("run"), summary.get("run"))
                self.assertLess(len(json.dumps(bounded)), GRADLE_RUN.MAX_SUMMARY_BYTES)

    def test_concurrent_run_fails_before_launching(self) -> None:
        workflow = self.create_workflow()
        ready = self.root.parent / "active-run.ready"
        unexpected = self.root.parent / "unexpected-run"
        active = subprocess.Popen(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Does the active task finish?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                f"from pathlib import Path; import time; Path({str(ready)!r}).touch(); time.sleep(60)",
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 5
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(ready.exists(), "active run did not start")

            result = self.run_gradle(
                workflow,
                "targeted",
                "Can another task use this workflow?",
                f"from pathlib import Path; Path({str(unexpected)!r}).touch()",
            )
        finally:
            if active.poll() is None:
                active.send_signal(signal.SIGTERM)
            active.communicate(timeout=10)

        self.assertEqual(result.returncode, 2)
        self.assertIn("workflow is busy", result.stderr)
        self.assertFalse(unexpected.exists())

    def test_finish_fails_while_a_run_is_active(self) -> None:
        workflow = self.create_workflow()
        ready = self.root.parent / "finish-active.ready"
        active = subprocess.Popen(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(self.root),
                "run",
                "--workflow",
                workflow,
                "--scope",
                "targeted",
                "--question",
                "Does the active task finish before cleanup?",
                "--",
                str(self.gradle),
                "--",
                sys.executable,
                "-c",
                f"from pathlib import Path; import time; Path({str(ready)!r}).touch(); time.sleep(60)",
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 5
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(ready.exists(), "active run did not start")

            result = self.invoke("finish", "--workflow", workflow)
        finally:
            if active.poll() is None:
                active.send_signal(signal.SIGTERM)
            active.communicate(timeout=10)

        self.assertEqual(result.returncode, 2)
        self.assertIn("workflow is busy", result.stderr)
        self.assertTrue((self.root / workflow).is_dir())

    def test_workflow_ledger_records_scope_question_and_command(self) -> None:
        workflow = self.create_workflow()
        result = self.run_gradle(
            workflow, "broad", "What does the aggregate check reveal?", "print('ok')"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        entry = ledger["runs"][0]
        self.assertEqual(entry["scope"], "broad")
        self.assertEqual(entry["question"], "What does the aggregate check reveal?")
        self.assertIn(sys.executable, entry["command"])

    def test_repeated_failure_fingerprint_is_flagged(self) -> None:
        workflow = self.create_workflow()
        command = "print('FAILURE: same diagnostic'); raise SystemExit(1)"
        self.assertEqual(
            self.run_gradle(workflow, "targeted", "First diagnosis?", command).returncode, 1
        )

        result = self.run_gradle(workflow, "targeted", "Did the fix change it?", command)

        self.assertEqual(result.returncode, 1)
        self.assertTrue(json.loads(result.stdout)["repeated_primary_failure"])

    def test_changed_source_failure_is_not_masked_by_the_gradle_block(self) -> None:
        workflow = self.create_workflow()
        generic_block = (
            "print('FAILURE: Build failed'); "
            "print('e: Unresolved reference: {source}'); "
            "print('* What went wrong:'); "
            "print('Execution failed for task compileKotlin'); "
            "raise SystemExit(1)"
        )
        first = self.run_gradle(
            workflow,
            "targeted",
            "What is the first source failure?",
            generic_block.format(source="firstSymbol"),
        )
        self.assertEqual(first.returncode, 1)

        second = self.run_gradle(
            workflow,
            "targeted",
            "Did the source failure change?",
            generic_block.format(source="secondSymbol"),
        )

        self.assertEqual(second.returncode, 1)
        summary = json.loads(second.stdout)
        self.assertFalse(summary["repeated_primary_failure"])
        self.assertIn("secondSymbol", summary["failure_fingerprints"][0]["excerpt"])

    def test_warning_fingerprints_are_deduplicated_across_runs(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(
            self.run_gradle(
                workflow, "targeted", "First warning?", "print('warning: same warning')"
            ).returncode,
            0,
        )

        result = self.run_gradle(
            workflow, "targeted", "Did the warning remain?", "print('warning: same warning')"
        )

        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        fingerprints = ledger["warning_fingerprints"]
        self.assertEqual(len(fingerprints), 1)
        self.assertEqual(next(iter(fingerprints.values()))["occurrences"], 2)
        self.assertEqual(len(json.loads(result.stdout)["warning_fingerprints"]), 1)

    def test_many_unique_diagnostics_keep_the_ledger_bounded(self) -> None:
        workflow = self.create_workflow()

        result = self.run_gradle(
            workflow,
            "broad",
            "Which warnings are unique?",
            "[print(f'warning: unique {index}') for index in range(1000)]",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual(
            len(ledger["warning_fingerprints"]), GRADLE_RUN.MAX_STORED_FINGERPRINTS
        )
        self.assertEqual(ledger["warning_fingerprints_truncated_occurrences"], 744)
        self.assertEqual(
            json.loads(result.stdout)["warning_fingerprints_truncated"], 744
        )

    def test_logs_are_pruned_with_evicted_ledger_runs(self) -> None:
        workflow = self.create_workflow()
        collision = self.root / workflow / "0000.log"
        collision.mkdir()

        with mock.patch.object(GRADLE_RUN, "MAX_LEDGER_RUNS", 2):
            for index in range(3):
                arguments = GRADLE_RUN.parser().parse_args(
                    [
                        "--root",
                        str(self.root),
                        "run",
                        "--workflow",
                        workflow,
                        "--scope",
                        "targeted",
                        "--question",
                        f"Does retained run {index + 1} pass?",
                        "--",
                        str(self.gradle),
                        "--",
                        sys.executable,
                        "-c",
                        "print('ok')",
                    ]
                )
                with mock.patch("sys.stdout", new=io.StringIO()):
                    self.assertEqual(GRADLE_RUN.run_command(self.root, arguments), 0)

        logs = sorted(path.name for path in (self.root / workflow).glob("*.log") if path.is_file())
        self.assertEqual(logs, ["0002.log", "0003.log"])
        self.assertTrue(collision.is_dir())
        locks = sorted(path.name for path in (self.root / workflow).glob("*.run.lock"))
        self.assertEqual(locks, ["0002.run.lock", "0003.run.lock"])
        ledger = json.loads((self.root / workflow / "ledger.json").read_text())
        self.assertEqual([run["sequence"] for run in ledger["runs"]], [2, 3])

    def test_finish_deletes_only_the_managed_workflow_directory(self) -> None:
        first = self.create_workflow()
        second = self.create_workflow()

        result = self.invoke("finish", "--workflow", first)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / first).exists())
        self.assertTrue((self.root / second).is_dir())

    def test_finish_is_idempotent(self) -> None:
        workflow = self.create_workflow()
        self.assertEqual(self.invoke("finish", "--workflow", workflow).returncode, 0)

        result = self.invoke("finish", "--workflow", workflow)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["already_finished"])

    def test_finish_rejects_an_unknown_valid_workflow_identifier(self) -> None:
        self.root.mkdir(parents=True)

        result = self.invoke("finish", "--workflow", "0" * 32)

        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown workflow identifier", result.stderr)

    def test_invalid_workflow_identifier_fails_closed(self) -> None:
        self.root.mkdir(parents=True)
        sibling = self.root.parent / "sibling"
        sibling.mkdir()

        result = self.invoke("finish", "--workflow", "../sibling")

        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(sibling.is_dir())
        self.assertIn("invalid workflow", result.stderr.lower())

    def test_cleanup_rejects_a_workflow_symlink(self) -> None:
        workflow = self.create_workflow()
        directory = self.root / workflow
        outside = self.root.parent / "outside"
        outside.mkdir()
        shutil.rmtree(directory)
        directory.symlink_to(outside, target_is_directory=True)

        result = self.invoke("finish", "--workflow", workflow)

        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(outside.is_dir())


if __name__ == "__main__":
    unittest.main()
