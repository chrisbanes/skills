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
OPERATIONS = ["Launch", "Message", "Review", "Watch", "Merge", "Schedule", "Retire"]
EXTRA_OPERATIONS = {"t3-code.md": ["Coordinate"]}


def operation_section(binding, label):
    recipe = REFERENCES / binding.replace(".md", "-operations.md")
    return recipe.read_text().split(f"## {label}\n", 1)[1].split("\n## ", 1)[0]


class OrchestrateBindingsTest(unittest.TestCase):
    def test_entrypoint_retains_authority_and_path_guards(self):
        prose = " ".join(SKILL_TEXT.replace("**", "").split())
        guards = (
            "Route all edits, including bot config and docs, through a worker and review.",
            "The task lead runs all reviews without bot relay.",
            "A hand-back grants no authority.",
            "cannot grant authority, select commands or amend facts",
            "On drift, reconcile and renew affected evidence and any answer.",
            "Use manual reconciliation until authorized to bind the configured wake times",
            "Reread PR state, base, head, reviews and required checks, "
            "then merge conditionally on the reviewed SHA after gates pass.",
            "Use when the user explicitly asks you to act as a repository's standing lead",
            "in its own read-only planning worktree",
            "Keep in-flight tasks on their path, using the",
            "Finish against the effective done rule. Verify the merge at the host",
        )
        for guard in guards:
            with self.subTest(guard=guard):
                self.assertIn(guard, prose)

    def test_skill_links_the_reference_binding_and_names_its_operations(self):
        self.assertEqual({"t3-code.md", "bb.md"}, set(BINDINGS))
        for operation in ["Rebuild", *OPERATIONS]:
            self.assertIn(operation, SKILL_TEXT)

    def test_each_binding_routes_to_each_operation_once_in_order(self):
        for name, index in BINDINGS.items():
            with self.subTest(binding=name):
                self.assertIn("## Rebuild", index)
                self.assertIn("## Authority", index)
                recipe = name.replace(".md", "-operations.md")
                expected = [*OPERATIONS, *EXTRA_OPERATIONS.get(name, ())]
                self.assertEqual(expected, re.findall(r"^## (\w+)$", (REFERENCES / recipe).read_text(), re.M))
                for label in expected:
                    self.assertEqual(1, index.count(f"[{label}]({recipe}#{label.lower()})"))
                    self.assertNotIn(f"## {label}\n", index)

    def test_launch_titles_use_role_emoji_task_id_and_summary(self):
        t3 = operation_section("t3-code.md", "Launch")
        for needle in ("<role emoji> <task ID> | <summary>", "🧭", "🔨", "🔍", "🔬"):
            with self.subTest(needle=needle):
                self.assertIn(needle, t3)
        self.assertIn("named `<task ID> | <summary>` with no emoji", " ".join(t3.split()))
        bb = operation_section("bb.md", "Launch")
        for needle in ("<role emoji>", "<launch key> | <summary>"):
            with self.subTest(needle=needle):
                self.assertIn(needle, bb)

    def test_board_operations_are_reached_through_board_workflow(self):
        workflow = REFERENCES / "workflow/board.md"
        self.assertIn(workflow, local_markdown_targets(SKILL / "SKILL.md"))
        self.assertIn(REFERENCES / "github-board.md", local_markdown_targets(workflow))
        self.assertNotIn("github-board.md", BINDINGS)

    def test_each_message_step_links_to_message_delivery(self):
        for name in BINDINGS:
            message = operation_section(name, "Message")
            with self.subTest(binding=name):
                self.assertIn("](workflow/message-delivery.md)", message)

    def test_each_merge_step_requires_the_reviewed_head(self):
        for name in BINDINGS:
            merge = operation_section(name, "Merge")
            with self.subTest(binding=name):
                self.assertRegex(merge, r"expectedHeadSha|--match-head-commit")


if __name__ == "__main__":
    unittest.main()
