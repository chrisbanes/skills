import importlib.util
import re
import sys
import tempfile
from pathlib import Path

import pytest
from hypothesis import assume, example, given
from hypothesis import strategies as st


SCRIPT = Path(__file__).resolve().parents[2] / "skills/release-kotlin-library/scripts/release.py"
SPEC = importlib.util.spec_from_file_location("release_kotlin_library_hypothesis", SCRIPT)
assert SPEC and SPEC.loader
RELEASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RELEASE
SPEC.loader.exec_module(RELEASE)

# Everything str.splitlines treats as a line boundary; kept out of line content.
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85  "
CANARY = "CANARY-Zq9x7"

CHARS = st.characters(blacklist_categories=("Cs",), blacklist_characters=LINE_BREAKS)
TEXT = st.text(CHARS, max_size=20)
# Java .properties lines break only on \n, \r and \r\n, so the other splitlines separators are content.
JAVA_TEXT = st.text(st.one_of(CHARS, st.sampled_from(LINE_BREAKS[2:])), max_size=20)
KEYS = st.from_regex(r"[A-Za-z_][A-Za-z0-9_]{0,8}", fullmatch=True)
BLANKS = st.text(" \t", max_size=3)
EOLS = st.sampled_from(("\n", "\r\n"))


def value_chars(*, allow_space: bool, forbidden: str):
    def ok(char: str) -> bool:
        return (allow_space or not char.isspace()) and char not in forbidden
    return st.text(CHARS.filter(ok), max_size=20)


def no_expansion(value: str) -> bool:
    return not any(token in value for token in ("$(", "`", "${"))


def literal(strategy):
    return strategy.filter(no_expansion)


SINGLE = literal(value_chars(allow_space=True, forbidden="'")).map(lambda v: f"'{v}'")


def no_parameter(value: str) -> bool:
    return RELEASE.ENV_PARAMETER.search(value) is None


# A literal "$" is fine unless it starts a parameter expansion such as $HOME or $$.
DOUBLE = literal(value_chars(allow_space=True, forbidden='"')).filter(no_parameter).map(
    lambda v: f'"{v}"')
UNQUOTED = literal(value_chars(allow_space=False, forbidden="'\"")).filter(
    lambda v: not v.startswith("#") and no_parameter(v))
DOTENV_VALUES = st.one_of(SINGLE, DOUBLE, UNQUOTED)


def unquote(raw: str) -> str:
    return raw[1:-1] if raw[:1] in ("'", '"') else raw


@st.composite
def dotenv_files(draw):
    """Serialise a mapping into dotenv text with comments, blanks, prefixes, spacing and LF/CRLF."""
    mapping = draw(st.dictionaries(KEYS, DOTENV_VALUES, max_size=5))
    prefixes = st.sampled_from(("", "export ", "export\t"))
    lines = [f"{draw(BLANKS)}{draw(prefixes)}{key}"
             f"{draw(BLANKS)}={draw(BLANKS)}{raw}{draw(BLANKS)}" for key, raw in mapping.items()]
    for _ in range(draw(st.integers(0, 4))):
        extra = draw(st.one_of(st.just(""), BLANKS, TEXT.map(lambda t: f"{draw(BLANKS)}#{t}")))
        lines.insert(draw(st.integers(0, len(lines))), extra)
    eols = [draw(EOLS) for _ in lines]
    text = "".join(line + eol for line, eol in zip(lines, eols))
    if lines and draw(st.booleans()):
        text = text[:-len(eols[-1])]
    return {key: unquote(raw) for key, raw in mapping.items()}, text


@given(dotenv_files())
@example(({"A": "\\n\\\\ $HOME é🙂", "B": "x"}, "export A='\\n\\\\ $HOME é🙂'\r\nB=x"))
@example(({"A": "a\\nb\\t", "B": "x\\ny"}, 'A="a\\nb\\t"\nB=\'x\\ny\''))
@example(({"A": "price$", "B": "price$"}, 'A="price$"\nB=price$'))
@example(({"A": "$HOME", "B": ""}, "# c\r\n\n A = '$HOME' \r\nB=\"\"\r\n"))
def test_dotenv_round_trips_supported_grammar(case):
    mapping, text = case
    assert RELEASE.parse_dotenv(text) == mapping


