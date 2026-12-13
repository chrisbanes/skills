import re
import time
from unittest import mock

from hypothesis import example, given, settings
from hypothesis import strategies as st

from evals.tests._fixtures import GRADLE_RUN


TEXT = st.text(alphabet=st.characters(), max_size=80)
# Frozen pre-#303 comparison baseline.
PRE_303_SECRET_ASSIGNMENT = re.compile(
    r"""((?:(?P<quote>["'])|\b)[\w.-]*(?:password|passwd|token|secret|credential|api[-_.]?key)"""
    r"[\w.-]*(?(quote)(?P=quote))\s*[:=]\s*)(?P<value>(?:[^\r\n]*[:=][^\S\r\n]*[\r\n]\s*)*[^\r\n]+)",
    re.IGNORECASE,
)
# Frozen pre-#333 quadratic URL password pass.
PRE_333_URL_PASSWORD = re.compile(r"(://[^:/@\s]*:)([^@\s]+)(@)")


def pre_333_redact_url_passwords(text):
    return PRE_333_URL_PASSWORD.sub(r"\1[REDACTED]\3", text)


URL_FRAGMENTS = st.sampled_from(("://", ":", "/", "@", " ", "\n", "\r", "\t", "\u00a0", "?", "#", "u", "x"))
REDACTION_FRAGMENTS = st.sampled_from((
    "password", "passwd", "token", "secret", "credential", "api", "key", "api key", "db password",
    ":", "=", '"', "'", "\\", " ", ".", "-", "_", "@", "://", "?", "#", "\n", "\r", "x",
))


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
        return f"é Bearer {secret} 🙂", "é Bearer [REDACTED] 🙂"
    if kind == "url":
        # The original URL password match accepts literal query and fragment delimiters.
        chars = st.characters(exclude_characters="@").filter(lambda char: not char.isspace())
        separator = draw(st.sampled_from(("", ":authorization:", ":token=", "://")))
        nested_assignment = separator in (":authorization:", ":token=")
        if nested_assignment:
            # Unescaped delimiters combined with nested assignments are ambiguous.
            chars = chars.filter(lambda char: char not in "/?#")
            user = "user"
        else:
            user = draw(st.sampled_from(("user", "us?er", "us#er")))
        token = draw(st.text(chars, max_size=20))
        secret = f"éCANARY{separator}{token}"
        suffix = "" if nested_assignment else "@host"
        return f"🙂 https://{user}:{secret}@host", f"🙂 https://{user}:[REDACTED]{suffix}"
    if kind == "url_assignment":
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
    # Assignment and authorization values stay on a single line.
    token = draw(st.text(st.characters(exclude_characters="\r\n"), max_size=20))
    secret = f"éCANARY{token}"
    if kind == "authorization":
        return f"🙂 Authorization: Bearer {secret}", "🙂 Authorization: [REDACTED]"
    quote = draw(st.sampled_from(("", '"', "'")))
    key_quote = draw(st.sampled_from(("", '"', "'", r'\"', r"\'")))
    separator = draw(st.sampled_from(("=", ":")))
    keys = ("token", "api-key", "password", "credential", "api key")
    if key_quote:
        keys += ("db password",)
    key = draw(st.sampled_from(keys))
    prefix = f"🙂 {key_quote}{key}{key_quote}{separator}"
    return f"{prefix}{quote}{secret}{quote}", f"{prefix}[REDACTED]"


@given(credential=credentials())
@example(
    credential=("https://u:CANARY:authorization:x@host", "https://u:[REDACTED]"),
)
@example(credential=('{"token":"éCANARY"}', '{"token":[REDACTED]'))
@example(credential=('"token"=CANARY', '"token"=[REDACTED]'))
@example(credential=('"api key": "hunter2secret"', '"api key": [REDACTED]'))
@example(credential=("api key: hunter2secret", "api key: [REDACTED]"))
@example(credential=("api key.foo: x", "api key.foo: [REDACTED]"))
@example(credential=(r'{\"token\": \"hunter2secret\"}', r'{\"token\": [REDACTED]'))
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
@example(credential=("https://user:p#ss@host", "https://user:[REDACTED]@host"))
@example(credential=("ftp://anon:me#1@ftp.x", "ftp://anon:[REDACTED]@ftp.x"))
@example(credential=("https://user:a?b@host?x=1", "https://user:[REDACTED]@host?x=1"))
@example(credential=("https://us?er:secret@host", "https://us?er:[REDACTED]@host"))
@example(
    credential=("https://host:8443/svc;token=ab@cd rest", "https://host:8443/svc;token=[REDACTED]"),
)
@example(credential=("https://u:token=@CANARY", "https://u:[REDACTED]"))
@example(credential=('https://u:CANARY?"api key":x@host', "https://u:[REDACTED]"))
@example(credential=('https://u:CANARY?"api key": x@host', "https://u:[REDACTED]"))
@example(credential=('https://u:CANARY?bearer abc"api key":x@host', "https://u:[REDACTED]"))
@example(
    credential=(
        'https://host:8443/path failed; "api key": x@y',
        'https://host:8443/path failed; "api key": [REDACTED]',
    ),
)
@example(
    credential=(
        'https://u:x"a bearer y bearer z"@h',
        'https://u:x"a bearer [REDACTED] bearer [REDACTED]"@h',
    ),
)
@example(
    credential=("https://u:CANARY:authorization:x@host extra-CANARY", "https://u:[REDACTED]"),
)
@example(
    credential=("jdbc:mysql://:Authorization:@host@://u:CANARY", "jdbc:mysql://:[REDACTED]"),
)
@example(
    credential=(
        "https://u:token=@host Authorization:\nCANARY",
        "https://u:[REDACTED]\n[REDACTED]",
    ),
)
def test_redact_removes_the_whole_secret_and_is_idempotent(credential):
    text, expected = credential
    redacted = GRADLE_RUN.redact(text)
    assert redacted == expected
    # The generated inputs contain at most two credential values.
    assert len(redacted.encode("utf-8", errors="replace")) <= (
        len(text.encode("utf-8", errors="replace")) + 2 * len("[REDACTED]")
    )
    assert GRADLE_RUN.redact(redacted) == redacted


