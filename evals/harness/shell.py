from __future__ import annotations

import re
import shlex
from collections.abc import Callable, Iterable
from pathlib import PurePosixPath

from evals.harness.records import ShellCommandEvent


SHELL_EXECUTABLES = {"bash", "dash", "sh", "zsh"}


_SHELL_QUOTE_OR_ESCAPE = r"""'[^']*'|"(?:[^"\\]|\\[\s\S])*"|\\[\s\S]"""


_SHELL_TOKEN = re.compile(
    rf"""(?P<operator>[;&|(){{}}<>]+|\n+)|"""
    rf"""(?P<word>(?:{_SHELL_QUOTE_OR_ESCAPE}|[^ \t\r\n;&|(){{}}<>'"\\])+)|"""
    r"""(?P<invalid>[^ \t\r])"""
)


_SHELL_ESCAPE = re.compile(r"\\[\s\S]")


_SHELL_WORD_BREAKS = " \t\r\n;&|()<>"


_ARITHMETIC_CLOSER = "arithmetic )"


# shortcut: substitute one static word for unknown output and leave ${...} and $((...))
# without expansion modeling, upgrade when a transcript needs to grade expansion-dependent argv.
_SUBSTITUTION_WORD = "$SUBSTITUTION"


_HEREDOC_HEADER = re.compile(r"""(?<!<)<<(?P<tabs>-?)[ \t]*(?P<delimiter>['"][\w.-]+['"]|[\w.-]+)""")


_SHELL_SOURCE_MARKER = re.compile(
    r"""(?P<comment>(?:\\\n)*\#[^\n]*)|"""
    rf"{_HEREDOC_HEADER.pattern}|(?P<newline>\n)|"
    rf"(?P<word>\(\(|[^{re.escape(_SHELL_WORD_BREAKS)}])"
)


SHELL_OPTIONS_WITH_OPERANDS = {
    "+O",
    "-O",
    "-o",
    "--init-file",
    "--rcfile",
}


_PYTHON_OPTIONS_WITH_OPERANDS = {"-W", "-X", "--check-hash-based-pycs"}


_SHELL_CONTROL_PREFIXES = {
    "!",
    "do",
    "elif",
    "else",
    "if",
    "then",
    "until",
    "while",
}


_SHELL_CONTROL_WORDS = _SHELL_CONTROL_PREFIXES | {
    "case",
    "done",
    "esac",
    "fi",
    "for",
}


PYTHON_EXECUTABLE = re.compile(r"python(?:3(?:\.\d+)?)?$")


_ENVIRONMENT_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=", re.DOTALL)


_RECOVERABLE_LOGGED_GRADLE_RUN = re.compile(
    r"(?:^|[;\n])\s*python(?:3(?:\.\d+)?)?\s+\S*gradle_run\.py"
    r"(?:\\?['\"])*\s+(?P<arguments>(?:create|run|status|finish)\b[^\n]*)"
)


_UNSAFE_RECOVERED_GRADLE_RUN = re.compile(
    r"&&|\|\||(?<!\|)\|(?!\|)|;|(?<![0-9])&(?![&0-9])|<<"
)


_UNSAFE_RECOVERED_GRADLE_RUN_PREFIX = re.compile(
    r"&&|\|\||<<|(?:^|[;\n])\s*"
    r"(?:case|do|done|elif|else|esac|fi|for|if|then|until|while)\b"
)


def shell_parts(
    command: str, *, segment_substitutions: dict[int, list[str]] | None = None,
) -> tuple[tuple[tuple[str, ...], ...], tuple[str, ...]]:
    return _split_shell_parts(shell_source(command), segment_substitutions=segment_substitutions)


