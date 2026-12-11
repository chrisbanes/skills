import re
import tempfile
import unittest
from collections.abc import Iterator
from pathlib import Path

from markdown_it.token import Token

from evals.harness.contracts import skill_invocation
from evals.harness.markdown import (
    heading_anchors,
    headings,
    inline_text,
    local_links,
    read_markdown,
)
from evals.harness.suites import ROUTER_SKILL


ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
ROUTER_OMISSIONS = {
    "delegation": "instruction-triggered, not a routing target",
    "lead-task": "brief-triggered by orchestrate, not a routing target",
}


def _section(tokens: list[Token], title: str) -> list[Token]:
    entries = list(headings(tokens))
    for offset, (index, level, name) in enumerate(entries):
        if name == title:
            stop = next(
                (start for start, depth, _ in entries[offset + 1 :] if depth <= level),
                len(tokens),
            )
            return tokens[index + 3 : stop]
    raise AssertionError(f"Missing Markdown section: {title}")


def _tables(tokens: list[Token]) -> Iterator[list[list[Token]]]:
    table: list[list[Token]] | None = None
    row: list[Token] = []
    for token in tokens:
        if token.type == "table_open":
            table = []
        elif token.type == "table_close" and table is not None:
            yield table
            table = None
        elif table is not None:
            if token.type == "tr_open":
                row = []
                table.append(row)
            elif token.type == "inline":
                row.append(token)


def _code_names(cell: Token) -> set[str]:
    return {child.content for child in cell.children or () if child.type == "code_inline"}


# An owner phrase names a skill as a reference's owner: "reference in `skill`",
# "`skill`'s reference" or "the `skill` skill's". A Markdown link in the same sentence
# must stay in that skill's directory. A legitimate mismatch, such as a historical note,
# carries an HTML comment `<!-- owner-mismatch: ok -->` on the same line as the owner
# name or the link.
_OWNER_BEFORE = re.compile(r"\breferences? (?:in|from|of) (?:the )?$", re.IGNORECASE)
_OWNER_AFTER = re.compile(r"^(?: skill['\u2019]s|['\u2019]s references?)\b", re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<!\b(?i:e\.g))(?<!\b(?i:i\.e))[.!?](?:\s+(?=[A-Z])|\s*$)")
_OWNER_MARKER = "owner-mismatch: ok"


def _adjacent_text(children: list[Token], indexes: range) -> str:
    """Join the text run beside a code span, stopping at the next code span, link or HTML."""
    parts = []
    for index in indexes:
        child = children[index]
        if child.type not in ("text", "softbreak", "hardbreak"):
            break
        parts.append(child.content if child.type == "text" else " ")
    return "".join(parts[::-1] if indexes.step < 0 else parts)


def owner_mismatches(source: Path, tokens: list[Token], skills: Path, installed: set[str]) -> list[str]:
    offset = 0
    text = source.read_text(encoding="utf-8")
    if source.name == "SKILL.md" and text.startswith("---\n"):
        head, separator, _ = text[4:].partition("\n---\n")
        if separator:  # read_markdown drops the frontmatter, so shift reported lines back
            offset = head.count("\n") + 3
    found: list[str] = []
    for token in tokens:
        if token.type != "inline":
            continue
        children = token.children or []
        lines, line = [], (token.map or (0,))[0] + offset + 1
        for child in children:
            lines.append(line)
            # markdown-it folds newlines in code spans into spaces, so only HTML can be counted
            line += child.type in ("softbreak", "hardbreak") or child.content.count("\n") * (child.type == "html_inline")
        marked = {
            lines[i] for i, child in enumerate(children)
            if child.type == "html_inline" and _OWNER_MARKER in child.content
        }
        owners: list[tuple[str, int]] = []
        links: list[tuple[Path, int]] = []

        def flush() -> None:
            for name, owner_line in owners:
                for target, link_line in links:
                    if (
                        target.is_relative_to(skills) and target != skills
                        and target.relative_to(skills).parts[0] != name
                        and not {owner_line, link_line} & marked
                    ):
                        found.append(
                            f"{source}:{owner_line}: names `{name}` but links to {target} (line {link_line})"
                        )
            owners.clear()
            links.clear()

        for i, child in enumerate(children):
            if child.type == "text":
                if _SENTENCE_END.search(child.content):
                    flush()
            elif child.type == "code_inline" and child.content in installed:
                before = _adjacent_text(children, range(i - 1, -1, -1))
                after = _adjacent_text(children, range(i + 1, len(children)))
                if _OWNER_BEFORE.search(before) or _OWNER_AFTER.search(after):
                    owners.append((child.content, lines[i]))
            elif child.type in ("link_open", "image"):
                wrapper = Token("inline", "", 0)
                wrapper.children = [child]
                links.extend((target, lines[i]) for target, _ in local_links(source, [wrapper]))
        flush()
    return found