@st.composite
def malformed_lines(draw):
    """One unsupported line whose secret-looking value is the canary, plus its expected diagnostic."""
    kind = draw(st.sampled_from((
        "unterminated", "embedded_quote", "unquoted_space", "unquoted_quote", "hash_start",
        "expansion", "parameter", "bad_syntax",
    )))
    key = draw(KEYS)
    tail = draw(value_chars(allow_space=False, forbidden="'\"`#$"))
    quote = draw(st.sampled_from(("'", '"')))
    unsupported = "unsupported .env syntax"
    if kind == "unterminated":
        return f"{key}={quote}{CANARY}{tail}", "unterminated quoted value"
    if kind == "embedded_quote":
        return f"{key}={quote}{CANARY}{quote}{tail}{quote}", unsupported
    if kind == "unquoted_space":
        space = draw(st.sampled_from((" ", "\t")))
        return f"{key}={CANARY}{space}x{tail}", unsupported
    if kind == "unquoted_quote":
        return f"{key}={CANARY}{quote}{tail}", unsupported
    if kind == "hash_start":
        return f"{key}=#{CANARY}{tail}", unsupported
    if kind == "expansion":
        token = draw(st.sampled_from(("$(", "`", "${")))
        # Command substitution and backticks are rejected in every quote style.
        wrap = draw(st.sampled_from(("", "'", '"')))
        return f"{key}={wrap}{CANARY}{token}{tail}{wrap}", unsupported
    if kind == "parameter":
        wrap = draw(st.sampled_from(("", '"')))  # single quotes keep $VAR literal
        name = draw(st.sampled_from(list("AZaz09_?*@#!$-")))
        return f"{key}={wrap}{CANARY}${name}{wrap}", unsupported
    return draw(st.sampled_from((f"1{key}={CANARY}", f"{key} {CANARY}", f"{CANARY}", f"{key}:{CANARY}"))), unsupported


@given(before=dotenv_files(), bad=malformed_lines(), after=dotenv_files(), eol=EOLS, end=st.sampled_from(("", "\n", "\r\n")))
@example(({"A": "prior-secret"}, "A=prior-secret"), ("BROKEN", "unsupported .env syntax"),
         ({"B": "later-secret"}, "B=later-secret"), "\n", "")
@example(({}, ""), ("A='CANARY", "unterminated quoted value"), ({}, ""), "\n", "")
def test_dotenv_rejects_malformed_lines_with_a_sanitized_diagnostic(before, bad, after, eol, end):
    line, expected = bad
    number = len((before[1] + eol).splitlines()) + 1
    with pytest.raises(ValueError) as error:
        # The malformed line may be the last one, with no line ending at all.
        RELEASE.parse_dotenv(before[1] + eol + line + (eol if after[1] else end) + after[1])
    # The exact message form means no value, from this line or any other, can appear in it.
    assert str(error.value) == f"{expected} on line {number}"


@pytest.mark.parametrize(("text", "message"), [
    ("A=#CANARY", "unsupported .env syntax on line 1"),
    ("A=first second", "unsupported .env syntax on line 1"),
    ("A=first\tsecond\n", "unsupported .env syntax on line 1"),
    ("OK=1\nA='CANARY", "unterminated quoted value on line 2"),
    ('OK=1\r\nA="CANARY', "unterminated quoted value on line 2"),
    ("A='", "unterminated quoted value on line 1"),
    ("A='CANARY''tail'", "unsupported .env syntax on line 1"),
    ('A="CANARY""tail"', "unsupported .env syntax on line 1"),
])
def test_dotenv_rejects_fixed_malformed_cases_with_exact_diagnostics(text, message):
    with pytest.raises(ValueError) as error:
        RELEASE.parse_dotenv(text)
    assert str(error.value) == message