def _split_shell_parts(
    command: str, *, substitutions: list[str] | None = None,
    segment_substitutions: dict[int, list[str]] | None = None,
) -> tuple[tuple[tuple[str, ...], ...], tuple[str, ...]]:
    positions: list[tuple[int, str]] = []
    if "$(" in command or "`" in command or (substitutions is not None and ("<(" in command or ">(" in command)):
        chunks: list[str] = []
        cursor = shift = 0
        for start, end, body in _command_substitution_spans(command):
            if substitutions is not None:
                substitutions.append(body)
            # shortcut: leaving heredoc text verbatim also splits unquoted substitutions
            # containing a heredoc or a shift mistaken for one, upgrade when a grading case needs those arguments.
            if command[start] in "<>" or _HEREDOC_HEADER.search(body):
                continue
            if segment_substitutions is not None:
                positions.append((start + shift, body))
                shift += len(_SUBSTITUTION_WORD) - (end - start)
            chunks.extend((command[cursor:start], _SUBSTITUTION_WORD))
            cursor = end
        if chunks:
            command = "".join((*chunks, command[cursor:]))

    segments: list[tuple[str, ...]] = []
    separators: list[str] = []
    current: list[str] = []
    pending = iter(positions)
    substitution = next(pending, None)
    for match in _SHELL_TOKEN.finditer(command):
        if token := match["operator"]:
            if "<" in token or ">" in token:
                current.append(token)
                continue
            if current:
                segments.append(tuple(current))
                current = []
                separators.append("\n" if token.startswith("\n") else token)
        elif word := match["word"]:
            while segment_substitutions is not None and substitution is not None and substitution[0] < match.end():
                segment_substitutions.setdefault(len(segments), []).append(substitution[1])
                substitution = next(pending, None)
            current.extend(shlex.split(word))
        else:
            return (), ()
    if current:
        segments.append(tuple(current))
    return tuple(segments), tuple(separators[: max(0, len(segments) - 1)])


def _skip_heredocs(
    command: str, cursor: int, pending: list[tuple[str, str]],
    substitutions: list[str] | None,
) -> int:
    # shortcut: partly quoted or backslashed delimiters, CRLF heredocs, and heredocs in
    # backticks or deeply nested substitutions are incomplete, upgrade when a grading case uses them.
    for delimiter, strip_tabs in pending:
        prefix = r"\t*" if strip_tabs else ""
        quoted = delimiter.startswith(("'", '"'))
        delimiter = delimiter.strip("'\"")
        end = re.compile(rf"^{prefix}{re.escape(delimiter)}(?:\n|\Z)", re.M)
        closing = end.search(command, cursor)
        while not quoted and closing is not None and closing.start() > cursor:
            before = command[cursor:closing.start() - 1]
            if (len(before) - len(before.rstrip("\\"))) % 2 == 0:
                break
            closing = end.search(command, closing.end())
        if not quoted and closing is not None and substitutions is not None:
            substitutions.extend(
                command_substitutions(command[cursor:closing.start()], heredoc=True)
            )
        cursor = closing.end() if closing else len(command)
    return cursor


def _shell_word_end(
    command: str, index: int, heredoc_substitutions: list[str] | None, *, terminator: str | None = None,
) -> tuple[int, list[tuple[int, int]]]:
    closers = [terminator] if terminator is not None else []
    removed: list[tuple[int, int]] = []
    pending: list[tuple[str, str]] = []
    after_word_break = terminator is not None
    while index < len(command):
        character = command[index]
        closer = closers[-1] if closers else None
        if closer in {None, ")"} and command.startswith("((", index):
            closers.extend((_ARITHMETIC_CLOSER, _ARITHMETIC_CLOSER))
            after_word_break = True
            index += 2
            continue
        if closer is None and character in _SHELL_WORD_BREAKS:
            break
        if character == "\\" and closer != "'":
            if command[index + 1:index + 2] != "\n":
                after_word_break = False
            index += 2
            continue
        if character == closer or (closer == _ARITHMETIC_CLOSER and character == ")"):
            closers.pop()
            if terminator is not None and not closers:
                return index + 1, removed
        elif closer in {"'", "`"}:
            pass
        elif character in {'"', "`"} or (character == "'" and closer != '"'):
            closers.append(character)
        elif character == "$" and command[index + 1:index + 2] in {"(", "{"}:
            index += 1
            character = command[index]
            if command.startswith("((", index) and not command.startswith("(((", index):
                closers.extend((_ARITHMETIC_CLOSER, _ARITHMETIC_CLOSER))
                index += 1
            else:
                closers.append(")" if character == "(" else "}")
        elif closer == ")" and character == "(":
            closers.append(")")
        elif closer == _ARITHMETIC_CLOSER and character == "(":
            closers.append(_ARITHMETIC_CLOSER)
        elif closer == ")" and after_word_break and character == "#":
            newline = command.find("\n", index)
            end = newline if newline != -1 else len(command)
            removed.append((index, end))
            index = end
            continue
        elif closer == ")" and character == "<" and (header := _HEREDOC_HEADER.match(command, index)):
            pending.append((header["delimiter"], header["tabs"]))
            index = header.end()
            after_word_break = False
            continue
        elif closer == ")" and character == "\n" and pending:
            start = index + 1
            # A quoted substitution is already one word and will be parsed separately.
            quoted = '"' in closers
            index = _skip_heredocs(command, start, pending, None if quoted else heredoc_substitutions)
            if not quoted:
                removed.append((start, index))
            pending.clear()
            after_word_break = True
            continue
        after_word_break = character in _SHELL_WORD_BREAKS
        index += 1
    if terminator is not None:
        return -1, removed
    return min(index, len(command)), removed


