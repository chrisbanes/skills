"""Unit tests for skills/orchestrate/scripts/checkout_backup.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("checkout_backup.py")


def _git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    return proc.stdout.strip()


def _run_script(*args: str) -> tuple[int, dict]:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, json.loads(proc.stdout)


def _init_repo(repo: Path) -> str:
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.com")
    (repo / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
    (repo / "app.txt").write_text("line1\n", encoding="utf-8")
    _git(repo, "add", ".gitignore", "app.txt")
    _git(repo, "commit", "-q", "-m", "initial")
    return _git(repo, "rev-parse", "HEAD")


class CheckoutBackupTest(unittest.TestCase):
    def test_backup_and_idempotent_restore_of_ignored_untracked_and_patches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            head = _init_repo(repo)

            # Create ignored scratch draft, untracked report, and tracked edit.
            draft = repo / ".scratch/to-plan/42.md"
            draft.parent.mkdir(parents=True)
            draft.write_text("plan draft\n", encoding="utf-8")
            (repo / "notes.md").write_text("investigation\n", encoding="utf-8")
            (repo / "app.txt").write_text("line1\nline2\n", encoding="utf-8")

            code, data = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, data)
            self.assertTrue(data["ok"])
            self.assertEqual(head, data["head"])
            self.assertIn(".scratch/to-plan/42.md", data["copied"])
            self.assertIn("notes.md", data["copied"])
            self.assertIn("head", data["patches"])

            # Clean the repo and restore into it.
            _git(repo, "checkout", "--", "app.txt")
            draft.unlink()
            (repo / "notes.md").unlink()

            code, r1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, r1)
            self.assertEqual("applied", r1["patches"]["head"])
            self.assertEqual("plan draft\n", draft.read_text(encoding="utf-8"))
            self.assertEqual("investigation\n", (repo / "notes.md").read_text(encoding="utf-8"))
            self.assertEqual("line1\nline2\n", (repo / "app.txt").read_text(encoding="utf-8"))

            # Running restore a second time is idempotent.
            code, r2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, r2)
            self.assertEqual("already_applied", r2["patches"]["head"])

    def test_restore_refuses_patch_on_head_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "app.txt").write_text("line1\nchanged\n", encoding="utf-8")

            code, _ = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code)

            _git(repo, "checkout", "--", "app.txt")
            (repo / "other.txt").write_text("new\n", encoding="utf-8")
            _git(repo, "add", "other.txt")
            _git(repo, "commit", "-q", "-m", "advance head")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code)
            self.assertFalse(res["ok"])
            self.assertTrue(res["patches"]["head"].startswith("head_mismatch:"))

    def test_rejects_destination_inside_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            _init_repo(repo)
            code, data = _run_script("backup", "--repo", str(repo), "--dest", str(repo / "out"))
            self.assertEqual(1, code)
            self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main()
