import io
import json
import os
import signal
import subprocess
from contextlib import redirect_stderr, redirect_stdout
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
from hypothesis import event
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule

from evals.tests._fixtures import GRADLE_RUN


CACHED_PARSER = cache(GRADLE_RUN.parser)


class LostResult(Exception):
    """The fake build ran, but its wrapper failed before committing the result."""


class GradleWorkflowMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.temp = TemporaryDirectory()
        root = Path(self.temp.name)
        self.root = root / "workflows"
        self.gradle = root / "gradlew"
        self.gradle.write_text("#!/bin/sh\nread -r gate\nprintf 'fake build\\n'\nexit 7\n", encoding="utf-8")
        self.gradle.chmod(0o700)
        code, output, error = self.cli("create")
        assert code == 0, error
        self.workflow = output["workflow"]
        self.directory = Path(output["directory"])
        self.expected_state = "idle"
        self.history = []

    def teardown(self):
        self.temp.cleanup()

    @property
    def next_sequence(self):
        return len(self.history) + 1

    def cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(GRADLE_RUN, "parser", CACHED_PARSER),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = GRADLE_RUN.main(["--root", str(self.root), *args])
        return code, json.loads(stdout.getvalue() or "{}"), stderr.getvalue()

    def status(self):
        code, output, error = self.cli("status", "--workflow", self.workflow)
        assert code == 0, error
        return output

    def run_build(self):
        return self.cli(
            "run", "--workflow", self.workflow, "--scope", "targeted",
            "--question", "Did the fake build run?", "--", str(self.gradle), "--no-scan",
        )

    def recover(self, sequence):
        return self.cli(
            "recover", "--workflow", self.workflow, "--sequence", str(sequence),
            "--reason", "Checked the wrapper and its children", "--no-live-descendants",
        )

    def finish(self):
        return self.cli("finish", "--workflow", self.workflow)

    def assert_only_one_owner(self, child):
        run_lock = self.directory / f"{self.next_sequence:04d}.run.lock"
        for path in (GRADLE_RUN.lock_path(self.root, self.workflow), run_lock):
            with pytest.raises(GRADLE_RUN.WorkflowBusy), GRADLE_RUN.WorkflowLock(path):
                pytest.fail(f"acquired a second owner for {path.name}")
        snapshot = self.status()
        assert snapshot["state"] == "running"
        assert snapshot["owner_lock_held"] is True
        assert snapshot["run"]["wrapper_pid"] == os.getpid()
        assert snapshot["run"]["child_pid"] == child.pid
        if self.history:
            assert snapshot["result_sequence"] == len(self.history)
            assert snapshot["result"] == self.history[-1][1]
        for code, _, error in (self.run_build(), self.finish(), self.recover(self.next_sequence)):
            assert (code, error.strip()) == (2, "workflow is busy")

    def exercise_run(self, outcome):
        event(f"build outcome: {outcome!r}")
        is_signal = isinstance(outcome, signal.Signals)
        launch = subprocess.Popen
        child = None

        def launch_with_gate(*args, **kwargs):
            nonlocal child
            assert child is None, "a contender launched a second build"
            child = launch(*args, **kwargs, stdin=subprocess.PIPE)
            return child

        def wait(process: subprocess.Popen, _sequence: int, _workflow: str = ""):
            # This hook runs after the real wrapper commits ownership and installs its handlers.
            self.assert_only_one_owner(process)
            if is_signal:
                signal.raise_signal(outcome)
                pytest.fail("the wrapper ignored an interrupt while owning a run")
            assert process.stdin is not None
            process.stdin.close()
            status = process.wait(timeout=5)
            if outcome == "lost":
                raise LostResult
            return status

        def reap_fake_wrapper(process: subprocess.Popen, *, isolated_process_group: bool):
            # The fake wrapper uses shell builtins only, so its PID is the entire build.
            assert isolated_process_group and process is child
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)

        def missing_handler(signum, _frame):
            pytest.fail(f"the wrapper did not install its handler for signal {signum}")

        with (
            patch.object(GRADLE_RUN.subprocess, "Popen", launch_with_gate),
            patch.object(GRADLE_RUN, "wait_for_child", wait),
            patch.object(GRADLE_RUN, "terminate_child", reap_fake_wrapper),
        ):
            previous_handler = None
            if is_signal:
                previous_handler = signal.signal(outcome, missing_handler)
            try:
                if outcome == "lost":
                    with pytest.raises(LostResult):
                        self.run_build()
                    self.expected_state = "uncertain"
                    return
                code, result, error = self.run_build()
                assert child is not None and child.poll() is not None
            finally:
                if is_signal:
                    signal.signal(outcome, previous_handler)
                if child is not None:
                    assert child.stdin is not None
                    child.stdin.close()
                    child.wait(timeout=5)

        if is_signal:
            assert code == 128 + outcome, error
            assert result["interrupted_signal"] == outcome
            self.expected_state = "interrupted"
        else:
            assert code == 7, error
            self.expected_state = "completed"
        assert result["exit_status"] == code
        self.history.append((self.expected_state, result))

    @precondition(lambda self: self.expected_state not in ("uncertain", "finished"))
    @rule(outcome=st.sampled_from(("completed", signal.SIGINT, signal.SIGTERM)))
    def run(self, outcome):
        self.exercise_run(outcome)
        if isinstance(outcome, signal.Signals):
            other_signal = signal.SIGTERM if outcome == signal.SIGINT else signal.SIGINT
            self.exercise_run(other_signal)

    @precondition(lambda self: self.expected_state not in ("uncertain", "finished"))
    @rule(completed_first=st.booleans())
    def lose_result(self, completed_first):
        if completed_first:
            self.exercise_run("completed")
        self.exercise_run("lost")
        self.refuse_operations_with_unverified_ownership()

    @precondition(lambda self: self.expected_state == "uncertain")
    @rule()
    def refuse_operations_with_unverified_ownership(self):
        event("retried run and finish with unverified ownership")
        ledger = self.directory / "ledger.json"
        before = ledger.read_bytes()
        assert self.run_build()[0] == 2
        assert ledger.read_bytes() == before
        assert self.finish()[0] == 2
        assert ledger.read_bytes() == before

    @precondition(lambda self: self.expected_state == "uncertain")
    @rule()
    def recover_lost_result(self):
        for presence in ("live", "unverifiable", "absent"):
            self.recover_with_presence(presence)

    def recover_with_presence(self, presence):
        event(f"recovery owner probe: {presence}")
        if presence == "absent" and any(state == "completed" for state, _ in self.history):
            event("recovered with an earlier completed result")
        # The signal/lock paths are real. Inject PID probe outcomes after the simulated crash.
        with patch.object(GRADLE_RUN, "process_presence", return_value=presence):
            code, output, error = self.recover(self.next_sequence)
        if presence == "absent":
            assert code == 0, error
            assert output["state"] == "abandoned"
            assert output["result"] == {"outcome": "unknown"}
            self.history.append(("abandoned", output["result"]))
            self.expected_state = "abandoned"
        else:
            assert code == 2
            assert f"is {presence}" in error

    @precondition(lambda self: self.expected_state not in ("uncertain", "finished"))
    @rule()
    def finish_workflow(self):
        code, output, error = self.finish()
        assert code == 0, error
        assert output["finished"] == self.workflow
        self.expected_state = "finished"

    @precondition(lambda self: self.expected_state != "uncertain" or bool(self.history))
    @rule()
    def retry_recovery_for_a_settled_sequence(self):
        assert self.recover(max(1, len(self.history)))[0] == 2

    @precondition(lambda self: self.expected_state == "finished")
    @rule()
    def retry_finished_workflow(self):
        event("retried a finished workflow")
        assert self.run_build()[0] == 2
        assert self.recover(max(1, len(self.history)))[0] == 2
        code, output, error = self.finish()
        assert code == 0, error
        assert output["already_finished"] is True

    @invariant()
    def status_and_saved_results_match_the_model(self):
        snapshot = self.status()
        assert snapshot["state"] == self.expected_state
        if self.expected_state == "finished":
            assert not self.directory.exists()
            assert snapshot["result"] is None
            return

        ledger = json.loads((self.directory / "ledger.json").read_text(encoding="utf-8"))
        assert [(entry["state"], entry["result"]) for entry in ledger["runs"]] == self.history
        if self.history:
            assert snapshot["result_sequence"] == len(self.history)
            assert snapshot["result"] == self.history[-1][1]
        else:
            assert snapshot["result"] is None

        if self.expected_state == "uncertain":
            assert snapshot["owner_lock_held"] is False
            sequence = snapshot["run"]["sequence"]
            assert sequence == self.next_sequence
            # An unlocked owner file cannot establish ownership, even with a live PID.
            with GRADLE_RUN.WorkflowLock(self.directory / f"{sequence:04d}.run.lock"):
                pass
        else:
            assert "active_run" not in ledger


TestGradleWorkflow = pytest.mark.skipif(
    os.name != "posix", reason="requires a POSIX fake wrapper and process signals",
)(GradleWorkflowMachine.TestCase)


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX process signals")
@patch(f"{__name__}.event")
def test_interrupted_result_survives_workflow_recovery(_event):
    machine = GradleWorkflowMachine()
    try:
        machine.exercise_run(signal.SIGINT)
        machine.status_and_saved_results_match_the_model()
        machine.lose_result(completed_first=False)
        machine.status_and_saved_results_match_the_model()
        machine.recover_lost_result()
        machine.status_and_saved_results_match_the_model()
        machine.finish_workflow()
        machine.status_and_saved_results_match_the_model()
    finally:
        machine.teardown()