@pytest.mark.parametrize("quote", ["", "'", '"'])
@pytest.mark.parametrize("value", ["${HOME}", "$(whoami)", "`whoami`"])
def test_dotenv_rejects_expansion_in_every_quote_style(quote, value):
    with pytest.raises(ValueError, match="^unsupported .env syntax on line 1$"):
        RELEASE.parse_dotenv(f"A={quote}{value}{quote}")


def test_dotenv_double_quotes_do_not_process_escapes():
    assert RELEASE.parse_dotenv('A="a\\nb\\t\\\\"') == {"A": "a\\nb\\t\\\\"}


def test_dotenv_single_quotes_keep_parameters_literal():
    assert RELEASE.parse_dotenv(f"A='{CANARY}$HOME'") == {"A": f"{CANARY}$HOME"}


@st.composite
def line_files(draw, key):
    """Lines (text, eol) before and after one target line, including keys that merely share its prefix."""
    neighbours = st.builds(lambda suffix, value: f"{key}{suffix}={value}",
                           st.sampled_from(("_STAGING", "X", "2", "_")), JAVA_TEXT)
    other = st.one_of(JAVA_TEXT.filter(lambda t: not t.startswith(f"{key}=")), neighbours)
    plain = st.lists(st.tuples(other, st.sampled_from(("\n", "\r\n", "\r"))), max_size=5)
    before, after = draw(plain), draw(plain)
    if after:  # the untouched final line may lack a terminator
        after[-1] = (after[-1][0], draw(st.sampled_from(("", "\n", "\r\n", "\r"))))
    # The target may be unterminated only when it is the last line.
    eol = draw(st.sampled_from(("\n", "\r\n", "\r") if after else ("\n", "\r\n", "\r", "")))
    return before, eol, after


PROPERTY_KEYS = st.sampled_from(("VERSION_NAME", "a", "A_b1"))


@given(key=PROPERTY_KEYS, old=JAVA_TEXT, new=JAVA_TEXT, parts=st.data())
def test_updated_property_changes_only_the_value_and_is_idempotent(key, old, new, parts):
    before, eol, after = parts.draw(line_files(key))
    head = "".join(text + e for text, e in before)
    tail = "".join(text + e for text, e in after)
    original = f"{head}{key}={old}{eol}{tail}"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "gradle.properties"
        path.write_bytes(original.encode("utf-8"))
        first = RELEASE.updated_property(key, new, path)
        assert first == f"{head}{key}={new}{eol}{tail}"
        path.write_bytes(first.encode("utf-8"))
        assert RELEASE.updated_property(key, new, path) == first


@given(key=PROPERTY_KEYS, new=JAVA_TEXT, text=JAVA_TEXT)
@example(key="K", new="new", text="old")  # also covers "x\x0bK=old"
def test_updated_property_requires_exactly_one_key(key, new, text):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "gradle.properties"
        for content in (f"x={text}\n", f"x\x0b{key}={text}\n", f"{key}=1\n{key}={text}\n"):
            path.write_bytes(content.encode("utf-8"))
            with pytest.raises(ValueError):
                RELEASE.updated_property(key, new, path)


SEPARATORS = st.sampled_from((*LINE_BREAKS, "\r\n"))


@given(key=PROPERTY_KEYS, pieces=st.lists(st.tuples(st.booleans(), JAVA_TEXT, SEPARATORS), max_size=6))
@example(key="K", pieces=[(False, "x", "\x0b"), (True, "", "\n")])
def test_get_and_updated_property_agree_on_the_key_line(key, pieces):
    assume(all(f"{key}=" not in text for _, text, _ in pieces))  # keep filler from imitating the tagged key
    original = "".join((f"{key}=t{n};" if is_key else text) + sep for n, (is_key, text, sep) in enumerate(pieces))
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "gradle.properties"
        path.write_bytes(original.encode("utf-8"))
        try:
            got = RELEASE.get_property(key, path)
        except ValueError:
            with pytest.raises(ValueError):
                RELEASE.updated_property(key, "NEW", path)
            return
        # Tags are unique, so the rewritten line is the one whose value get_property returned.
        tag = f"{key}={got.split(';')[0]};"
        assert original.count(tag) == 1
        assert RELEASE.updated_property(key, "NEW", path) == re.sub(re.escape(tag) + r"[^\r\n]*", f"{key}=NEW", original)