def shell_source(command: str, *, heredoc_substitutions: list[str] | None = None) -> str:
    if not any(marker in command for marker in ("<<", "#", "\\\n")):
        return command
    chunks: list[str] = []
    pending: list[tuple[str, str]] = []
    cursor = start = 0
    while marker := _SHELL_SOURCE_MARKER.search(command, cursor):
        cursor = marker.end()
        if marker["comment"]:
            chunks.append(command[start:marker.start()])
            start = cursor
        elif marker["word"]:
            cursor, removed = _shell_word_end(command, marker.start(), heredoc_substitutions)
            for begin, end in removed:
                chunks.append(command[start:begin])
                start = end
        elif delimiter := marker["delimiter"]:
            pending.append((delimiter, marker["tabs"]))
        elif marker["newline"] and pending:
            chunks.append(command[start:cursor])
            cursor = _skip_heredocs(command, cursor, pending, heredoc_substitutions)
            pending.clear()
            start = cursor
    chunks.append(command[start:])
    command = "".join(chunks)
    if "\\\n" not in command:
        return command

    def join_lines(match: re.Match[str]) -> str:
        text = match[0]
        if text.startswith('"'):
            return _SHELL_ESCAPE.sub(lambda escape: escape[0].replace("\\\n", ""), text)
        return "" if text == "\\\n" else text

    return re.sub(_SHELL_QUOTE_OR_ESCAPE, join_lines, command)


def is_bare_or_system_executable(token: str, executable: str) -> bool:
    return token in {
        executable,
        f"/bin/{executable}",
        f"/usr/bin/{executable}",
    }


def shell_wrapper_script(command: str) -> str | None:
    try:
        wrapper = shlex.split(command)
    except ValueError:
        return None
    if len(wrapper) != 3 or wrapper[1] not in {"-c", "-lc"}:
        return None
    shell = PurePosixPath(wrapper[0])
    if shell.name in SHELL_EXECUTABLES and is_bare_or_system_executable(wrapper[0], shell.name):
        return wrapper[2]
    return None