class MarkdownReferencesTest(unittest.TestCase):
    def test_links_and_heading_anchors_ignore_code_examples(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory).resolve() / "example.md"
            source.write_text(
                "## Café with `inline code`\n\n"
                "## Café with `inline code`\n\n"
                "[local](#caf%C3%A9-with-inline-code-1) [script][helper]\n\n"
                "[helper]: scripts/read%20data.py\n\n"
                "`[ignore](unknown.md#not-a-heading)`\n\n"
                "```markdown\n## Ignore this heading\n[ignore](unknown.md)\n```\n",
                encoding="utf-8",
            )
            tokens = read_markdown(source)
            self.assertEqual(
                heading_anchors(tokens), {"café-with-inline-code", "café-with-inline-code-1"},
            )
            self.assertEqual(
                list(local_links(source, tokens)),
                [(source, "café-with-inline-code-1"), (source.parent / "scripts/read data.py", "")],
            )

    def test_owner_prose_matches_adjacent_link(self):
        with tempfile.TemporaryDirectory() as directory:
            skills = Path(directory).resolve() / "skills"
            installed = {"implement-with-subagents", "lead-task"}
            for name in installed:
                (skills / name / "references").mkdir(parents=True)
            source = skills / "implement-with-subagents" / "SKILL.md"
            link = "[review](../lead-task/references/review.md)"

            def check(body: str) -> list[str]:
                source.write_text(f"---\nname: x\n---\n\n{body}\n", encoding="utf-8")
                return owner_mismatches(source, read_markdown(source), skills, installed)

            mismatch = f"Use the behavioral review reference in `implement-with-subagents`: {link}"
            found, = check(mismatch)
            self.assertIn("SKILL.md:5: names `implement-with-subagents` but links to ", found)
            self.assertIn("lead-task/references/review.md", found)
            self.assertEqual(check(f"Use the review reference in `lead-task`: {link}"), [])
            self.assertEqual(check(f"Use the review reference: {link}"), [])
            self.assertEqual(check(f"The `lead-task` skill's reference is {link}"), [])
            self.assertEqual(check(f"`lead-task`'s reference is {link}"), [])
            self.assertEqual(check(f"Moved from `lead-task`'s reference. See {link}"), [])
            self.assertEqual(check(f"{mismatch} <!-- owner-mismatch: ok -->"), [])
            self.assertEqual(
                check(f"```markdown\n{mismatch}\n```\n\n``{mismatch}``"), [],
            )
            for wrapped in (
                f"the reference\nin `implement-with-subagents` is {link}.",
                f"the reference in\n`implement-with-subagents` is {link}.",
                f"the `implement-with-subagents`\nskill's reference is {link}",
                f"Reference in `implement-with-subagents`: {link}",
                f"- References in `implement-with-subagents`: {link}",
            ):
                with self.subTest(wrapped=wrapped):
                    self.assertEqual(len(check(wrapped)), 1)
            for abbreviated in (
                f"Use the reference in `implement-with-subagents`, e.g. {link}.",
                f"The reference in `implement-with-subagents`, E.g. Review, is {link}.",
                f"The reference in `implement-with-subagents`, i.e. {link}.",
            ):
                with self.subTest(abbreviated=abbreviated):
                    self.assertEqual(len(check(abbreviated)), 1)
            self.assertEqual(
                check("To extend `implement-with-subagents`'s workflow, follow [lead-task](../lead-task/SKILL.md)."),
                [],
            )
            for separate in (
                f"See the reference in `implement-with-subagents`. {link} is separate.",
                f"See the reference in `implement-with-subagents`. `lead-task` has {link}.",
            ):
                with self.subTest(separate=separate):
                    self.assertEqual(check(separate), [])
            found, = check(f"Intro <!-- a\nb --> then the reference in `implement-with-subagents`: {link}")
            self.assertIn("SKILL.md:6:", found)


class PluginReferencesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.invocation = skill_invocation(ROOT)
        cls.installed = set(cls.invocation)
        cls.documents = {
            source: read_markdown(source)
            for source in sorted(SKILLS.rglob("*.md"))
        }
        cls.readme = ROOT / "README.md"
        cls.readme_tokens = read_markdown(cls.readme)
        cls.router = SKILLS / ROUTER_SKILL / "SKILL.md"
        cls.routes, = (
            table for table in _tables(_section(cls.documents[cls.router], "Common routes"))
            if [inline_text(cell) for cell in table[0]] == ["Task signal", "Start with"]
        )

    def test_links_resolve_with_only_installable_skill_directories(self):
        anchors = {source: heading_anchors(tokens) for source, tokens in self.documents.items()}
        for source, tokens in self.documents.items():
            for target, fragment in local_links(source, tokens):
                with self.subTest(source=source.relative_to(SKILLS), target=target, fragment=fragment):
                    self.assertTrue(
                        any(target.is_relative_to(SKILLS / name) for name in self.installed),
                        f"link escapes installable skill directories: {target}",
                    )
                    self.assertTrue(target.exists(), f"missing local link target: {target}")
                    if fragment and target.suffix == ".md":
                        self.assertIn(fragment, anchors[target], f"missing heading anchor #{fragment}")

    def test_owner_prose_matches_link_targets(self):
        for source, tokens in self.documents.items():
            with self.subTest(source=source.relative_to(SKILLS)):
                self.assertEqual(owner_mismatches(source, tokens, SKILLS, self.installed), [])

    def test_readme_skills_list_matches_installable_directories(self):
        section = _section(self.readme_tokens, "Skills")
        entries = []
        for index, token in enumerate(section[:-2]):
            if token.type != "list_item_open":
                continue
            item = section[index + 2]
            children = item.children or []
            if [child.type for child in children[:3]] != ["link_open", "code_inline", "link_close"]:
                continue
            name = children[1].content
            target = next(local_links(self.readme, [item]), None)
            self.assertEqual(target, (SKILLS / name / "SKILL.md", ""), f"incorrect link for {name}")
            entries.append(name)
        self.assertCountEqual(entries, self.installed, "README.md Skills list differs from skills/")

    def test_companion_skills_match_cross_skill_links(self):
        table, = (
            table for table in _tables(self.readme_tokens)
            if [inline_text(cell) for cell in table[0]] == ["Selected skill", "Companion skills"]
        )
        documented = []
        for selected, companion in table[1:]:
            names = _code_names(selected)
            self.assertTrue(names, "Companion skills row has no selected skill")
            self.assertLessEqual(names, self.installed)
            for name in names:
                dependencies = _code_names(companion)
                if inline_text(companion) == "Each links to the other":
                    self.assertEqual(len(names), 2)
                    dependencies = names - {name}
                elif inline_text(companion) == "The skill for the selected route":
                    self.assertEqual(names, {ROUTER_SKILL})
                    self.assertEqual(
                        list(local_links(self.readme, [companion])),
                        [(self.router, "common-routes")],
                    )
                    dependencies = self._route_destinations()
                self.assertTrue(dependencies, f"Companion skills row has no dependencies for {name}")
                documented.extend((name, dependency) for dependency in dependencies)
        actual = set()
        for source, tokens in self.documents.items():
            owner = source.relative_to(SKILLS).parts[0]
            for target, _ in local_links(source, tokens):
                if target.is_relative_to(SKILLS) and target != SKILLS:
                    other = target.relative_to(SKILLS).parts[0]
                    if other != owner:
                        actual.add((owner, other))
        self.assertCountEqual(documented, actual, "README.md Companion skills differ from cross-skill links")

    def _route_destinations(self) -> set[str]:
        entrypoints = {SKILLS / name / "SKILL.md" for name in self.installed}
        start_with = [cell for _, cell in self.routes[1:]]
        return {
            target.parent.name for target, _ in local_links(self.router, start_with)
            if target in entrypoints
        }

    def test_common_routes_cover_implicitly_invokable_skills(self):
        implicit = {name for name, modes in self.invocation.items() if any(modes)} - {ROUTER_SKILL}
        missing = implicit - self._route_destinations()
        for name, reason in ROUTER_OMISSIONS.items():
            self.assertTrue(isinstance(reason, str) and reason.strip(), f"missing Common routes omission reason for {name}")
        self.assertSetEqual(missing, set(ROUTER_OMISSIONS), "unapproved or stale Common routes omissions")

    def test_eval_result_tables_are_synchronized(self):
        evals_tokens = read_markdown(ROOT / "evals" / "README.md")
        main = _section(self.readme_tokens, "Evaluating skills")
        evals = _section(evals_tokens, "Results")
        correctness = ("Skill", "Baseline", "Automatic", "Restraint")
        efficiency = ("Skill", "Tokens / run", "Tool calls / run", "Turns / run", "Time / run")
        expected_headers = [correctness, efficiency, correctness, efficiency]
        result_tables = []
        for label, tokens in (("README.md", main), ("evals/README.md", evals)):
            tables = [
                table for table in _tables(tokens)
                if tuple(map(inline_text, table[0])) in (correctness, efficiency)
            ]
            self.assertEqual(
                [tuple(map(inline_text, table[0])) for table in tables],
                expected_headers,
                f"{label} result table layout changed",
            )
            results = []
            for index, table in enumerate(tables):
                rows = {inline_text(row[0]): tuple(map(inline_text, row[1:])) for row in table[1:]}
                self.assertEqual(len(rows), len(table) - 1, f"{label} duplicate skill result")
                evaluated = self.installed - {ROUTER_SKILL}
                if index % 2 == 0:
                    self.assertSetEqual(set(rows), evaluated, f"{label} correctness result skill coverage")
                else:
                    self.assertLessEqual(set(rows), evaluated, f"{label} unknown efficiency skill")
                results.append(rows)
            result_tables.append(results)
        for index, (main_results, evals_results) in enumerate(zip(*result_tables, strict=True)):
            runtime = "Codex" if index < 2 else "Claude Code"
            metric = "correctness" if index % 2 == 0 else "efficiency"
            with self.subTest(runtime=runtime, metric=metric):
                self.assertDictEqual(main_results, evals_results, "README evaluation results differ")

    def test_runtime_skills_have_no_red_green_scenario_sections(self):
        marker = re.compile(r"\b(?:RED|GREEN)\b|\b(?i:red|green)\s+(?i:scenarios?)\b")
        for name in sorted(self.installed):
            source = SKILLS / name / "SKILL.md"
            for _, _, title in headings(self.documents[source]):
                self.assertNotRegex(title, marker, f"{source}: move RED/GREEN scenarios to evals/")