UNRELEASED = st.sampled_from(("## Unreleased", "# Unreleased", "Unreleased"))
RELEASE_HEADING = st.sampled_from(("## {version} ({date})", "## {version}", "# v{version} - {date}"))
VERSION = st.from_regex(r"[0-9A-Za-z][0-9A-Za-z.+-]{0,9}", fullmatch=True)
DATE = st.from_regex(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", fullmatch=True)
CHANGELOG_TEXT = st.text(st.characters(blacklist_categories=("Cs",), blacklist_characters="\r\n"), max_size=20)


@given(unreleased=UNRELEASED, template=RELEASE_HEADING, version=VERSION, date=DATE,
       trailing=BLANKS, eol=EOLS, data=st.data())
def test_updated_changelog_touches_only_the_insertion_point(unreleased, template, version, date, trailing, eol, data):
    heading = template.replace("{version}", version).replace("{date}", date)
    assume(heading != unreleased)  # a release heading equal to Unreleased is not a release
    reserved = {unreleased, heading}
    lines = st.lists(st.tuples(CHANGELOG_TEXT.filter(lambda t: t.rstrip(" \t") not in reserved), EOLS), max_size=5)
    head = "".join(text + e for text, e in data.draw(lines))
    tail_lines = data.draw(lines)
    if tail_lines and data.draw(st.booleans()):  # the untouched final line may lack a terminator
        tail_lines[-1] = (tail_lines[-1][0], "")
    tail = "".join(text + e for text, e in tail_lines)
    prefix = f"{head}{unreleased}{trailing}"
    suffix = eol + tail
    content = prefix + suffix
    config = RELEASE.ChangelogConfig({"unreleased_heading": unreleased, "release_heading": template})

    result = RELEASE.updated_changelog(content, config, version, date)

    assert result == prefix + eol + eol + heading + suffix
    # A second identical application fails closed.
    with pytest.raises(ValueError, match="already contains release heading"):
        RELEASE.updated_changelog(result, config, version, date)


@given(unreleased=UNRELEASED, text=CHANGELOG_TEXT.filter(lambda t: not t.startswith(("#", "U"))))
def test_updated_changelog_fails_closed_on_unusable_unreleased_sections(unreleased, text):
    config = RELEASE.ChangelogConfig({"unreleased_heading": unreleased, "release_heading": "## {version}"})
    for content in (text + "\n", f"{unreleased}\n{unreleased}\n", f"{text}\n{unreleased}"):
        with pytest.raises(ValueError):
            RELEASE.updated_changelog(content, config, "1.0.0", "2026-01-01")


def test_updated_property_leaves_an_unterminated_final_line_alone():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "gradle.properties"
        path.write_bytes(b"VERSION_NAME=old\r\nOTHER=x")
        assert RELEASE.updated_property("VERSION_NAME", "new", path) == "VERSION_NAME=new\r\nOTHER=x"


def test_updated_changelog_leaves_an_unterminated_final_line_alone():
    config = RELEASE.ChangelogConfig({"unreleased_heading": "## Unreleased", "release_heading": "## {version}"})
    assert RELEASE.updated_changelog("## Unreleased\r\n\r\n- keep EOF", config, "1.0.0", "2026-01-01") == (
        "## Unreleased\r\n\r\n## 1.0.0\r\n\r\n- keep EOF")


def test_updated_changelog_keeps_a_trailing_blank_line_and_refuses_a_second_application():
    config = RELEASE.ChangelogConfig({"unreleased_heading": "## Unreleased", "release_heading": "## {version}"})
    result = RELEASE.updated_changelog("## Unreleased\n\n- keep\n\n", config, "1.0.0", "2026-01-01")
    assert result == "## Unreleased\n\n## 1.0.0\n\n- keep\n\n"
    with pytest.raises(ValueError, match="already contains release heading"):
        RELEASE.updated_changelog(result, config, "1.0.0", "2026-01-01")
