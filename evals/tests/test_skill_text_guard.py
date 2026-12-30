import re
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OWNER = re.compile(r"\bChris(?:'s|’s)?\b")
MODEL = re.compile(
    r"\b(?:fable|astra|opus|sonnet|haiku|gemini-[\w.-]+|gpt-[\w.-]+)\b",
    flags=re.IGNORECASE,
)


def violations(text, pattern):
    """Return (line number, line) pairs where the pattern matches."""
    return [
        (n, line) for n, line in enumerate(text.splitlines(), 1) if pattern.search(line)
    ]


def tracked_files():
    out = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "skills"],
        cwd=ROOT,
        text=True,
    )
    return [
        path for name in out.split("\0") if name and (path := ROOT / name).is_file()
    ]


def scan(root, paths, pattern, exclude):
    found = []
    for path in sorted(paths):
        rel = path.relative_to(root / "skills")
        if rel.parts[0] in exclude:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found += [
            f"skills/{rel}:{n}: {line.strip()}" for n, line in violations(text, pattern)
        ]
    return found


class SkillTextGuardTest(unittest.TestCase):
    def test_no_owner_name_in_shipped_skill_text(self):
        self.assertEqual([], scan(ROOT, tracked_files(), OWNER, {"grounded-writing"}))

    def test_no_model_names_outside_delegation(self):
        self.assertEqual([], scan(ROOT, tracked_files(), MODEL, {"delegation"}))

    def test_owner_detector_flags_planted_names(self):
        for planted in (
            "Ask Chris here.",
            "Chris's grant",
            "Chris’s grant",
            "a `Chris` hint",
        ):
            with self.subTest(planted=planted):
                self.assertEqual([(1, planted)], violations(planted, OWNER))
        self.assertEqual([(2, "Chris")], violations("ok\nChris", OWNER))
        self.assertEqual([], violations("Christopher the user", OWNER))

    def test_model_detector_flags_planted_names_and_spares_runtimes(self):
        for planted in (
            "use Fable",
            "gpt-6.2-astra",
            "claude-opus-5-5",
            "Sonnet 5.5",
            "haiku",
            "gemini-4-neon",
        ):
            with self.subTest(planted=planted):
                self.assertTrue(violations(planted, MODEL))
        for probe in (
            "Claude Code and Codex",
            "Antigravity",
            "Gemini CLI",
            "Claude",
            "the user's model",
        ):
            with self.subTest(probe=probe):
                self.assertEqual([], violations(probe, MODEL))

    def test_scan_reports_path_and_line_and_honours_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "skills/x/SKILL.md": "fine\nAsk Chris.\nuse opus\n",
                "skills/delegation/a.md": "Chris opus\n",
                "skills/grounded-writing/a.md": "Chris opus\n",
            }
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            paths = [root / name for name in files]
            self.assertEqual(
                [
                    "skills/delegation/a.md:1: Chris opus",
                    "skills/x/SKILL.md:2: Ask Chris.",
                ],
                scan(root, paths, OWNER, {"grounded-writing"}),
            )
            self.assertEqual(
                [
                    "skills/grounded-writing/a.md:1: Chris opus",
                    "skills/x/SKILL.md:3: use opus",
                ],
                scan(root, paths, MODEL, {"delegation"}),
            )


if __name__ == "__main__":
    unittest.main()
