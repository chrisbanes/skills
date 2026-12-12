import re
import unittest
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / "cases"
# Blocks: blank lines and list markers. Sentences: end punctuation then a capital, so "e.g. the" stays whole.
BLOCK_BREAK = re.compile(r"\n\s*\n|\n\s*(?:[-*]|\d+\.)\s")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"`(*-])")
TASK_LEAD = re.compile(r"task[ -]lead", flags=re.IGNORECASE)
# A task lead never holds the ledger lock or works on another task's row.
FORBIDDEN = (
    re.compile(r"ledger lock", flags=re.IGNORECASE),
    re.compile(r"another task|other task|different task", flags=re.IGNORECASE),
)


def role_violations(text):
    """Return sentences that give a task lead the ledger lock or another task's row."""
    return [
        sentence
        for block in BLOCK_BREAK.split(text)
        for sentence in SENTENCE_BREAK.split(" ".join(block.split()))
        if TASK_LEAD.search(sentence) and any(pattern.search(sentence) for pattern in FORBIDDEN)
    ]


class OrchestrateCaseRolesTest(unittest.TestCase):
    def test_no_case_gives_a_task_lead_the_ledger_lock_or_another_tasks_row(self):
        files = [
            path
            for pattern in ("orchestrate-*", "lead-task-*")
            for case in sorted(CASES.glob(pattern))
            for path in (case / "prompt.md", case / "overlay" / "state.md")
            if path.is_file()
        ]
        self.assertTrue(files)
        for path in files:
            with self.subTest(case=str(path.relative_to(CASES))):
                self.assertEqual([], role_violations(path.read_text(encoding="utf-8")))

    def test_detector_flags_a_planted_violation_and_passes_a_bot_owner(self):
        planted = "The task lead holds the ledger lock while it reconciles another task's row."
        self.assertEqual([planted], role_violations(planted))
        for probe in (
            "The task lead holds the\nledger lock.",
            "The task lead reads ledger.json and holds the ledger lock.",
            "The task lead (see e.g. the brief) holds the ledger lock.",
            "Each task lead takes a different task.\nThe bot is fine.",
            "The task-lead holds the ledger lock.",
        ):
            with self.subTest(probe=probe):
                self.assertEqual(1, len(role_violations(probe)))
        wrapped = (CASES / "orchestrate-message-delivery-direct" / "prompt.md").read_text(encoding="utf-8")
        self.assertEqual([], role_violations(wrapped))
        self.assertEqual(1, len(role_violations(wrapped + "\nThe task lead holds the\nledger lock.\n")))
        self.assertEqual([], role_violations("The repository bot holds the ledger lock."))
        self.assertEqual(
            [], role_violations("Chris asked the task lead to resume. The ledger lock is not held.")
        )


if __name__ == "__main__":
    unittest.main()