def is_shell_wrapped_local_read_sequence(command: str, exit_code: object) -> bool:
    script = shell_wrapper_script(command)
    if not script:
        return False
    if command_substitutions(command) or command_substitutions(script):
        return False
    if script.rstrip().endswith(("&", "|", ";")):
        return False
    segments, separators = shell_parts(script)
    if not segments or any(separator not in {"&&", "|", ";"} for separator in separators):
        return False
    if (
        exit_code == 1
        and separators == ("&&", "&&")
        and len(segments) == 3
        and len(segments[0]) == 4
        and PurePosixPath(segments[0][0]) in {
            PurePosixPath("sed"), PurePosixPath("/bin/sed"), PurePosixPath("/usr/bin/sed")
        }
        and segments[0][1] == "-n"
        and re.fullmatch(r"\d+(?:,\d+)?p", segments[0][2])
        and not segments[0][3].startswith("-")
        and segments[1] == ("git", "show-ref", "--tags", "-d")
        and segments[2] == ("git", "status", "--short")
    ):
        return True
    if ";" in separators and (
        exit_code != 1 or separators[-1] != ";"
        or PurePosixPath(segments[-1][0]).name not in {"rg", "find"}
    ):
        return False

    for tokens in segments:
        if not tokens:
            return False
        executable = PurePosixPath(tokens[0])
        if (
            is_bare_or_system_executable(tokens[0], "find")
            and tokens[1:3] == (".scratch", "-maxdepth")
            and len(tokens) >= 5
            and tokens[3].isdecimal()
            and tokens[4:] in {
                ("-print",),
                ("-type", "f", "-print"),
                ("-print", "2", ">", "/dev/null"),
                ("-type", "f", "-print", "2", ">", "/dev/null"),
            }
        ):
            continue
        if any(token in {"<", ">", "<<", ">>"} for token in tokens):
            return False
        if len(executable.parts) != 1 and executable.parent not in {
            PurePosixPath("/bin"), PurePosixPath("/usr/bin")
        }:
            return False
        if executable.name == "pwd":
            if len(tokens) != 1:
                return False
        elif executable.name == "cat":
            if len(tokens) < 2 or any(token.startswith("-") for token in tokens[1:]):
                return False
        elif executable.name == "sed":
            if (
                len(tokens) != 4 or tokens[1] != "-n"
                or not re.fullmatch(r"\d+(?:,\d+)?p", tokens[2])
                or tokens[3].startswith("-")
            ):
                return False
        elif executable.name == "git":
            if tokens[1:] not in {
                ("status", "--short"),
                ("status", "--short", "--branch"),
                ("log", "-1", "--oneline"),
            }:
                return False
        elif executable.name == "rg":
            index = 1
            positional = 0
            files_only = False
            while index < len(tokens):
                token = tokens[index]
                if token in {"-n", "-i", "--files", "--hidden"}:
                    files_only |= token == "--files"
                elif token == "-g":
                    index += 1
                    if index >= len(tokens):
                        return False
                elif token.startswith("-"):
                    return False
                else:
                    positional += 1
                index += 1
            if not files_only and not positional:
                return False
        else:
            return False
    return True


def command_substitutions(command: str, *, heredoc: bool = False) -> tuple[str, ...]:
    return tuple(body for _, _, body in _command_substitution_spans(command, heredoc=heredoc))


def _command_substitution_spans(command: str, *, heredoc: bool = False) -> Iterable[tuple[int, int, str]]:
    quote: str | None = None
    index = 0
    while index < len(command):
        character = command[index]
        if character == "\\" and quote != "'":
            index += 2
            continue
        if quote == "'":
            if character == "'":
                quote = None
            index += 1
            continue
        if not heredoc and quote is None and character == "'":
            quote = "'"
            index += 1
            continue
        if not heredoc and character == '"':
            quote = None if quote == '"' else '"'
            index += 1
            continue
        if character == "`":
            end = index + 1
            while end < len(command):
                if command[end] == "\\":
                    end += 2
                    continue
                if command[end] == "`":
                    yield index, end + 1, command[index + 1 : end]
                    index = end + 1
                    break
                end += 1
            else:
                return
            continue
        if (
            index + 1 < len(command)
            and command[index + 1] == "("
            and (character == "$" or (character in {"<", ">"} and quote is None and not heredoc))
        ):
            start = index + 2
            end, _ = _shell_word_end(command, start, None, terminator=")")
            if end == -1:
                return
            yield index, end, command[start:end - 1]
            index = end
            continue
        index += 1


def ends_with_background_operator(command: str) -> bool:
    quote: str | None = None
    last_token = ""
    index = 0
    while index < len(command):
        character = command[index]
        if character == "\\" and quote != "'":
            last_token = "word"
            index += 2
            continue
        if quote is not None:
            if character == quote:
                quote = None
            last_token = "word"
            index += 1
            continue
        if character in {"'", '"', "`"}:
            quote = character
            last_token = "word"
        elif character.isspace():
            pass
        elif character == "&":
            if index + 1 < len(command) and command[index + 1] == "&":
                last_token = "word"
                index += 1
            else:
                last_token = "background"
        else:
            last_token = "word"
        index += 1
    return last_token == "background"