@given(
    before=st.lists(REDACTION_FRAGMENTS, max_size=8).map("".join),
    after=st.lists(REDACTION_FRAGMENTS, max_size=8).map("".join),
)
@example(before="password:", after="")
@example(before="api key:secret\r=", after="")
@example(before=r'\"token\": x secret' + "\n=", after="")
@example(before='pw "api key": x secret\n=', after="")
@example(before="https://u:", after=r'?\"token\":x@host')
def test_redaction_preserves_main_masking(before, after):
    text = before[-26:] + "CANARY" + after[:26]
    with (
        mock.patch.object(GRADLE_RUN, "SECRET_ASSIGNMENT", PRE_303_SECRET_ASSIGNMENT),
        mock.patch.object(GRADLE_RUN, "SPACED_SECRET_ASSIGNMENT", re.compile(r"(?!)(?P<value>)")),
    ):
        main_redacted = GRADLE_RUN.redact(text)
    redacted = GRADLE_RUN.redact(text)
    if "\\" not in text and re.search(r"[\w.-] [\w.-]", text) is None:
        assert redacted == main_redacted
    if "CANARY" not in main_redacted:
        assert "CANARY" not in redacted


@given(limit=st.integers(min_value=3, max_value=45))
@example(limit=4)
@example(limit=5)
@example(limit=15)
@example(limit=19)
@example(limit=20)
@example(limit=21)
def test_redaction_precedes_byte_truncation(limit):
    text = "é token=CANARY🙂SECRET"
    result = GRADLE_RUN.shortened(GRADLE_RUN.redact(text), limit)
    assert result == GRADLE_RUN.shortened("é token=[REDACTED]", limit)
    assert len(result.encode("utf-8")) <= limit


def test_redaction_masks_repeated_url_assignment_overlaps():
    line = "https://u:CANARY:authorization:x@host 123456789\n"
    text = line * 11_000
    assert len(text.encode("utf-8")) == 528_000
    assert GRADLE_RUN.redact(text) == "https://u:[REDACTED]\n" * 11_000


def test_redaction_masks_cross_line_assignments():
    assert GRADLE_RUN.redact('secret"=x api-key=\rCANARY') == 'secret"=x api-key=\r[REDACTED]'
    assert GRADLE_RUN.redact("secret=x api-key=\rCANARY") == "secret=\r[REDACTED]"
    assert GRADLE_RUN.redact('"tokenType": "Basic", password=\nCANARY') == '"tokenType": \n[REDACTED]'
    assert GRADLE_RUN.redact('"tokenType": "Basic", password=\n \nCANARY') == '"tokenType": \n\n[REDACTED]'
    assert GRADLE_RUN.redact('"tokenType": "Basic", password=\u00a0\nCANARY') == '"tokenType": \n[REDACTED]'


def test_redaction_requires_balanced_quotes_on_keys():
    task = "Task ':app:generateTokenSecret': up-to-date"
    assert GRADLE_RUN.redact(task) == task
    assert GRADLE_RUN.redact('{"password": "CANARY"}') == '{"password": [REDACTED]'
    assert GRADLE_RUN.redact("{'token': 'CANARY'}") == "{'token': [REDACTED]"


@settings(max_examples=300)
@given(text=st.lists(URL_FRAGMENTS, max_size=24).map("".join))
@example(text="://u:@")
@example(text="://u:://v:@")
@example(text="://u: @://v:p@")
@example(text="://:@@")
@example(text="://u:" * 5 + "@")
def test_url_password_pass_matches_frozen_base(text):
    assert GRADLE_RUN.redact_url_passwords(text) == pre_333_redact_url_passwords(text)
    with mock.patch.object(GRADLE_RUN, "redact_url_passwords", pre_333_redact_url_passwords):
        base = GRADLE_RUN.redact(text)
    assert GRADLE_RUN.redact(text) == base


def test_url_password_pass_is_linear():
    def best(count):
        text = "://u:" * count
        times = []
        for _ in range(3):
            started = time.process_time()
            GRADLE_RUN.redact_url_passwords(text)
            times.append(time.process_time() - started)
        return min(times)

    # Quadratic growth would give ~64x for 8x input; allow generous slack for noisy CI.
    assert best(16000) < max(best(2000), 0.001) * 24

    def best_spaced_redact(count):
        text = "https://u:@ " * count + '"api key":x@y'
        times = []
        for _ in range(3):
            started = time.process_time()
            GRADLE_RUN.redact(text)
            times.append(time.process_time() - started)
        return min(times)

    assert best_spaced_redact(8000) < max(best_spaced_redact(1000), 0.001) * 24
