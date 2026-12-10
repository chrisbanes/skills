import importlib.util
import sys
from pathlib import Path

from hypothesis import example, given
from hypothesis import strategies as st


SCRIPT = Path(__file__).resolve().parents[2] / "skills/gradle-run/scripts/gradle_run.py"
SPEC = importlib.util.spec_from_file_location("gradle_run_hypothesis", SCRIPT)
assert SPEC and SPEC.loader
GRADLE_RUN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GRADLE_RUN
SPEC.loader.exec_module(GRADLE_RUN)

TEXT = st.text(alphabet=st.characters(), max_size=80)


@given(text=TEXT, limit=st.integers(min_value=3, max_value=100))
@example(text="é🙂\udcff", limit=6)
def test_shortened_is_bounded_and_idempotent(text, limit):
    shortened = GRADLE_RUN.shortened(text, limit)
    assert len(shortened.encode("utf-8")) <= limit
    assert GRADLE_RUN.shortened(shortened, limit) == shortened


@st.composite
def credentials(draw):
    kind = draw(st.sampled_from(("assignment", "authorization", "bearer", "url", "url_assignment")))
    if kind == "bearer":
        # Standalone bearer values use the ASCII token alphabet with optional trailing padding.
        token = draw(st.text("abcABC012._~+/-", min_size=1, max_size=20))
        secret = f"CANARY-{token}" + "=" * draw(st.integers(0, 2))
        prefix, suffix = "é Bearer ", " 🙂"
    elif kind == "url":
        # URL passwords stop at whitespace and userinfo, query, or fragment delimiters.
        chars = st.characters(exclude_characters="@?#").filter(lambda char: not char.isspace())
        token = draw(st.text(chars, max_size=20))
        separator = draw(st.sampled_from(("", ":authorization:", ":token=", "://")))
        secret = f"éCANARY{separator}{token}"
        prefix, suffix = "🙂 https://user:", "@host"
    elif kind == "url_assignment":
        # Query and fragment assignments can contain @, but stay on a single line.
        token = draw(st.text(st.characters(exclude_characters="\r\n"), max_size=20))
        delimiter = draw(st.sampled_from(("?", "#")))
        authority = draw(st.sampled_from(("host:8443", "host", "user:éCANARY@host:8443")))
        redacted_authority = authority.replace("éCANARY", "[REDACTED]")
        path = draw(st.sampled_from(("", "/api")))
        key = draw(st.sampled_from(("password", "token")))
        return (
            f"https://{authority}{path}{delimiter}user=x&{key}=éCANARY:{token}@tail",
            f"https://{redacted_authority}{path}{delimiter}user=x&{key}=[REDACTED]",
        )
    else:
        # Assignment and authorization values stay on a single line.
        token = draw(st.text(st.characters(exclude_characters="\r\n"), max_size=20))
        secret = f"éCANARY{token}"
        if kind == "authorization":
            return f"🙂 Authorization: Bearer {secret}", "🙂 Authorization: [REDACTED]"
        else:
            quote = draw(st.sampled_from(("", '"', "'")))
            key_quote = draw(st.sampled_from(("", '"', "'")))
            separator = draw(st.sampled_from(("=", ":")))
            key = draw(st.sampled_from(("token", "api-key", "password", "credential")))
            prefix, suffix = f"🙂 {key_quote}{key}{key_quote}{separator}", ""
            return prefix + quote + secret + quote, prefix + "[REDACTED]"
    return prefix + secret + suffix, prefix + "[REDACTED]" + suffix


@given(credential=credentials())
@example(
    credential=("https://u:CANARY:authorization:x@host", "https://u:[REDACTED]@host"),
)
@example(credential=('{"token":"éCANARY"}', '{"token":[REDACTED]'))
@example(credential=('"token"=CANARY', '"token"=[REDACTED]'))
@example(credential=("token='é\udcffCANARY'", "token=[REDACTED]"))
@example(
    credential=(
        "jdbc:mysql://db:3306/app?user=x&password=p@ssw0rd",
        "jdbc:mysql://db:3306/app?user=x&password=[REDACTED]",
    ),
)
@example(
    credential=("https://host:8443/api?token=ab@cd rest", "https://host:8443/api?token=[REDACTED]"),
)
@example(credential=("https://user:CANARY://tok@host", "https://user:[REDACTED]@host"))
def test_redact_removes_the_whole_secret_and_is_idempotent(credential):
    text, expected = credential
    redacted = GRADLE_RUN.redact(text)
    assert redacted == expected
    assert GRADLE_RUN.redact(redacted) == redacted
