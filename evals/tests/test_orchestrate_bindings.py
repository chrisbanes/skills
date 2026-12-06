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


class OrchestrateBindingsTest(unittest.TestCase):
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

    def test_each_merge_step_requires_the_reviewed_head(self):
        for name, text in BINDINGS.items():
            merge = re.search(r"\*\*Merge\.\*\*(.+?)^\d+\. \*\*", text, flags=re.MULTILINE | re.DOTALL)
            with self.subTest(binding=name):
                self.assertIsNotNone(merge)
                self.assertRegex(merge.group(1), r"expectedHeadSha|--match-head-commit")


if __name__ == "__main__":
    unittest.main()