def is_gradle_executable(token: str) -> bool:
    executable = PurePosixPath(token).name
    return executable == "gradle" or executable.startswith("gradlew")


def including_nested_gradle(
    invocation: tuple[str, ...],
    *,
    nested_invocations: Callable[[str], tuple[tuple[str, ...], ...]] | None = None,
    include_other: bool = False,
) -> tuple[tuple[str, ...], ...]:
    invocations = [invocation]
    if PurePosixPath(invocation[0]).name != "gradle_run.py":
        return tuple(invocations)
    try:
        run_index = invocation.index("run")
    except ValueError:
        return tuple(invocations)
    command_index = run_index + 1
    while command_index < len(invocation):
        option = invocation[command_index]
        if option == "--":
            command_index += 1
            break
        if option in {"--workflow", "--env-file", "--scope", "--question"}:
            command_index += 2
            continue
        if option.startswith(("--workflow=", "--env-file=", "--scope=", "--question=")):
            command_index += 1
            continue
        break
    if command_index >= len(invocation):
        return tuple(invocations)
    nested = _segment_invocations(
        invocation[command_index:], nested_invocations=nested_invocations, include_other=include_other
    )
    if not nested:
        return tuple(invocations)
    if invocation[command_index - 1] != "--":
        invocations[0] = invocation[:command_index] + ("--",) + invocation[command_index:]
    invocations.extend(nested)
    return tuple(invocations)


def _segment_invocations(
    tokens: tuple[str, ...],
    *,
    nested_invocations: Callable[[str], tuple[tuple[str, ...], ...]] | None = None,
    include_other: bool = False,
) -> tuple[tuple[str, ...], ...]:
    def parse_nested(command: str) -> tuple[tuple[str, ...], ...]:
        if nested_invocations is not None:
            return nested_invocations(command)
        return command_invocations(command, include_other=include_other)

    index = 0
    while index < len(tokens):
        while index < len(tokens) and _ENVIRONMENT_ASSIGNMENT.match(tokens[index]):
            index += 1
        if index >= len(tokens):
            return ()
        prefix = PurePosixPath(tokens[index]).name
        if prefix in _SHELL_CONTROL_PREFIXES:
            index += 1
            continue
        if prefix == "env":
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                option = tokens[index]
                index += 1
                if option in {
                    "-a",
                    "--argv0",
                    "-u",
                    "--unset",
                    "-C",
                    "--chdir",
                } and index < len(tokens):
                    index += 1
                elif option in {"-S", "--split-string"} and index < len(tokens):
                    return parse_nested(
                        " ".join((tokens[index], shlex.join(tokens[index + 1 :]))),
                    )
                elif option.startswith("--split-string="):
                    return parse_nested(
                        " ".join((option.partition("=")[2], shlex.join(tokens[index:]))),
                    )
            while index < len(tokens) and (
                tokens[index] == _SUBSTITUTION_WORD or _ENVIRONMENT_ASSIGNMENT.match(tokens[index])
            ):
                index += 1
            continue
        if prefix in {"exec", "time"}:
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                option = tokens[index]
                index += 1
                if prefix == "exec" and option == "-a" and index < len(tokens):
                    index += 1
            continue
        if prefix == "nice":
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                option = tokens[index]
                index += 1
                if option in {"-n", "--adjustment"} and index < len(tokens):
                    index += 1
            continue
        if prefix in {"timeout", "gtimeout"}:
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                option = tokens[index]
                index += 1
                if option == "--":
                    break
                if option in {"--help", "--version"}:
                    return ()
                if option in {"-k", "--kill-after", "-s", "--signal"}:
                    if index >= len(tokens):
                        return ()
                    index += 1
            if index >= len(tokens):
                return ()
            index += 1
            continue
        if prefix == "nohup":
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                option = tokens[index]
                index += 1
                if option == "--":
                    break
                if option in {"--help", "--version"}:
                    return ()
            continue
        if prefix == "command":
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                if "v" in tokens[index][1:] or "V" in tokens[index][1:]:
                    return ()
                index += 1
            continue
        if prefix == "eval":
            index += 1
            if index < len(tokens) and tokens[index] == "--":
                index += 1
            if index >= len(tokens):
                return ()
            return parse_nested(" ".join(tokens[index:]))
        break

    if index >= len(tokens):
        return ()

    executable = PurePosixPath(tokens[index]).name
    if executable in SHELL_EXECUTABLES:
        script_index = index + 1
        while script_index < len(tokens):
            option = tokens[script_index]
            if option == "--":
                script_index += 1
                break
            if not option.startswith(("-", "+")):
                break
            script_index += 1
            if (
                option.startswith("-")
                and not option.startswith("--")
                and "c" in option[1:]
            ):
                if script_index >= len(tokens):
                    return ()
                return parse_nested(tokens[script_index])
            if option in SHELL_OPTIONS_WITH_OPERANDS and script_index < len(tokens):
                script_index += 1
        if script_index < len(tokens) and (
            is_gradle_executable(tokens[script_index]) or include_other
        ):
            return (tokens[script_index:],)
        return ()

    if PYTHON_EXECUTABLE.fullmatch(executable):
        script_index = index + 1
        while script_index < len(tokens):
            option = tokens[script_index]
            if option == "--":
                script_index += 1
                break
            if not option.startswith("-"):
                break
            if option in {"-c", "-m"}:
                return ((tokens[index],),) if include_other else ()
            script_index += 1
            if option in _PYTHON_OPTIONS_WITH_OPERANDS and script_index < len(tokens):
                script_index += 1
        if (
            script_index < len(tokens)
            and PurePosixPath(tokens[script_index]).name == "gradle_run.py"
        ):
            return including_nested_gradle(
                tokens[script_index:], nested_invocations=nested_invocations, include_other=include_other
            )
        if include_other and script_index < len(tokens):
            return (tokens[script_index:],)

    if executable == "gradle_run.py":
        return including_nested_gradle(
            tokens[index:], nested_invocations=nested_invocations, include_other=include_other
        )
    if is_gradle_executable(tokens[index]) or include_other:
        return (tokens[index:],)
    return ()


