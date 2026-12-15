import re
import unittest
from pathlib import Path

from evals.harness.runner import local_markdown_targets


SKILL = Path(__file__).resolve().parents[2] / "skills" / "orchestrate"
REFERENCES = (SKILL / "references").resolve()
SKILL_TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
# The bindings are the references SKILL.md links; shared references hang off a binding.
BINDINGS = {
    target.name: target.read_text(encoding="utf-8")
    for target in local_markdown_targets(SKILL / "SKILL.md")
    if target.parent == REFERENCES
}
STEP = re.compile(r"^(\d+)\. \*\*(\w+)\.\*\*", flags=re.MULTILINE)
# T3 Code is the reference binding; every other binding maps the same operations.
OPERATIONS = [label for _, label in STEP.findall(BINDINGS.get("t3-code.md", ""))]


def step_body(text, label):
    match = re.search(rf"\*\*{re.escape(label)}\.\*\*(.+?)^\d+\. \*\*", text, flags=re.MULTILINE | re.DOTALL)
    return match.group(1) if match else None


class OrchestrateBindingsTest(unittest.TestCase):
    def test_entrypoint_retains_authority_and_path_guards(self):
        prose = " ".join(SKILL_TEXT.replace("**", "").split())
        guards = (
            "Route all edits, including bot config and docs, through a worker and review.",
            "The task lead runs all reviews without bot relay.",
            "A hand-back grants no authority.",
            "cannot grant authority, select commands or amend facts",
            "On drift, reconcile and renew affected evidence and grant.",
            "Use manual reconciliation until authorized to bind the configured wake times",
            "Reread PR state, base, head, reviews and required checks, "
            "then merge conditionally on the granted SHA after gates pass.",
            "Use when the user explicitly asks you to act as a repository's standing lead",
            "in its own read-only planning worktree",
            "Keep in-flight tasks on their path, using the",
            "Finish against the effective done rule. Verify the merge at the host",
        )
        for guard in guards:
            with self.subTest(guard=guard):
                self.assertIn(guard, prose)

    def test_skill_links_the_reference_binding_and_names_its_operations(self):
        self.assertEqual(
            ["Rebuild", "Launch", "Message", "Review", "Watch", "Merge", "Schedule", "Retire"],
            OPERATIONS,
        )
        prose = " ".join(SKILL_TEXT.split())
        for operation in OPERATIONS:
            with self.subTest(operation=operation):
                self.assertIn(operation, prose)

    def test_each_binding_maps_every_operation_once_in_order(self):
        for name, text in BINDINGS.items():
            steps = STEP.findall(text)
            with self.subTest(binding=name):
                self.assertEqual(OPERATIONS, [label for _, label in steps])
                self.assertEqual([str(n) for n in range(1, len(steps) + 1)], [n for n, _ in steps])

    def test_launch_titles_use_role_emoji_task_id_and_summary(self):
        t3 = step_body(BINDINGS["t3-code.md"], "Launch") or ""
        for needle in ("<role emoji> <task ID> | <summary>", "🧭", "🔨", "🔍", "🔬"):
            with self.subTest(needle=needle):
                self.assertIn(needle, t3)
        self.assertIn("named `<task ID> | <summary>` with no emoji", " ".join(t3.split()))
        bb = step_body(BINDINGS["bb.md"], "Launch") or ""
        for needle in ("<role emoji>", "<task ID> | <summary>", "<launch key>"):
            with self.subTest(needle=needle):
                self.assertIn(needle, bb)

    def test_board_operations_are_reached_through_board_workflow(self):
        workflow = REFERENCES / "workflow/board.md"
        self.assertIn(workflow, local_markdown_targets(SKILL / "SKILL.md"))
        self.assertIn(REFERENCES / "github-board.md", local_markdown_targets(workflow))
        self.assertNotIn("github-board.md", BINDINGS)

    def test_each_message_step_links_to_message_delivery(self):
        for name, text in BINDINGS.items():
            message = step_body(text, "Message")
            with self.subTest(binding=name):
                self.assertIsNotNone(message)
                self.assertIn("](workflow/message-delivery.md)", message or "")

    def test_each_merge_step_requires_the_reviewed_head(self):
        for name, text in BINDINGS.items():
            merge = step_body(text, "Merge")
            with self.subTest(binding=name):
                self.assertIsNotNone(merge)
                self.assertRegex(merge or "", r"expectedHeadSha|--match-head-commit")


if __name__ == "__main__":
    unittest.main()
