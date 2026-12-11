import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from evals.harness.shell import (
    _SUBSTITUTION_WORD,
    command_invocations,
    definite_command_invocations,
)


LEFT, RIGHT, FAIL, INNER = "trace_left", "trace_right", "trace_fail", "trace_inner"
ZSH = shutil.which("zsh")
SHIM = """#!/bin/sh
record=${0##*/}
for arg do
    record="$record\t$arg"
done
printf '%s\\n' "$record" >> "$TRACE_LOG"
"""


@dataclass(frozen=True)
class Form:
    template: str
    definite: tuple[str, ...]
    skipped: tuple[str, ...] = ()
    drops_empty_expansion: bool = False


FORMS = {
    "sequence": Form("{left}; {right}", (LEFT, RIGHT)),
    "and": Form("{left} && {right}", (LEFT,)),
    "or_skip": Form("{left} || {right}", (LEFT,), skipped=(RIGHT,)),
    "or_run": Form("{fail} || {right}", (FAIL,)),
    "chain": Form("{left} && {fail} || {right}", (LEFT,)),
    "pipe": Form("{left} | {right}", (LEFT, RIGHT)),
    "subshell": Form("( {left}; {right} )", (LEFT, RIGHT)),
    "unquoted": Form("{left} $( {right} ) tail", (LEFT, RIGHT), drops_empty_expansion=True),
    "mid_word": Form("{left} pre$( {right} )post tail", (LEFT, RIGHT)),
    "quoted": Form('''{left} "it's $( {right} )" tail''', (LEFT, RIGHT)),
    "nested": Form('{left} "$( {right} "$( {inner} "a ) b" )" )" tail', (LEFT, RIGHT, INNER)),
    "backticks": Form("{left} pre`{right}`post tail", (LEFT, RIGHT)),
    "assignment": Form("out=$( {right} ) && {left}", (RIGHT,)),
    "skipped_substitution": Form('{left} || {fail} "$( {right} )"', (LEFT,), skipped=(FAIL, RIGHT)),
}
WORD = st.text("abc012_-", min_size=1, max_size=5)
# Arguments expand to strings without tabs or newlines, which delimit trace records.
ARGUMENT = st.one_of(
    WORD,
    WORD.map(lambda word: f"'{word} ; | & ( )'"),
    WORD.map(lambda word: f"{word}\\ space"),
    WORD.map(lambda word: f'"{word} && ||"'),
    st.just("''"),
    st.just("'$(trace_right hidden)'"),
    st.just("line\\\ncontinuation"),
)


@pytest.fixture(scope="module")
def trace_directory(tmp_path_factory):
    root = tmp_path_factory.mktemp("shell-trace")
    for name in (LEFT, RIGHT, FAIL, INNER):
        shim = root / name
        shim.write_text(SHIM + ("exit 1\n" if name == FAIL else ""), encoding="utf-8")
        shim.chmod(0o700)
    return root


@pytest.mark.parametrize("shell", (
    pytest.param(("/bin/sh",), id="sh"),
    pytest.param((ZSH or "zsh", "-f"), id="zsh", marks=pytest.mark.skipif(ZSH is None, reason="zsh is unavailable")),
))
@settings(max_examples=6)  # Explicit examples cover all forms; generated examples vary the arguments.
@given(
    form=st.sampled_from(tuple(FORMS)),
    left_args=st.lists(ARGUMENT, max_size=3),
    right_args=st.lists(ARGUMENT, max_size=3),
)
@example(form="sequence", left_args=["'a ; b'", r"c\ d", '"e | f"'], right_args=["''"])
@example(form="and", left_args=["'$(trace_right hidden)'"], right_args=["'a && b'"])
@example(form="or_skip", left_args=["line\\\ncontinuation"], right_args=["skipped"])
@example(form="or_run", left_args=[], right_args=['"a b"'])
@example(form="chain", left_args=["one"], right_args=['"two ; three"'])
@example(form="pipe", left_args=['"a | b"'], right_args=[r"c\ d"])
@example(form="subshell", left_args=["'a ) b'"], right_args=["'c ; d'"])
@example(form="unquoted", left_args=[], right_args=["'a ) b'"])
@example(form="mid_word", left_args=[], right_args=['"a b"'])
@example(form="quoted", left_args=["'$(trace_right hidden)'"], right_args=['"it\'s ) fine"'])
@example(form="nested", left_args=[], right_args=['"a ; b"'])
@example(form="backticks", left_args=[], right_args=['"a b"'])
@example(form="assignment", left_args=["tail"], right_args=['"a b"'])
@example(form="skipped_substitution", left_args=[], right_args=['"a b"'])
def test_shell_invocations_against_real_shell(trace_directory: Path, shell, form, left_args, right_args):
    scenario = FORMS[form]
    left = " ".join((LEFT, *left_args))
    right = " ".join((RIGHT, *right_args))
    command = scenario.template.format(left=left, right=right, fail=FAIL, inner=INNER)
    log = trace_directory / "argv.log"
    log.unlink(missing_ok=True)
    completed = subprocess.run(
        [*shell, "-c", command],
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
    )
    assert completed.returncode == 0, completed.stderr
    observed = [tuple(line.split("\t")) for line in log.read_text(encoding="utf-8").splitlines()]

    # The shim emits no stdout, so its substitution expands to an empty string.
    def expand_empty_substitution(invocation):
        return tuple(
            arg.replace(_SUBSTITUTION_WORD, "")
            for arg in invocation
            if not (scenario.drops_empty_expansion and arg == _SUBSTITUTION_WORD)
        )

    # Pipeline scheduling can reorder the trace, and each generated executable occurs once.
    actual = set(observed)
    assert len(observed) == len(actual)
    attempted = {
        expand_empty_substitution(invocation)
        for invocation in command_invocations(command, include_other=True)
    }
    assert {invocation[0] for invocation in attempted - actual} == set(scenario.skipped)
    assert actual == {invocation for invocation in attempted if invocation[0] not in scenario.skipped}

    definite = {
        expand_empty_substitution(invocation)
        for invocation in definite_command_invocations(command, include_other=True)
    }
    assert definite == {invocation for invocation in actual if invocation[0] in scenario.definite}
