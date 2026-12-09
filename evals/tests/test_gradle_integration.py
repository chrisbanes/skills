import shlex
from types import SimpleNamespace

import pytest

from evals.harness import grade
from evals.harness.cases import load_case
from evals.harness.shell import is_gradle_executable
from evals.tests import test_compose_matrix, test_kotlin_gradle_matrix


COMPOSE = "compose-state-deferred-reads-direct"
KOTLIN = "kotlin-api-ownership-direct"
DETACHED = "kotlin-detached-thread-ownership-direct"


@pytest.mark.parametrize(
    ("case_id", "stdout", "stderr", "exit_code", "expected_error"),
    [
        pytest.param(
            COMPOSE, "", "java.io.FileNotFoundException: gradle.zip.lck (Operation not permitted)",
            1, "Operation not permitted", id="unwritable-cache",
        ),
        pytest.param(
            KOTLIN, "", "ERROR: JAVA_HOME is not set and no 'java' command could be found",
            1, "no 'java' command could be found", id="missing-java",
        ),
        pytest.param(
            DETACHED, "", "java.net.UnknownHostException: services.gradle.org",
            1, "java.net.UnknownHostException", id="unavailable-distribution",
        ),
        pytest.param(
            DETACHED, "> Task :test FAILED\nSubjectTest > anotherTest() FAILED", "",
            1, "anotherTest() FAILED", id="unexpected-test-failure",
        ),
        pytest.param(COMPOSE, "> Task :compileKotlin", "", 0, None, id="compose-compiles"),
        pytest.param(
            COMPOSE, "> Task :compileKotlin NO-SOURCE", "", 0,
            "Expected successful Gradle task :compileKotlin", id="compose-must-compile-sources",
        ),
        pytest.param(KOTLIN, "> Task :test NO-SOURCE", "", 0, None, id="kotlin-no-test-sources"),
        pytest.param(
            DETACHED, "> Task :test FAILED\nSubjectTest > evictionCompletesOnSuppliedDispatcher() FAILED", "",
            1, None, id="expected-test-failure",
        ),
    ],
)
def test_gradle_matrix_with_fake_wrapper(monkeypatch, case_id, stdout, stderr, exit_code, expected_error):
    if case_id == COMPOSE:
        matrix = test_compose_matrix
        run_integration_test = matrix.ComposeMatrixTest().test_direct_gradle_cases_start_red
    else:
        matrix = test_kotlin_gradle_matrix
        run_integration_test = matrix.KotlinGradleMatrixTest().test_edit_and_command_gradle_cases_start_red

    root = matrix.REPO_ROOT
    case = load_case(root / "evals" / "cases" / case_id / "case.json", root)
    launcher = next(v.argv[0] for v in case.validators if is_gradle_executable(v.argv[0]))
    def install_fake_wrapper(workspace):
        wrapper = workspace / "gradlew"
        wrapper.write_text(
            f"#!/bin/sh\nprintf '%s\\n' {shlex.quote(stdout)}\n"
            f"printf '%s\\n' {shlex.quote(stderr)} >&2\nexit {exit_code}\n",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)

    monkeypatch.setattr(matrix, "repository_corpus", lambda: SimpleNamespace(cases=[case]))
    if launcher == "./gradlew-real":
        stage_fixture = grade.stage_fixture

        def stage_for_evaluator(case, repo_root, destination, *, for_subject):
            assert not for_subject
            stage_fixture(case, repo_root, destination, for_subject=for_subject)
            install_fake_wrapper(destination)

        monkeypatch.setattr(grade, "stage_fixture", stage_for_evaluator)
    else:
        stage_workspace = matrix.stage_workspace

        def stage_for_subject(case, repo_root, destination):
            workspace = stage_workspace(case, repo_root, destination)
            install_fake_wrapper(workspace)
            return workspace

        monkeypatch.setattr(matrix, "stage_workspace", stage_for_subject)
    if expected_error is None:
        run_integration_test()
    else:
        with pytest.raises(AssertionError) as error:
            run_integration_test()
        assert case_id in str(error.value)
        assert expected_error in str(error.value)
