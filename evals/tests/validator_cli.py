import io
import json
import subprocess
import sys
from contextlib import chdir, redirect_stderr, redirect_stdout
from unittest.mock import patch

from evals.harness.grade import (
    ValidatorResult,
    _run_validator,
    _validator_argv,
)
from evals.harness.shell import is_gradle_executable
from evals.validators import compose_case, pr_review_decisions, text_case


VALIDATOR_MAINS = {
    compose_case.__file__: compose_case.main,
    pr_review_decisions.__file__: pr_review_decisions.main,
    text_case.__file__: text_case.main,
}


def uses_gradle(case):
    return any(is_gradle_executable(validator.argv[0]) for validator in case.validators)


def call_validator_main(main, argv, *, cwd, stdin=""):
    """Run a trusted fixture validator's CLI body without starting Python again."""
    stdout, stderr = io.StringIO(), io.StringIO()
    with chdir(cwd), redirect_stdout(stdout), redirect_stderr(stderr):
        with patch.object(sys, "stdin", io.StringIO(stdin)), patch.object(sys, "path", sys.path.copy()):
            code = main(argv)
    return subprocess.CompletedProcess(argv, code, stdout.getvalue(), stderr.getvalue())


def run_fixture_validator(case, validator, result):
    argv = _validator_argv(case, validator)
    main = VALIDATOR_MAINS.get(argv[1]) if len(argv) > 1 else None
    if main is None:
        return _run_validator(case, validator, result)
    cli = call_validator_main(main, argv[1:], cwd=result.workspace, stdin=json.dumps(result.final_output))
    return ValidatorResult(argv, cli.returncode, cli.stdout, cli.stderr, timed_out=False)
