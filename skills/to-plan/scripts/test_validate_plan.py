"""Unit tests for skills/to-plan/scripts/validate_plan.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("validate_plan.py")
SHA = "a" * 40
UUID4 = "12345678-1234-4123-8123-123456789abc"


VALID_FULL_CONVERSATION = f"""<!-- to-plan:conversation-plan:v1 id={UUID4} -->

# Add widget export

**Planned against:** `main` at `{SHA}`
**Local state:** Clean

## Approved source contract

Export widget data as JSON.

## Implementation slices

### 1. Add serializer

**Task ID:** `T1`
**Depends on:** `none`
**Files and symbols:** `src/widget.py` — `serialize_widget`
**Validate:** From repo root, run `pytest tests/test_widget.py`; expect pass.

### 2. Wire CLI command

**Task ID:** `T2`
**Depends on:** `T1`
**Files and symbols:** `src/cli.py` — `export_cmd`
**Validate:** From repo root, run `pytest tests/test_cli.py`; expect pass.

## Acceptance coverage

| Acceptance criterion | Slice | Verification |
| --- | ---: | --- |
| Exports JSON | 2 | `pytest tests/test_cli.py` |
"""


VALID_COMPACT_CONVERSATION = f"""<!-- to-plan:conversation-plan:v1 id={UUID4} -->

# Fix typo in help text

**Planned against:** `main` at `{SHA}`
**Local state:** Clean

Edit `src/cli.py` line 12 and run `pytest tests/test_cli.py`.
"""


VALID_TRACKER = f"""<!-- to-plan:implementation-plan:v2 -->

**Revision:** 1
**Supersedes:** none
**Replan report:** none

## Implementation plan

**Issue:** https://github.com/org/repo/issues/42
**Planned against:** `main` at `{SHA}`
**Publication mode:** Reviewed
**Local state:** Clean

### Implementation slices

#### 1. Add parser

**Task ID:** `T1`
**Depends on:** `none`
**Files and symbols:** `src/parser.py` — `parse`
**Validate:** From repo root, run `pytest tests/test_parser.py`; expect pass.

### Acceptance coverage