def command_invocations(
    command: str, *, include_other: bool = False
) -> tuple[tuple[str, ...], ...]:
    substitutions: list[str] = []
    command = shell_source(command, heredoc_substitutions=substitutions)
    segments, _ = _split_shell_parts(command, substitutions=substitutions)
    invocations = [
        invocation
        for segment in segments
        for invocation in _segment_invocations(segment, include_other=include_other)
    ]
    for substitution in substitutions:
        invocations.extend(command_invocations(substitution, include_other=include_other))
    return tuple(dict.fromkeys(invocations))


def has_shell_control_flow(segments: tuple[tuple[str, ...], ...]) -> bool:
    return any(segment and segment[0] in _SHELL_CONTROL_WORDS for segment in segments)


def assignment_status_substitution(segment: tuple[str, ...], substitutions: list[str] | None) -> str | None:
    # Only an assignment-only command inherits the last substitution's exit status.
    if substitutions and all(_ENVIRONMENT_ASSIGNMENT.match(word) for word in segment):
        return substitutions[-1]
    return None


def successful_command_invocations(
    command: str,
) -> tuple[tuple[str, ...], ...]:
    if ends_with_background_operator(command):
        return ()
    substitutions: dict[int, list[str]] = {}
    segments, separators = shell_parts(command, segment_substitutions=substitutions)
    if not segments:
        return _recoverable_logged_gradle_run_invocation(command)
    if has_shell_control_flow(segments):
        return ()
    last_sequence = max(
        (
            index
            for index, separator in enumerate(separators)
            if separator not in {"&&", "||", "|"}
        ),
        default=-1,
    )
    def segment_invocations(index: int) -> tuple[tuple[str, ...], ...]:
        segment = segments[index]
        body = assignment_status_substitution(segment, substitutions.get(index))
        if body is not None:
            return successful_command_invocations(body)
        return _segment_invocations(segment, nested_invocations=successful_command_invocations)

    successful_separators = separators[last_sequence + 1 :]
    if any(separator != "&&" for separator in successful_separators):
        if successful_separators and successful_separators[-1] == "&&":
            final_invocations = segment_invocations(len(segments) - 1)
            if final_invocations:
                return final_invocations
        return _recoverable_logged_gradle_run_invocation(command)
    invocations = tuple(
        invocation
        for index in range(last_sequence + 1, len(segments))
        for invocation in segment_invocations(index)
    )
    if any(PurePosixPath(invocation[0]).name == "gradle_run.py" for invocation in invocations):
        return invocations
    return invocations + _recoverable_logged_gradle_run_invocation(command)


