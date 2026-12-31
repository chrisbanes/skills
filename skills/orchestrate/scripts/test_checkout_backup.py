"""Unit tests for skills/orchestrate/scripts/checkout_backup.py."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("checkout_backup.py")
GIT_ENV_STRIP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
)


def _clean_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_STRIP}
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    if extra:
        env.update(extra)
    return env


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
        env=_clean_env(),
    )
    return proc.stdout.strip()


def _run_script(*args: str, env_extra: dict[str, str] | None = None) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=_clean_env(env_extra),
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

            # Include root manifest.json and head.patch to ensure no collision with metadata.
            draft = repo / ".scratch/to-plan/42.md"
            draft.parent.mkdir(parents=True)
            draft.write_text("plan draft\n", encoding="utf-8")
            (repo / "manifest.json").write_text('{"app": true}\n', encoding="utf-8")
            (repo / "head.patch").write_text("user patch file\n", encoding="utf-8")
            (repo / "app.txt").write_text("line1\nline2\n", encoding="utf-8")

            code, data = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, data)
            self.assertTrue(data["ok"])
            self.assertEqual(head, data["head"])
            self.assertIn(".scratch/to-plan/42.md", data["copied"])
            self.assertIn("manifest.json", data["copied"])
            self.assertIn("head.patch", data["copied"])
            self.assertIn("head", data["patches"])

            # Clean the repo and restore into it.
            _git(repo, "checkout", "--", "app.txt")
            draft.unlink()
            (repo / "manifest.json").unlink()
            (repo / "head.patch").unlink()

            code, r1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, r1)
            self.assertEqual("applied", r1["patches"]["head"])
            self.assertEqual("plan draft\n", draft.read_text(encoding="utf-8"))
            self.assertEqual('{"app": true}\n', (repo / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("user patch file\n", (repo / "head.patch").read_text(encoding="utf-8"))
            self.assertEqual("line1\nline2\n", (repo / "app.txt").read_text(encoding="utf-8"))

            # Running restore a second time is idempotent and skips identical files.
            code, r2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, r2)
            self.assertEqual("already_applied", r2["patches"]["head"])
            self.assertEqual([], r2["restored_files"])
            self.assertIn("manifest.json", r2["skipped_files"])

    def test_empty_backup_writes_manifest_and_restores_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertTrue((dest / "manifest.json").is_file())
            self.assertEqual([], bak["copied"])
            self.assertEqual({}, bak["patches"])

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertTrue(res["ok"])

    def test_restore_does_not_overwrite_newer_edits_and_fails_on_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)

            draft = repo / ".scratch/to-plan/42.md"
            draft.parent.mkdir(parents=True)
            draft.write_text("old draft\n", encoding="utf-8")

            code, _ = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code)

            draft.write_text("newer edited draft\n", encoding="utf-8")
            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertIn(".scratch/to-plan/42.md", res["file_conflicts"])
            self.assertEqual("newer edited draft\n", draft.read_text(encoding="utf-8"))

    def test_restore_refuses_patch_and_files_on_head_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "app.txt").write_text("line1\nchanged\n", encoding="utf-8")
            (repo / "notes.md").write_text("saved notes\n", encoding="utf-8")

            code, _ = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code)

            _git(repo, "checkout", "--", "app.txt")
            (repo / "notes.md").unlink()
            (repo / "other.txt").write_text("new\n", encoding="utf-8")
            _git(repo, "add", "other.txt")
            _git(repo, "commit", "-q", "-m", "advance head")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code)
            self.assertFalse(res["ok"])
            self.assertTrue(res["patches"]["head"].startswith("head_mismatch:"))
            self.assertFalse((repo / "notes.md").exists())

    def test_preserves_symlinks_color_independence_and_mode_only_patches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)

            # Force hostile diff settings (color, noprefix, mnemonicPrefix, textconv)
            # to verify patch generation preserves raw bytes and standard a/ b/ paths.
            _git(repo, "config", "color.ui", "always")
            _git(repo, "config", "diff.noprefix", "true")
            _git(repo, "config", "diff.mnemonicPrefix", "true")
            _git(repo, "config", "diff.upper.textconv", "tr a-z A-Z")
            (repo / ".gitattributes").write_text("*.txt diff=upper\n", encoding="utf-8")
            (repo / "dir").mkdir()
            (repo / "dir/app.txt").write_text("base\n", encoding="utf-8")
            _git(repo, "add", ".gitattributes", "dir/app.txt")
            _git(repo, "commit", "-q", "-m", "add attrs and nested file")

            # Case-only edit (would vanish under uppercase textconv) + nested edit
            # (would apply to root app.txt under diff.noprefix) + mode-only edit + symlinks.
            (repo / "dir/app.txt").write_text("BASE\n", encoding="utf-8")
            os.chmod(repo / "app.txt", 0o755)
            os.symlink("app.txt", repo / "live-link")
            os.symlink("does-not-exist", repo / "dangling-link")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn("live-link", bak["copied"])
            self.assertIn("dangling-link", bak["copied"])

            _git(repo, "checkout", "--", "dir/app.txt")
            os.chmod(repo / "app.txt", 0o644)
            (repo / "live-link").unlink()
            (repo / "dangling-link").unlink()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual("applied", res["patches"]["head"])
            self.assertEqual("BASE\n", (repo / "dir/app.txt").read_text(encoding="utf-8"))
            self.assertEqual("line1\n", (repo / "app.txt").read_text(encoding="utf-8"))
            self.assertTrue(bool(os.stat(repo / "app.txt").st_mode & stat.S_IXUSR))
            self.assertTrue((repo / "live-link").is_symlink())
            self.assertEqual("app.txt", os.readlink(repo / "live-link"))
            self.assertTrue((repo / "dangling-link").is_symlink())
            self.assertEqual("does-not-exist", os.readlink(repo / "dangling-link"))

            # Idempotent second restore recognizes mode is already 0755.
            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["head"])

    def test_missing_captured_file_and_inherited_git_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            other = root / "other"
            dest = root / "artifacts"
            _init_repo(repo)
            _init_repo(other)
            (repo / "notes.md").write_text("hi\n", encoding="utf-8")

            # Inherited GIT_DIR pointing to another repo must be ignored.
            code, bak = _run_script(
                "backup",
                "--repo",
                str(repo),
                "--dest",
                str(dest),
                env_extra={"GIT_DIR": str(other / ".git"), "GIT_WORK_TREE": str(other)},
            )
            self.assertEqual(0, code, bak)
            self.assertIn("notes.md", bak["copied"])

            # Removing a captured file from backup causes restore to fail.
            (dest / "files" / "notes.md").unlink()
            (repo / "notes.md").unlink()
            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertIn("notes.md", res["missing_files"])

    def test_rejects_destination_inside_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            _init_repo(repo)
            code, data = _run_script("backup", "--repo", str(repo), "--dest", str(repo / "out"))
            self.assertEqual(1, code)
            self.assertFalse(data["ok"])

    def test_mode_only_changes_on_non_ascii_and_special_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)

            paths = [
                "café.sh",
                "a b/run.sh",
                'dir/quote"and\ttab.sh',
            ]
            for rel in paths:
                target = repo / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            _git(repo, "add", *paths)
            _git(repo, "commit", "-q", "-m", "add scripts")

            # Stage executable mode on café.sh and a b/run.sh; leave quote/tab unstaged.
            os.chmod(repo / "café.sh", 0o755)
            os.chmod(repo / "a b/run.sh", 0o755)
            _git(repo, "add", "café.sh", "a b/run.sh")
            os.chmod(repo / 'dir/quote"and\ttab.sh', 0o755)

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn("cached", bak["patches"])
            self.assertIn("head", bak["patches"])

            # Reset index and worktree back to clean HEAD (all 0644).
            _git(repo, "reset", "--hard", "HEAD")
            for rel in paths:
                self.assertFalse(bool(os.stat(repo / rel).st_mode & stat.S_IXUSR))

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual("applied", res["patches"]["cached"])
            self.assertEqual("applied", res["patches"]["head"])
            for rel in ("café.sh", "a b/run.sh"):
                stage_line = _git(repo, "ls-files", "--stage", "--", rel)
                self.assertTrue(stage_line.startswith("100755 "), stage_line)
            for rel in paths:
                self.assertTrue(bool(os.stat(repo / rel).st_mode & stat.S_IXUSR), rel)

            # Second restore must be idempotent.
            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["cached"])
            self.assertEqual("already_applied", res2["patches"]["head"])

    def test_single_non_ascii_unstaged_mode_only_change_is_not_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            script = repo / "café.sh"
            script.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            _git(repo, "add", "café.sh")
            _git(repo, "commit", "-q", "-m", "add non-ascii script")

            os.chmod(script, 0o755)
            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            os.chmod(script, 0o644)
            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual("applied", res["patches"]["head"])
            self.assertTrue(bool(os.stat(script).st_mode & stat.S_IXUSR))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["head"])

    def test_staged_edits_and_staged_plus_unstaged_edits_restore_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "staged.txt").write_text("base\n", encoding="utf-8")
            _git(repo, "add", "staged.txt")
            _git(repo, "commit", "-q", "-m", "add staged.txt")

            # Staged-only edit on staged.txt; staged + further unstaged edit on app.txt.
            (repo / "staged.txt").write_text("staged-v1\n", encoding="utf-8")
            (repo / "app.txt").write_text("line1\nstaged-line\n", encoding="utf-8")
            _git(repo, "add", "staged.txt", "app.txt")
            (repo / "app.txt").write_text("line1\nstaged-line\nunstaged-line\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn("cached", bak["patches"])
            self.assertIn("head", bak["patches"])

            _git(repo, "reset", "--hard", "HEAD")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual("applied", res["patches"]["cached"])
            self.assertEqual("applied", res["patches"]["head"])
            self.assertEqual("staged-v1\n", _git(repo, "show", ":staged.txt") + "\n")
            self.assertEqual("staged-v1\n", (repo / "staged.txt").read_text(encoding="utf-8"))
            self.assertEqual("line1\nstaged-line\n", _git(repo, "show", ":app.txt") + "\n")
            self.assertEqual(
                "line1\nstaged-line\nunstaged-line\n",
                (repo / "app.txt").read_text(encoding="utf-8"),
            )

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["cached"])
            self.assertEqual("already_applied", res2["patches"]["head"])

    def test_head_patch_conflict_leaves_index_and_worktree_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "staged.txt").write_text("base\n", encoding="utf-8")
            _git(repo, "add", "staged.txt")
            _git(repo, "commit", "-q", "-m", "add staged.txt")

            (repo / "staged.txt").write_text("staged-change\n", encoding="utf-8")
            _git(repo, "add", "staged.txt")
            (repo / "app.txt").write_text("line1\nbackup-change\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            # Reset and introduce a conflicting edit to app.txt.
            _git(repo, "reset", "--hard", "HEAD")
            (repo / "app.txt").write_text("conflicting-content\n", encoding="utf-8")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertTrue(res["patches"]["head"].startswith("conflict:"), res)
            # Index must remain untouched (staged.txt must not be staged).
            self.assertEqual("", _git(repo, "diff", "--cached"))
            self.assertEqual("base\n", (repo / "staged.txt").read_text(encoding="utf-8"))
            self.assertEqual("conflicting-content\n", (repo / "app.txt").read_text(encoding="utf-8"))

    def test_git_rm_cached_with_worktree_edit_restores_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "foo.txt").write_text("original\n", encoding="utf-8")
            _git(repo, "add", "foo.txt")
            _git(repo, "commit", "-q", "-m", "add foo.txt")

            _git(repo, "rm", "--cached", "foo.txt")
            (repo / "foo.txt").write_text("edited-untracked\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")

            code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res1)
            self.assertEqual("", _git(repo, "ls-files", "foo.txt"))
            self.assertEqual("edited-untracked\n", (repo / "foo.txt").read_text(encoding="utf-8"))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertTrue(res2["ok"])
            self.assertEqual("", _git(repo, "ls-files", "foo.txt"))
            self.assertEqual("edited-untracked\n", (repo / "foo.txt").read_text(encoding="utf-8"))

    def test_rename_replaced_by_untracked_file_restores_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "foo.py").write_text("original-foo\n", encoding="utf-8")
            _git(repo, "add", "foo.py")
            _git(repo, "commit", "-q", "-m", "add foo.py")

            _git(repo, "mv", "foo.py", "bar.py")
            (repo / "foo.py").write_text("new-untracked-foo\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")
            if (repo / "bar.py").exists():
                (repo / "bar.py").unlink()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual("original-foo\n", (repo / "bar.py").read_text(encoding="utf-8"))
            self.assertEqual("new-untracked-foo\n", (repo / "foo.py").read_text(encoding="utf-8"))
            self.assertEqual("", _git(repo, "ls-files", "foo.py"))
            self.assertEqual("bar.py", _git(repo, "ls-files", "bar.py"))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertTrue(res2["ok"])

    def test_rm_cached_dir_replaced_by_file_restores_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "d").mkdir()
            (repo / "d" / "x").write_text("inside-dir\n", encoding="utf-8")
            _git(repo, "add", "d/x")
            _git(repo, "commit", "-q", "-m", "add d/x")

            _git(repo, "rm", "--cached", "d/x")
            (repo / "d" / "x").unlink()
            (repo / "d").rmdir()
            (repo / "d").write_text("now-a-file\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            (repo / "d").unlink()
            _git(repo, "reset", "--hard", "HEAD")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertTrue((repo / "d").is_file())
            self.assertEqual("now-a-file\n", (repo / "d").read_text(encoding="utf-8"))
            self.assertEqual("", _git(repo, "ls-files", "d/x"))

    def test_tracked_scratch_file_conflict_leaves_index_and_worktree_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / ".scratch").mkdir()
            base_lines = "\n".join(f"line{i}" for i in range(1, 11)) + "\n"
            (repo / ".scratch" / "t.txt").write_text(base_lines, encoding="utf-8")
            (repo / "staged.txt").write_text("base\n", encoding="utf-8")
            _git(repo, "add", "-f", ".scratch/t.txt")
            _git(repo, "add", "staged.txt")
            _git(repo, "commit", "-q", "-m", "add tracked scratch file and staged.txt")

            backup_lines = base_lines.replace("line1\n", "line1-backup\n")
            (repo / ".scratch" / "t.txt").write_text(backup_lines, encoding="utf-8")
            (repo / "staged.txt").write_text("staged-change\n", encoding="utf-8")
            _git(repo, "add", "staged.txt")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")
            target_lines = base_lines.replace("line10\n", "line10-target\n")
            (repo / ".scratch" / "t.txt").write_text(target_lines, encoding="utf-8")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertIn(".scratch/t.txt", res["file_conflicts"])
            self.assertEqual("", _git(repo, "diff", "--cached"))
            self.assertEqual("base\n", (repo / "staged.txt").read_text(encoding="utf-8"))
            self.assertEqual(target_lines, (repo / ".scratch" / "t.txt").read_text(encoding="utf-8"))

    def test_carriage_return_before_fake_diff_header_in_hunk_restores_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "cr.txt").write_bytes(b"start\n")
            _git(repo, "add", "cr.txt")
            _git(repo, "commit", "-q", "-m", "add cr.txt")

            payload = b"start\nhello\rdiff --git a/fake b/fake\n"
            (repo / "cr.txt").write_bytes(payload)
            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "checkout", "--", "cr.txt")
            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertEqual(payload, (repo / "cr.txt").read_bytes())


if __name__ == "__main__":
    unittest.main()