| Acceptance criterion | Slice | Verification |
| --- | ---: | --- |
| Parses payload | 1 | `pytest tests/test_parser.py` |
"""


def run_validator(text: str, *extra_args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *extra_args],
        input=text,
        capture_output=True,
        text=True,
    )
    return proc.returncode, json.loads(proc.stdout)


class ValidatePlanTest(unittest.TestCase):
    def test_valid_full_conversation_plan_passes_and_computes_order(self):
        code, data = run_validator(VALID_FULL_CONVERSATION)
        self.assertEqual(0, code)
        self.assertTrue(data["ok"])
        self.assertEqual("conversation", data["mode"])
        self.assertEqual("full", data["format"])
        self.assertEqual(["T1", "T2"], data["tasks"])
        self.assertEqual(["T1"], data["ready"])
        self.assertEqual(["T1", "T2"], data["order"])

    def test_valid_compact_conversation_plan_passes(self):
        code, data = run_validator(VALID_COMPACT_CONVERSATION)
        self.assertEqual(0, code)
        self.assertTrue(data["ok"])
        self.assertEqual("compact", data["format"])

    def test_valid_tracker_plan_passes_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.md"
            path.write_text(VALID_TRACKER, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), str(path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, proc.returncode)
            data = json.loads(proc.stdout)
            self.assertEqual("tracker", data["mode"])
            self.assertEqual(["T1"], data["order"])

    def test_rejects_bad_marker_and_short_sha(self):
        bad = VALID_COMPACT_CONVERSATION.replace(UUID4, "not-a-uuid").replace(SHA, "deadbeef")
        code, data = run_validator(bad)
        self.assertEqual(1, code)
        self.assertFalse(data["ok"])
        self.assertTrue(any("marker" in err for err in data["errors"]))
        self.assertTrue(any("Planned against" in err for err in data["errors"]))

    def test_rejects_reserved_none_id_duplicate_id_and_dangling_dep(self):
        bad = VALID_FULL_CONVERSATION.replace("**Task ID:** `T1`", "**Task ID:** `none`")
        code, data = run_validator(bad)
        self.assertEqual(1, code)
        self.assertTrue(any("reserved Task ID `none`" in err for err in data["errors"]))
        self.assertTrue(any("undeclared Task ID `T1`" in err for err in data["errors"]))

        dup = VALID_FULL_CONVERSATION.replace("**Task ID:** `T2`", "**Task ID:** `T1`")
        code, data = run_validator(dup)
        self.assertEqual(1, code)
        self.assertTrue(any("duplicate Task ID `T1`" in err for err in data["errors"]))

    def test_rejects_dependency_cycle(self):
        cyclic = VALID_FULL_CONVERSATION.replace("**Depends on:** `none`", "**Depends on:** `T2`")
        code, data = run_validator(cyclic)
        self.assertEqual(1, code)
        self.assertTrue(any("cycle" in err for err in data["errors"]))

    def test_rejects_missing_acceptance_coverage_and_slice_fields(self):
        missing_validate = VALID_FULL_CONVERSATION.replace(
            "**Validate:** From repo root, run `pytest tests/test_widget.py`; expect pass.\n",
            "",
        )
        code, data = run_validator(missing_validate)
        self.assertEqual(1, code)
        self.assertTrue(any("missing `**Validate:**`" in err for err in data["errors"]))

        missing_table = VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
        code, data = run_validator(missing_table)
        self.assertEqual(1, code)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

    def test_handles_case_variant_slices_heading_and_rejects_stray_tasks(self):
        cased = VALID_FULL_CONVERSATION.replace(
            "## Implementation slices", "## Implementation Slices"
        ).replace("**Depends on:** `none`", "**Depends on:** `T2`")
        code, data = run_validator(cased)
        self.assertEqual(1, code)
        self.assertEqual("full", data["format"])
        self.assertTrue(any("cycle" in err for err in data["errors"]))

        renamed = VALID_FULL_CONVERSATION.replace("## Implementation slices", "## Work items")
        code, data = run_validator(renamed)
        self.assertEqual(1, code)
        self.assertTrue(any("Task ID" in err for err in data["errors"]))

    def test_parses_multiline_dependencies_unnumbered_subheadings_and_dash_criteria(self):
        wrapped_dep = VALID_FULL_CONVERSATION.replace(
            "**Depends on:** `T1`", "**Depends on:** `T1`,\n  `T9`"
        )
        code, data = run_validator(wrapped_dep)
        self.assertEqual(1, code)
        self.assertTrue(any("undeclared Task ID `T9`" in err for err in data["errors"]))

        with_sub = VALID_FULL_CONVERSATION.replace(
            "### 2. Wire CLI command",
            "### Context for remaining slices\n\nShared notes.\n\n### 2. Wire CLI command",
        )
        code, data = run_validator(with_sub)
        self.assertEqual(0, code, data)
        self.assertEqual(["T1", "T2"], data["tasks"])

        dash_criterion = VALID_FULL_CONVERSATION.replace("Exports JSON", "--json exports JSON")
        code, data = run_validator(dash_criterion)
        self.assertEqual(0, code, data)

    def test_accepts_sha256_planned_against_hash(self):
        sha256 = "b" * 64
        plan = VALID_COMPACT_CONVERSATION.replace(SHA, sha256)
        code, data = run_validator(plan)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

    def test_acceptance_coverage_ignores_fenced_tables_and_headings(self):
        fenced_only = (
            VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
            + "## Acceptance coverage\n\n"
            + "```markdown\n"
            + "| Acceptance criterion | Slice | Verification |\n"
            + "| --- | ---: | --- |\n"
            + "| Example only | 1 | `pytest` |\n"
            + "```\n"
        )
        code, data = run_validator(fenced_only)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        fenced_heading_before_table = (
            VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
            + "## Acceptance coverage\n\n"
            + "```markdown\n"
            + "## Example heading inside fence\n"
            + "```\n\n"
            + "| Acceptance criterion | Slice | Verification |\n"
            + "| --- | ---: | --- |\n"
            + "| Exports JSON | 2 | `pytest tests/test_cli.py` |\n"
        )
        code, data = run_validator(fenced_heading_before_table)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

    def test_fences_handle_tildes_and_nested_longer_backtick_fences(self):
        # Tilde fence containing only an example table must not satisfy coverage.
        tilde_only = (
            VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
            + "## Acceptance coverage\n\n"
            + "~~~markdown\n"
            + "| Acceptance criterion | Slice | Verification |\n"
            + "| --- | ---: | --- |\n"
            + "| Example only | 1 | `pytest` |\n"
            + "~~~\n"
        )
        code, data = run_validator(tilde_only)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Valid plan: 4-backtick fence containing a 3-backtick line before the real table.
        nested_before_real = (
            VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
            + "## Acceptance coverage\n\n"
            + "````markdown\n"
            + "```text\n"
            + "example snippet\n"
            + "````\n\n"
            + "| Acceptance criterion | Slice | Verification |\n"
            + "| --- | ---: | --- |\n"
            + "| Exports JSON | 2 | `pytest tests/test_cli.py` |\n"
        )
        code, data = run_validator(nested_before_real)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

        # Invalid plan: 4-backtick fence containing a 3-backtick line, no real coverage table,
        # followed by a fenced table in a later section.
        nested_then_later_fenced_table = (
            VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
            + "## Acceptance coverage\n\n"
            + "````markdown\n"
            + "```text\n"
            + "example snippet\n"
            + "````\n\n"
            + "## Notes\n\n"
            + "```markdown\n"
            + "| Not coverage | Slice | Verification |\n"
            + "| --- | ---: | --- |\n"
            + "| Fake row | 1 | `pytest` |\n"
            + "```\n"
        )
        code, data = run_validator(nested_then_later_fenced_table)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Shared helper consistency: tilde fence in slices section ignores fake Task IDs.
        tilde_in_slices = VALID_FULL_CONVERSATION.replace(
            "**Validate:** From repo root, run `pytest tests/test_widget.py`; expect pass.",
            "**Validate:** From repo root, run `pytest tests/test_widget.py`; expect pass.\n\n"
            "~~~markdown\n"
            "**Task ID:** `none`\n"
            "~~~",
        )
        code, data = run_validator(tilde_in_slices)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

    def test_valid_plan_with_list_line_fences_before_or_inside_coverage(self):
        cases = [
            ("bullet backtick", "- ```markdown\n  ## Fake heading\n  ```"),
            ("bullet tilde", "* ~~~markdown\n  ## Fake heading\n  ~~~"),
            ("numbered backtick", "1. ```markdown\n   ## Fake heading\n   ```"),
            ("numbered paren tilde", "2) ~~~markdown\n   ## Fake heading\n   ~~~"),
            (
                "nested indented bullet",
                "- outer\n  - ```markdown\n    ## Fake heading\n    ```",
            ),
            (
                "nested same-line markers",
                "- 1. ~~~markdown\n     ## Fake heading\n     ~~~",
            ),
            (
                "longer list-line backtick fence",
                "- ````markdown\n  ```text\n  ## Fake heading\n  ```\n  ````",
            ),
        ]
        prefix, coverage = VALID_FULL_CONVERSATION.split("## Acceptance coverage")
        for label, snippet in cases:
            with self.subTest(position="before_coverage", case=label):
                plan = f"{prefix}{snippet}\n\n## Acceptance coverage{coverage}"
                code, data = run_validator(plan)
                self.assertEqual(0, code, data)
                self.assertTrue(data["ok"])

            with self.subTest(position="inside_coverage", case=label):
                plan = f"{prefix}## Acceptance coverage\n\n{snippet}\n{coverage}"
                code, data = run_validator(plan)
                self.assertEqual(0, code, data)
                self.assertTrue(data["ok"])

    def test_rejects_coverage_table_only_inside_list_line_fence(self):
        prefix = VALID_FULL_CONVERSATION.split("## Acceptance coverage")[0]
        cases = [
            (
                "bullet backtick",
                "- ```markdown\n"
                "  | Acceptance criterion | Slice | Verification |\n"
                "  | --- | ---: | --- |\n"
                "  | Example only | 1 | `pytest` |\n"
                "  ```\n",
            ),
            (
                "numbered tilde",
                "1. ~~~markdown\n"
                "   | Acceptance criterion | Slice | Verification |\n"
                "   | --- | ---: | --- |\n"
                "   | Example only | 1 | `pytest` |\n"
                "   ~~~\n",
            ),
            (
                "nested indented list",
                "- outer\n"
                "  - ```markdown\n"
                "    | Acceptance criterion | Slice | Verification |\n"
                "    | --- | ---: | --- |\n"
                "    | Example only | 1 | `pytest` |\n"
                "    ```\n",
            ),
            (
                "nested same-line markers",
                "- 1. ~~~markdown\n"
                "     | Acceptance criterion | Slice | Verification |\n"
                "     | --- | ---: | --- |\n"
                "     | Example only | 1 | `pytest` |\n"
                "     ~~~\n",
            ),
            (
                "longer list-line fence",
                "- ````markdown\n"
                "  ```text\n"
                "  | Acceptance criterion | Slice | Verification |\n"
                "  | --- | ---: | --- |\n"
                "  | Example only | 1 | `pytest` |\n"
                "  ```\n"
                "  ````\n",
            ),
        ]
        for label, snippet in cases:
            with self.subTest(case=label):
                plan = f"{prefix}## Acceptance coverage\n\n{snippet}"
                code, data = run_validator(plan)
                self.assertEqual(1, code, data)
                self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

    def test_unclosed_list_line_fence_ends_when_list_item_ends(self):
        prefix, coverage = VALID_FULL_CONVERSATION.split("## Acceptance coverage")

        # Unclosed list-line fence before Acceptance coverage ends at the heading.
        before_heading = (
            f"{prefix}"
            "- ```markdown\n"
            "  unclosed snippet\n\n"
            f"## Acceptance coverage{coverage}"
        )
        code, data = run_validator(before_heading)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

        # Unclosed list-line fence inside Acceptance coverage ends when real table starts at col 0.
        before_real_table = (
            f"{prefix}## Acceptance coverage\n\n"
            "- ```markdown\n"
            "  | Fake | Slice | Verification |\n"
            "  | --- | --- | --- |\n"
            "  | Ignored | 1 | `pytest` |\n"
            f"{coverage}"
        )
        code, data = run_validator(before_real_table)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

        # Unclosed nested list-line fence ends at sibling item, which can open its own fence.
        sibling_fences = (
            f"{prefix}## Acceptance coverage\n\n"
            "- outer\n"
            "  - ```markdown\n"
            "    unclosed in first nested item\n"
            "  - ```markdown\n"
            "    | Acceptance criterion | Slice | Verification |\n"
            "    | --- | ---: | --- |\n"
            "    | Still fenced | 1 | `pytest` |\n"
            "    ```\n"
        )
        code, data = run_validator(sibling_fences)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Over-indented closing fence inside a list-line fence does not close it early.
        over_indented_closer = (
            f"{prefix}## Acceptance coverage\n\n"
            "- ```markdown\n"
            "      ```\n"
            "  | Acceptance criterion | Slice | Verification |\n"
            "  | --- | ---: | --- |\n"
            "  | Still inside fence | 1 | `pytest` |\n"
            "  ```\n"
        )
        code, data = run_validator(over_indented_closer)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Inline triple-backtick code span on a list line does not open a fence.
        inline_code_span = (
            f"{prefix}## Acceptance coverage\n\n"
            "- ```foo```\n"
            "  | Acceptance criterion | Slice | Verification |\n"
            "  | --- | ---: | --- |\n"
            "  | Exports JSON | 2 | `pytest tests/test_cli.py` |\n"
        )
        code, data = run_validator(inline_code_span)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

    def test_base_parity_for_non_list_line_fences_and_ascii_digits(self):
        prefix, coverage = VALID_FULL_CONVERSATION.split("## Acceptance coverage")

        # Top-level fence indented 1-3 spaces keeps existing behavior with less-indented content.
        top_level_indented_hides_table = (
            f"{prefix}## Acceptance coverage\n\n"
            "  ```markdown\n"
            "| Acceptance criterion | Slice | Verification |\n"
            "| --- | ---: | --- |\n"
            "| Fake inside indented top-level fence | 1 | `pytest` |\n"
            "  ```\n"
        )
        code, data = run_validator(top_level_indented_hides_table)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Ordered list markers are ASCII [0-9] only (Unicode digits do not open a list-line fence).
        unicode_digit_not_list = (
            f"{prefix}## Acceptance coverage\n\n"
            "\u0661. ```markdown\n"
            "   | Acceptance criterion | Slice | Verification |\n"
            "   | --- | ---: | --- |\n"
            "   | Exports JSON | 2 | `pytest tests/test_cli.py` |\n"
        )
        code, data = run_validator(unicode_digit_not_list)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

        # Base parity: indented fence under a numbered item with column-0 heredoc lines validates.
        heredoc_in_indented_fence = (
            f"{prefix}"
            "1. Seed the config:\n\n"
            "   ```sh\n"
            "   cat <<'EOF' > config.txt\n"
            "## Fake heading at column 0\n"
            "EOF\n"
            "   ```\n\n"
            f"## Acceptance coverage{coverage}"
        )
        code, data = run_validator(heredoc_in_indented_fence)
        self.assertEqual(0, code, data)
        self.assertTrue(data["ok"])

        # Base parity: indented fence under a bullet around a column-0 table still rejects.
        bullet_then_indented_fence_col0_table = (
            f"{prefix}## Acceptance coverage\n\n"
            "- Example:\n\n"
            "  ```markdown\n"
            "| Acceptance criterion | Slice | Verification |\n"
            "| --- | ---: | --- |\n"
            "| Fake table at column 0 | 1 | `pytest` |\n"
            "  ```\n"
        )
        code, data = run_validator(bullet_then_indented_fence_col0_table)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))

        # Base parity: bare bullet, blank line, then indented fence holding the only table rejects.
        bare_bullet_then_indented_fence = (
            f"{prefix}## Acceptance coverage\n\n"
            "-\n\n"
            "  ```markdown\n"
            "  | Acceptance criterion | Slice | Verification |\n"
            "  | --- | ---: | --- |\n"
            "  | Fake table after bare bullet | 1 | `pytest` |\n"
            "  ```\n"
        )
        code, data = run_validator(bare_bullet_then_indented_fence)
        self.assertEqual(1, code, data)
        self.assertTrue(any("Acceptance coverage" in err for err in data["errors"]))


if __name__ == "__main__":
    unittest.main()