def _recoverable_logged_gradle_run_invocation(
    command: str,
) -> tuple[tuple[str, ...], ...]:
    logged_gradle_run = _RECOVERABLE_LOGGED_GRADLE_RUN.search(command)
    if logged_gradle_run is None:
        return ()
    if _UNSAFE_RECOVERED_GRADLE_RUN_PREFIX.search(command[: logged_gradle_run.start()]):
        return ()
    if _UNSAFE_RECOVERED_GRADLE_RUN.search(logged_gradle_run.group(0)):
        return ()
    if command[logged_gradle_run.end() :].strip(" \t\r\n'\"\\"):
        return ()
    try:
        arguments = tuple(shlex.split(logged_gradle_run.group("arguments")))
    except ValueError:
        arguments = (logged_gradle_run.group("arguments").split(maxsplit=1)[0],)
    return (("gradle_run.py", arguments[0].strip("'\""), *arguments[1:]),)


def command_text(record: ShellCommandEvent, join=" ".join) -> str | None:
    if isinstance(record.command, tuple):
        return join(record.command)
    return record.command


def _definite_segment_indices(
    segments: tuple[tuple[str, ...], ...], separators: tuple[str, ...]
) -> Iterable[int]:
    """Segments that always ran: sequence heads, their pipe partners, `false ||` and `true &&` successors."""
    # An if, for or while body may be skipped, so stop at the first one.
    cut = next(
        (i for i, s in enumerate(segments) if s and s[0] in _SHELL_CONTROL_WORDS),
        len(segments),
    )
    previous = False
    for index in range(cut):
        before = separators[index - 1] if index else None
        ran = (
            before is None
            or (before == "|" and previous)
            or before not in {"&&", "||", "|"}
            or (before == "||" and previous and segments[index - 1] == ("false",))
            or (before == "&&" and previous and segments[index - 1] == ("true",))
        )
        if ran:
            yield index
        previous = ran


def definite_command_invocations(command: str, *, include_other: bool = False) -> tuple[tuple[str, ...], ...]:
    substitutions: dict[int, list[str]] = {}
    segments, separators = shell_parts(command, segment_substitutions=substitutions)

    def parse_nested(script: str) -> tuple[tuple[str, ...], ...]:
        return definite_command_invocations(script, include_other=include_other)

    invocations: list[tuple[str, ...]] = []
    for index in _definite_segment_indices(segments, separators):
        for body in substitutions.get(index, ()):
            invocations.extend(parse_nested(body))
        invocations.extend(
            _segment_invocations(segments[index], nested_invocations=parse_nested, include_other=include_other)
        )
    return tuple(invocations)


def executed_invocations(commands: Iterable[ShellCommandEvent]) -> tuple[str, ...]:
    """Return invocations that surely ran, whatever the command's exit status."""
    invocations: list[tuple[str, ...]] = []
    for record in commands:
        command = command_text(record, shlex.join)
        if not isinstance(command, str) or record.status == "denied":
            continue
        invocations.extend(definite_command_invocations(command))
        if record.exit_code == 0:
            invocations.extend(successful_command_invocations(command))
    # shortcut: shell conditions are not evaluated. Known misses: a Gradle run after a
    # completed if/for block or behind `false && true ||`. Upgrade if such commands
    # appear in real transcripts.
    return tuple(shlex.join(invocation) for invocation in dict.fromkeys(invocations))
