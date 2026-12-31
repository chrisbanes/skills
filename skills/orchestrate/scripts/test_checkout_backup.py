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

    def test_crlf_and_filtered_files_restore_with_copied_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            _git(repo, "config", "filter.rot.clean", "tr a-z A-Z")
            _git(repo, "config", "filter.rot.smudge", "tr A-Z a-z")
            (repo / ".gitattributes").write_text(
                "*.bat text eol=crlf\n*.flt filter=rot\n", encoding="utf-8"
            )
            (repo / "win.bat").write_bytes(b"echo one\r\necho two\r\n")
            (repo / "data.flt").write_text("alpha\n", encoding="utf-8")
            _git(repo, "add", ".gitattributes", "win.bat", "data.flt")
            _git(repo, "commit", "-q", "-m", "add crlf and filtered files")

            (repo / "win.bat").write_bytes(b"echo one\r\necho changed\r\n")
            (repo / "data.flt").write_text("beta\n", encoding="utf-8")
            (repo / "note.txt").write_text("untracked\n", encoding="utf-8")
            os.chmod(repo / "note.txt", 0o755)

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")
            (repo / "note.txt").unlink()

            code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res1)
            self.assertEqual("applied", res1["patches"]["head"])
            self.assertEqual(b"echo one\r\necho changed\r\n", (repo / "win.bat").read_bytes())
            self.assertEqual("beta\n", (repo / "data.flt").read_text(encoding="utf-8"))
            self.assertEqual("untracked\n", (repo / "note.txt").read_text(encoding="utf-8"))
            self.assertTrue(bool(os.stat(repo / "note.txt").st_mode & stat.S_IXUSR))
            self.assertEqual("", _git(repo, "diff", "--cached"))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["head"])
            self.assertEqual(["note.txt"], res2["skipped_files"])

    def test_tracked_symlink_replaced_by_dir_preserves_outside_file_and_untracked_symlink_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside"
            outside.mkdir()
            sentinel = outside / "x"
            sentinel.write_text("outside-must-survive\n", encoding="utf-8")

            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            os.symlink(str(outside), repo / "d")
            _git(repo, "add", "d")
            _git(repo, "commit", "-q", "-m", "track symlink d -> outside")

            # Replace tracked symlink with a real directory holding d/x (R1).
            (repo / "d").unlink()
            (repo / "d").mkdir()
            (repo / "d" / "x").write_text("inside-new\n", encoding="utf-8")
            os.chmod(repo / "d" / "x", 0o755)
            _git(repo, "rm", "--cached", "d")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            # Reset to clean HEAD (where d is again a symlink to outside).
            (repo / "d" / "x").unlink()
            (repo / "d").rmdir()
            _git(repo, "reset", "--hard", "HEAD")
            self.assertTrue((repo / "d").is_symlink())

            code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res1)
            self.assertTrue(sentinel.is_file())
            self.assertEqual("outside-must-survive\n", sentinel.read_text(encoding="utf-8"))
            self.assertFalse((repo / "d").is_symlink())
            self.assertEqual("inside-new\n", (repo / "d" / "x").read_text(encoding="utf-8"))
            self.assertTrue(bool(os.stat(repo / "d" / "x").st_mode & stat.S_IXUSR))
            self.assertEqual("", _git(repo, "ls-files", "d"))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["cached"])
            self.assertEqual("already_applied", res2["patches"]["head"])
            self.assertEqual("outside-must-survive\n", sentinel.read_text(encoding="utf-8"))

            # R6: untracked symlink in target checkout where backup restores a copied file refuses cleanly.
            repo2 = root / "repo2"
            dest2 = root / "artifacts2"
            _init_repo(repo2)
            (repo2 / "sub").mkdir()
            (repo2 / "sub" / "x").write_text("copied\n", encoding="utf-8")
            (repo2 / "app.txt").write_text("line1\nchanged\n", encoding="utf-8")
            code, bak2 = _run_script("backup", "--repo", str(repo2), "--dest", str(dest2))
            self.assertEqual(0, code, bak2)

            (repo2 / "sub" / "x").unlink()
            (repo2 / "sub").rmdir()
            _git(repo2, "reset", "--hard", "HEAD")
            os.symlink(str(outside), repo2 / "sub")

            code, refused = _run_script("restore", "--repo", str(repo2), "--src", str(dest2))
            self.assertEqual(1, code, refused)
            self.assertFalse(refused["ok"])
            self.assertIn("sub/x", refused["file_conflicts"])
            self.assertEqual("outside-must-survive\n", sentinel.read_text(encoding="utf-8"))
            self.assertEqual("line1\n", (repo2 / "app.txt").read_text(encoding="utf-8"))
            self.assertEqual("", _git(repo2, "diff", "--cached"))

    def test_rm_cached_with_chmod_crlf_and_ignored_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / ".gitattributes").write_text("*.bat text eol=crlf\n", encoding="utf-8")
            (repo / ".gitignore").write_text(".scratch/\nsecret.local\n", encoding="utf-8")
            (repo / "run.sh").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            (repo / "a.bat").write_bytes(b"line1\r\n")
            (repo / "secret.local").write_text("initial-secret\n", encoding="utf-8")
            _git(repo, "add", ".gitattributes", ".gitignore", "run.sh", "a.bat")
            _git(repo, "add", "-f", "secret.local")
            _git(repo, "commit", "-q", "-m", "add rm-cached subjects")

            # R3: git rm --cached + chmod +x (content unchanged)
            _git(repo, "rm", "--cached", "run.sh")
            os.chmod(repo / "run.sh", 0o755)
            # R4: git rm --cached on CRLF file + CRLF edit
            _git(repo, "rm", "--cached", "a.bat")
            (repo / "a.bat").write_bytes(b"line1\r\nline2\r\n")
            # P3: git rm --cached on an ignored file + edit
            _git(repo, "rm", "--cached", "secret.local")
            (repo / "secret.local").write_text("live-edited-secret\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn("secret.local", bak["copied"])

            # Restore onto the same checkout must be idempotent and never delete secret.local.
            code, same = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, same)
            self.assertEqual("already_applied", same["patches"]["cached"])
            self.assertEqual("already_applied", same["patches"]["head"])
            self.assertEqual("live-edited-secret\n", (repo / "secret.local").read_text(encoding="utf-8"))
            self.assertTrue(bool(os.stat(repo / "run.sh").st_mode & stat.S_IXUSR))

            # Reset to clean HEAD and restore fresh.
            _git(repo, "reset", "--hard", "HEAD")
            self.assertFalse(bool(os.stat(repo / "run.sh").st_mode & stat.S_IXUSR))

            code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res1)
            self.assertTrue(bool(os.stat(repo / "run.sh").st_mode & stat.S_IXUSR))
            self.assertEqual(b"line1\r\nline2\r\n", (repo / "a.bat").read_bytes())
            self.assertEqual("live-edited-secret\n", (repo / "secret.local").read_text(encoding="utf-8"))
            for removed in ("run.sh", "a.bat", "secret.local"):
                self.assertEqual("", _git(repo, "ls-files", removed))

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["cached"])
            self.assertEqual("already_applied", res2["patches"]["head"])

    def test_edit_inside_repeated_block_is_not_skipped_staged_or_unstaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = "same-a\nsame-b\nsame-c\n"
            original = block + "sep-1\n" + block + "sep-2\n" + block
            edited_first = block + "CHANGED\n" + "sep-1\n" + block + "sep-2\n" + block
            for mode in ("unstaged", "staged"):
                with self.subTest(mode=mode):
                    repo = root / f"repo-{mode}"
                    dest = root / f"dest-{mode}"
                    _init_repo(repo)
                    (repo / "dup.txt").write_text(original, encoding="utf-8")
                    _git(repo, "add", "dup.txt")
                    _git(repo, "commit", "-q", "-m", "add repeated blocks")

                    # Duplicate the block cleanly so removing the inserted line looks reversible elsewhere.
                    (repo / "dup.txt").write_text(edited_first, encoding="utf-8")
                    if mode == "staged":
                        _git(repo, "add", "dup.txt")

                    code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
                    self.assertEqual(0, code, bak)

                    # Also craft a genuine repeated-block deletion (P2): deleting one of two identical lines/blocks.
                    _git(repo, "reset", "--hard", "HEAD")

                    code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
                    self.assertEqual(0, code, res1)
                    self.assertEqual("applied", res1["patches"]["head"])
                    self.assertEqual(edited_first, (repo / "dup.txt").read_text(encoding="utf-8"))
                    if mode == "staged":
                        self.assertEqual("applied", res1["patches"]["cached"])
                        self.assertEqual(edited_first, _git(repo, "show", ":dup.txt") + "\n")
                    else:
                        self.assertEqual("", _git(repo, "diff", "--cached"))

                    code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
                    self.assertEqual(0, code, res2)
                    self.assertEqual("already_applied", res2["patches"]["head"])

            # Direct P2 trigger: deleting one copy of a repeated identical block (git apply --reverse --check
            # matches the remaining copy on a clean checkout).
            repeated = "".join("item\n" for _ in range(12))
            deleted_one = "".join("item\n" for _ in range(11))
            for mode in ("unstaged", "staged"):
                with self.subTest(p2_mode=mode):
                    repo = root / f"p2-{mode}"
                    dest = root / f"p2-dest-{mode}"
                    _init_repo(repo)
                    (repo / "rep.txt").write_text(repeated, encoding="utf-8")
                    _git(repo, "add", "rep.txt")
                    _git(repo, "commit", "-q", "-m", "add rep.txt")

                    (repo / "rep.txt").write_text(deleted_one, encoding="utf-8")
                    if mode == "staged":
                        _git(repo, "add", "rep.txt")

                    code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
                    self.assertEqual(0, code, bak)

                    _git(repo, "reset", "--hard", "HEAD")

                    code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
                    self.assertEqual(0, code, res1)
                    self.assertEqual("applied", res1["patches"]["head"])
                    self.assertEqual(deleted_one, (repo / "rep.txt").read_text(encoding="utf-8"))
                    if mode == "staged":
                        self.assertEqual("applied", res1["patches"]["cached"])
                        self.assertEqual(deleted_one, _git(repo, "show", ":rep.txt") + "\n")

                    code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
                    self.assertEqual(0, code, res2)
                    self.assertEqual("already_applied", res2["patches"]["head"])

    def test_empty_directory_in_the_way_refuses_without_mutating_checkout(self):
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
            (repo / "app.txt").write_text("line1\nchanged\n", encoding="utf-8")
            (repo / "blocker").write_text("copied-file\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")
            (repo / "blocker").unlink()
            (repo / "blocker").mkdir()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertIn("blocker", res["file_conflicts"])
            self.assertTrue((repo / "blocker").is_dir())
            self.assertEqual("", _git(repo, "diff", "--cached"))
            self.assertEqual("base\n", (repo / "staged.txt").read_text(encoding="utf-8"))
            self.assertEqual("line1\n", (repo / "app.txt").read_text(encoding="utf-8"))

    def test_target_with_unrelated_tracked_edits_refuses_without_mutating_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            (repo / "other.txt").write_text("other-base\n", encoding="utf-8")
            _git(repo, "add", "other.txt")
            _git(repo, "commit", "-q", "-m", "add other.txt")

            (repo / "app.txt").write_text("line1\nbackup-edit\n", encoding="utf-8")
            (repo / "extra.txt").write_text("copied-extra\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")
            (repo / "extra.txt").unlink()
            # Unrelated tracked edit on other.txt in the target checkout.
            (repo / "other.txt").write_text("unrelated-target-edit\n", encoding="utf-8")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertTrue(res["patches"]["head"].startswith("conflict:"), res)
            self.assertEqual("line1\n", (repo / "app.txt").read_text(encoding="utf-8"))
            self.assertEqual("unrelated-target-edit\n", (repo / "other.txt").read_text(encoding="utf-8"))
            self.assertFalse((repo / "extra.txt").exists())
            self.assertEqual("", _git(repo, "diff", "--cached"))

    def test_backup_refuses_symlinked_parents_in_source_and_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside"
            outside.mkdir()
            outside_report = outside / "report.md"
            outside_report.write_text("outside-report\n", encoding="utf-8")
            outside_x = outside / "x"
            outside_x.write_text("outside-x\n", encoding="utf-8")

            # P1a: .scratch is a symlink to outside; --path .scratch/report.md must refuse and keep outside untouched.
            repo_a = root / "repo-a"
            dest_a = root / "dest-a"
            _init_repo(repo_a)
            os.symlink(str(outside), repo_a / ".scratch")

            code, res_a = _run_script(
                "backup", "--repo", str(repo_a), "--dest", str(dest_a), "--path", ".scratch/report.md"
            )
            self.assertEqual(1, code, res_a)
            self.assertFalse(res_a["ok"])
            self.assertEqual("outside-report\n", outside_report.read_text(encoding="utf-8"))

            # P1b: repeat backup to same dest after symlink d became a real directory holding d/x.
            repo_b = root / "repo-b"
            dest_b = root / "dest-b"
            _init_repo(repo_b)
            os.symlink(str(outside), repo_b / "d")
            code, first_bak = _run_script("backup", "--repo", str(repo_b), "--dest", str(dest_b))
            self.assertEqual(0, code, first_bak)
            self.assertTrue((dest_b / "files" / "d").is_symlink())

            (repo_b / "d").unlink()
            (repo_b / "d").mkdir()
            (repo_b / "d" / "x").write_text("new-inside-x\n", encoding="utf-8")

            code, second_bak = _run_script("backup", "--repo", str(repo_b), "--dest", str(dest_b))
            self.assertEqual(1, code, second_bak)
            self.assertFalse(second_bak["ok"])
            self.assertEqual("outside-x\n", outside_x.read_text(encoding="utf-8"))

    def test_untracked_or_ignored_obstruction_for_head_patch_leaves_target_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # Case 1: staged new d/new, target has untracked file d.
            src1 = root / "src1"
            dst1 = root / "dst1"
            bak1 = root / "bak1"
            _init_repo(src1)
            _git(src1, "clone", "-q", str(src1), str(dst1))
            (src1 / "app.txt").write_text("line1\nstaged-edit\n", encoding="utf-8")
            (src1 / "d").mkdir()
            (src1 / "d" / "new").write_text("created\n", encoding="utf-8")
            _git(src1, "add", "app.txt", "d/new")
            code, b1 = _run_script("backup", "--repo", str(src1), "--dest", str(bak1))
            self.assertEqual(0, code, b1)

            (dst1 / "d").write_text("obstructing-file\n", encoding="utf-8")
            code, r1 = _run_script("restore", "--repo", str(dst1), "--src", str(bak1))
            self.assertEqual(1, code, r1)
            self.assertFalse(r1["ok"])
            self.assertIn("d/new", r1["file_conflicts"])
            self.assertEqual("", _git(dst1, "diff", "--cached"))
            self.assertEqual("line1\n", (dst1 / "app.txt").read_text(encoding="utf-8"))
            self.assertEqual("obstructing-file\n", (dst1 / "d").read_text(encoding="utf-8"))

            # Case 2: staged new f, target has untracked non-empty directory f/ (and empty directory f/).
            for label, populate in (("nonempty", True), ("empty", False)):
                with self.subTest(dir_kind=label):
                    src2 = root / f"src2-{label}"
                    dst2 = root / f"dst2-{label}"
                    bak2 = root / f"bak2-{label}"
                    _init_repo(src2)
                    _git(src2, "clone", "-q", str(src2), str(dst2))
                    (src2 / "app.txt").write_text("line1\nstaged-edit\n", encoding="utf-8")
                    (src2 / "f").write_text("new-file\n", encoding="utf-8")
                    _git(src2, "add", "app.txt", "f")
                    code, b2 = _run_script("backup", "--repo", str(src2), "--dest", str(bak2))
                    self.assertEqual(0, code, b2)

                    (dst2 / "f").mkdir()
                    if populate:
                        (dst2 / "f" / "keep.txt").write_text("keep\n", encoding="utf-8")
                    code, r2 = _run_script("restore", "--repo", str(dst2), "--src", str(bak2))
                    self.assertEqual(1, code, r2)
                    self.assertFalse(r2["ok"])
                    self.assertIn("f", r2["file_conflicts"])
                    self.assertEqual("", _git(dst2, "diff", "--cached"))
                    self.assertEqual("line1\n", (dst2 / "app.txt").read_text(encoding="utf-8"))
                    self.assertTrue((dst2 / "f").is_dir())
                    if populate:
                        self.assertEqual("keep\n", (dst2 / "f" / "keep.txt").read_text(encoding="utf-8"))

            # Case 3: directory pkg/ replaced by file pkg, target has ignored pkg/__pycache__/x.pyc.
            src3 = root / "src3"
            dst3 = root / "dst3"
            bak3 = root / "bak3"
            _init_repo(src3)
            (src3 / ".gitignore").write_text(".scratch/\n__pycache__/\n", encoding="utf-8")
            (src3 / "pkg").mkdir()
            (src3 / "pkg" / "x.py").write_text("x = 1\n", encoding="utf-8")
            _git(src3, "add", ".gitignore", "pkg/x.py")
            _git(src3, "commit", "-q", "-m", "add pkg/x.py")
            _git(src3, "clone", "-q", str(src3), str(dst3))

            (src3 / "app.txt").write_text("line1\nstaged-edit\n", encoding="utf-8")
            _git(src3, "rm", "-q", "pkg/x.py")
            if (src3 / "pkg").exists():
                (src3 / "pkg").rmdir()
            (src3 / "pkg").write_text("pkg-file\n", encoding="utf-8")
            _git(src3, "add", "app.txt", "pkg")
            code, b3 = _run_script("backup", "--repo", str(src3), "--dest", str(bak3))
            self.assertEqual(0, code, b3)

            (dst3 / "pkg" / "__pycache__").mkdir()
            (dst3 / "pkg" / "__pycache__" / "x.pyc").write_bytes(b"bytecode")
            code, r3 = _run_script("restore", "--repo", str(dst3), "--src", str(bak3))
            self.assertEqual(1, code, r3)
            self.assertFalse(r3["ok"])
            self.assertIn("pkg", r3["file_conflicts"])
            self.assertEqual("", _git(dst3, "diff", "--cached"))
            self.assertEqual("line1\n", (dst3 / "app.txt").read_text(encoding="utf-8"))
            self.assertEqual("x = 1\n", (dst3 / "pkg" / "x.py").read_text(encoding="utf-8"))
            self.assertEqual(b"bytecode", (dst3 / "pkg" / "__pycache__" / "x.pyc").read_bytes())

    def test_fresh_worktree_submodule_removed_and_pointer_bumped_restore_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sub_origin = root / "sub-origin"
            sub_origin.mkdir()
            _git(sub_origin, "init", "-q", "-b", "main")
            _git(sub_origin, "config", "user.name", "Test")
            _git(sub_origin, "config", "user.email", "test@example.com")
            (sub_origin / "mod.txt").write_text("v1\n", encoding="utf-8")
            _git(sub_origin, "add", "mod.txt")
            _git(sub_origin, "commit", "-q", "-m", "sub v1")
            sub_v1 = _git(sub_origin, "rev-parse", "HEAD")

            (sub_origin / "mod.txt").write_text("v2\n", encoding="utf-8")
            _git(sub_origin, "add", "mod.txt")
            _git(sub_origin, "commit", "-q", "-m", "sub v2")
            sub_v2 = _git(sub_origin, "rev-parse", "HEAD")

            # Subtest 1: submodule removed in backup, restored into a fresh worktree (empty sub/ dir).
            src1 = root / "src1"
            wt1 = root / "wt1"
            bak1 = root / "bak1"
            _init_repo(src1)
            _git(src1, "update-index", "--add", "--cacheinfo", f"160000,{sub_v1},sub")
            _git(src1, "commit", "-q", "-m", "add submodule gitlink")
            _git(src1, "worktree", "add", "-q", "--detach", str(wt1), "HEAD")
            self.assertTrue((wt1 / "sub").is_dir())
            self.assertEqual([], list((wt1 / "sub").iterdir()))

            _git(src1, "rm", "-q", "sub")
            (src1 / "app.txt").write_text("line1\nremoved-sub\n", encoding="utf-8")
            _git(src1, "add", "app.txt")
            code, b1 = _run_script("backup", "--repo", str(src1), "--dest", str(bak1))
            self.assertEqual(0, code, b1)

            code, r1 = _run_script("restore", "--repo", str(wt1), "--src", str(bak1))
            self.assertEqual(0, code, r1)
            self.assertEqual("", _git(wt1, "ls-files", "sub"))
            self.assertFalse((wt1 / "sub").exists())
            self.assertEqual("line1\nremoved-sub\n", (wt1 / "app.txt").read_text(encoding="utf-8"))
            code, r1_again = _run_script("restore", "--repo", str(wt1), "--src", str(bak1))
            self.assertEqual(0, code, r1_again)
            self.assertEqual("already_applied", r1_again["patches"]["cached"])
            self.assertEqual("already_applied", r1_again["patches"]["head"])

            # Subtest 2: submodule pointer bumped in backup, restored into a fresh worktree (empty sub/ dir).
            src2 = root / "src2"
            wt2 = root / "wt2"
            bak2 = root / "bak2"
            _init_repo(src2)
            _git(src2, "update-index", "--add", "--cacheinfo", f"160000,{sub_v1},sub")
            _git(src2, "commit", "-q", "-m", "add submodule gitlink")
            _git(src2, "worktree", "add", "-q", "--detach", str(wt2), "HEAD")

            _git(src2, "update-index", "--cacheinfo", f"160000,{sub_v2},sub")
            (src2 / "app.txt").write_text("line1\nbumped-sub\n", encoding="utf-8")
            _git(src2, "add", "app.txt")
            code, b2 = _run_script("backup", "--repo", str(src2), "--dest", str(bak2))
            self.assertEqual(0, code, b2)

            code, r2 = _run_script("restore", "--repo", str(wt2), "--src", str(bak2))
            self.assertEqual(0, code, r2)
            self.assertTrue(_git(wt2, "ls-files", "--stage", "sub").startswith(f"160000 {sub_v2}"))
            self.assertEqual("line1\nbumped-sub\n", (wt2 / "app.txt").read_text(encoding="utf-8"))
            code, r2_again = _run_script("restore", "--repo", str(wt2), "--src", str(bak2))
            self.assertEqual(0, code, r2_again)
            self.assertEqual("already_applied", r2_again["patches"]["cached"])
            self.assertEqual("already_applied", r2_again["patches"]["head"])

            # Subtest 3: populated submodule replaced by a file must still be refused with nothing changed.
            src3 = root / "src3"
            wt3 = root / "wt3"
            bak3 = root / "bak3"
            _init_repo(src3)
            _git(src3, "update-index", "--add", "--cacheinfo", f"160000,{sub_v1},sub")
            _git(src3, "commit", "-q", "-m", "add submodule gitlink")
            _git(src3, "worktree", "add", "-q", "--detach", str(wt3), "HEAD")
            (wt3 / "sub" / "mod.txt").write_text("v1\n", encoding="utf-8")

            _git(src3, "rm", "-q", "sub")
            if (src3 / "sub").exists():
                (src3 / "sub").rmdir()
            (src3 / "sub").write_text("now-a-file\n", encoding="utf-8")
            (src3 / "app.txt").write_text("line1\nreplaced-sub\n", encoding="utf-8")
            _git(src3, "add", "sub", "app.txt")
            code, b3 = _run_script("backup", "--repo", str(src3), "--dest", str(bak3))
            self.assertEqual(0, code, b3)

            code, r3 = _run_script("restore", "--repo", str(wt3), "--src", str(bak3))
            self.assertEqual(1, code, r3)
            self.assertFalse(r3["ok"])
            self.assertIn("sub", r3["file_conflicts"])
            self.assertEqual("", _git(wt3, "diff", "--cached"))
            self.assertEqual("line1\n", (wt3 / "app.txt").read_text(encoding="utf-8"))
            self.assertEqual("v1\n", (wt3 / "sub" / "mod.txt").read_text(encoding="utf-8"))

    def test_trailing_whitespace_restores_with_apply_whitespace_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            _git(repo, "config", "apply.whitespace", "error")

            (repo / "app.txt").write_text("line1   \nline2\t \n", encoding="utf-8")
            _git(repo, "add", "app.txt")
            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            _git(repo, "reset", "--hard", "HEAD")

            code, res1 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res1)
            self.assertEqual("applied", res1["patches"]["cached"])
            self.assertEqual("applied", res1["patches"]["head"])
            self.assertEqual("line1   \nline2\t \n", (repo / "app.txt").read_text(encoding="utf-8"))
            staged = subprocess.run(
                ["git", "show", ":app.txt"],
                cwd=str(repo),
                capture_output=True,
                text=True,
                check=True,
                env=_clean_env(),
            ).stdout
            self.assertEqual("line1   \nline2\t \n", staged)

            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertEqual("already_applied", res2["patches"]["cached"])
            self.assertEqual("already_applied", res2["patches"]["head"])


if __name__ == "__main__":
    unittest.main()
