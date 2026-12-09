from evals.harness.grade import ValidatorResult
from evals.harness.shell import is_gradle_executable


def assert_gradle_fixture_outcome(
    case_id: str,
    validators: tuple[ValidatorResult, ...],
    *,
    task: str,
    failed_test: str | None = None,
    allow_no_source: bool = True,
) -> None:
    gradle = tuple(result for result in validators if is_gradle_executable(result.argv[0]))
    assert gradle, f"{case_id}: no Gradle validator result"
    task_line = f"> Task :{task}"
    successful_task_lines = {
        task_line,
        f"{task_line} UP-TO-DATE",
        f"{task_line} FROM-CACHE",
    }
    if allow_no_source:
        successful_task_lines.add(f"{task_line} NO-SOURCE")
    for result in gradle:
        lines = {line.strip() for line in result.stdout.splitlines()}
        if failed_test is None:
            expected = f"successful Gradle task :{task}"
            matches = result.returncode == 0 and not successful_task_lines.isdisjoint(lines)
        else:
            expected = f"Gradle task :{task} failing at {failed_test}"
            failure_lines = {f"{task_line} FAILED", f"{failed_test} FAILED"}
            matches = result.returncode != 0 and failure_lines <= lines
        if not result.timed_out and matches:
            continue

        status = "timed out" if result.timed_out else f"exited {result.returncode}"
        raise AssertionError(
            f"{case_id}: {' '.join(result.argv)} {status}. Expected {expected}.\n"
            f"Gradle stderr (first 1500 characters):\n{result.stderr[:1500]}\n"
            f"Gradle stdout (last 1000 characters):\n{result.stdout[-1000:]}"
        )
