import os
import shutil
import subprocess
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from evals.harness.shell import (
    _definite_segments,
    _segment_invocations,
    command_invocations,
    shell_parts,
)


COMMANDS = ("trace_left", "trace_right")
SHIM = """#!/bin/sh
record=${0##*/}
for arg do
    record="$record\t$arg"
done
printf '%s\\n' "$record" >> "$TRACE_LOG"
"""

FORMS = {
    "sequence": "{left}; {right}",
    "and": "{left} && {right}",
    "or": "{left} || {right}",
    "pipe": "{left} | {right}",
    "subshell": "( {left}; {right} )",
    "substitution": '{left} "$( {right} )"',
}
WORD = st.text("abc012_-", min_size=1, max_size=5)
# Arguments expand to strings without tabs or newlines, which delimit trace records.
# Nested double quotes inside quoted substitutions are outside this tokenizer's scope.
SUBSTITUTION_WORD = st.one_of(
    WORD,
    WORD.map(lambda word: f"'{word} ; | & ( )'"),
    WORD.map(lambda word: f"{word}\\ space"),
    st.just("''"),
)
ARGUMENT = st.one_of(
    SUBSTITUTION_WORD,
    WORD.map(lambda word: f'"{word} && ||"'),
    st.just("'$(trace_right hidden)'"),
    st.just("line\\\ncontinuation"),
)


@pytest.fixture(scope="module")
def trace_directory(tmp_path_factory):
    root = tmp_path_factory.mktemp("shell-trace")
    for name in COMMANDS:
        shim = root / name
        shim.write_text(SHIM, encoding="utf-8")
        shim.chmod(0o700)
    return root


@pytest.mark.parametrize("shell_name", ("sh", "zsh"))
@settings(max_examples=6)  # Explicit examples cover all forms; generated examples vary the arguments.
@given(
    form=st.sampled_from(tuple(FORMS)),
    left_args=st.lists(ARGUMENT, max_size=3),
    right_args=st.lists(SUBSTITUTION_WORD, max_size=3),
)
@example(form="sequence", left_args=["'a ; b'", r"c\ d", '"e | f"'], right_args=["''"])
@example(form="and", left_args=["'$(trace_right hidden)'"], right_args=["'a && b'"])
@example(form="or", left_args=["line\\\ncontinuation"], right_args=["skipped"])
@example(form="pipe", left_args=['"a | b"'], right_args=[r"c\ d"])
@example(form="subshell", left_args=["'a ) b'"], right_args=["'c ; d'"])
@example(form="substitution", left_args=["'$(trace_right hidden)'"], right_args=["'a ) b'"])
def test_shell_invocations_against_real_shell(trace_directory: Path, shell_name, form, left_args, right_args):
    shell = "/bin/sh" if shell_name == "sh" else shutil.which("zsh")
    if shell is None:
        pytest.skip("zsh is unavailable")

    left = " ".join((COMMANDS[0], *left_args))
    right = " ".join((COMMANDS[1], *right_args))
    command = FORMS[form].format(left=left, right=right)
    log = trace_directory / "argv.log"
    log.unlink(missing_ok=True)
    subprocess.run(
        [os.path.abspath(shell), *(["-f"] if shell_name == "zsh" else []), "-c", command],
        cwd=trace_directory,
        env={
            "PATH": str(trace_directory),
            "HOME": str(trace_directory),
            "LC_ALL": "C",
            "TRACE_LOG": str(log),
        },
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=5,
        check=True,
    )
    observed = [tuple(line.split("\t")) for line in log.read_text(encoding="utf-8").splitlines()]

    # Substitution output is dynamic argv, so compare the enclosing command's static prefix.
    def static_argv(invocation):
        if form == "substitution" and invocation[0] == COMMANDS[0]:
            return invocation[:-1]
        return invocation

    # Pipeline scheduling can reorder the trace, and each generated executable occurs once.
    actual = {static_argv(invocation) for invocation in observed}
    assert len(observed) == len(actual)
    assert {invocation[0] for invocation in actual} == set(COMMANDS[:1] if form == "or" else COMMANDS)
    attempted = {static_argv(invocation) for invocation in command_invocations(command, include_other=True)}
    assert actual <= attempted
    assert {invocation[0] for invocation in attempted - actual} == ({COMMANDS[1]} if form == "or" else set())

    # The definite-segment pass leaves conditional successors and substitution bodies to other passes.
    definite = {
        static_argv(invocation)
        for segment in _definite_segments(*shell_parts(command))
        for invocation in _segment_invocations(segment, include_other=True)
    }
    expected = actual if form not in {"and", "substitution"} else {
        invocation for invocation in actual if invocation[0] == COMMANDS[0]
    }
    assert definite == expected
