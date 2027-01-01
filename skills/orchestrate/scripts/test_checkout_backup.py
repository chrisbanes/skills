"""Unit tests for skills/orchestrate/scripts/checkout_backup.py."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata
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

    def test_backup_refuses_symlinked_parent_without_modifying_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            outside_file = outside / "secret.txt"
            outside_file.write_text("untouched\n", encoding="utf-8")
            _init_repo(repo)

            # First backup captures a symlinked directory.
            (repo / ".scratch").mkdir()
            os.symlink(str(outside), repo / ".scratch/linkdir")
            code, bak1 = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak1)
            self.assertTrue((dest / "files/.scratch/linkdir").is_symlink())

            # Replace the symlink in the checkout with a real directory and back up again.
            (repo / ".scratch/linkdir").unlink()
            (repo / ".scratch/linkdir").mkdir()
            (repo / ".scratch/linkdir/secret.txt").write_text("new\n", encoding="utf-8")
            (repo / ".scratch/linkdir/added.txt").write_text("added\n", encoding="utf-8")

            code, bak2 = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(1, code, bak2)
            self.assertFalse(bak2["ok"])
            self.assertEqual("untouched\n", outside_file.read_text(encoding="utf-8"))
            self.assertFalse((outside / "added.txt").exists())
            self.assertEqual(
                "new\n", (repo / ".scratch/linkdir/secret.txt").read_text(encoding="utf-8")
            )

    def test_backup_refuses_symlinked_file_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            dest.mkdir()
            os.symlink(str(outside), dest / "files")
            _init_repo(repo)
            (repo / "note.txt").write_text("hello\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(1, code, bak)
            self.assertFalse(bak["ok"])
            self.assertTrue((dest / "files").is_symlink())
            self.assertFalse((outside / "note.txt").exists())

    def test_backup_refuses_symlinked_manifest_and_patches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            outside = root / "outside"
            outside.mkdir()
            _init_repo(repo)
            (repo / "app.txt").write_text("line1\nstaged\n", encoding="utf-8")
            _git(repo, "add", "app.txt")
            (repo / "app.txt").write_text("line1\nstaged\nunstaged\n", encoding="utf-8")

            for target_name in ("manifest.json", "head.patch", "cached.patch"):
                with self.subTest(target=target_name):
                    dest = root / f"dest-{target_name}"
                    dest.mkdir()
                    sentinel = outside / f"sentinel-{target_name}"
                    sentinel.write_text("keep\n", encoding="utf-8")
                    os.symlink(str(sentinel), dest / target_name)

                    code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
                    self.assertEqual(1, code, bak)
                    self.assertFalse(bak["ok"])
                    self.assertTrue((dest / target_name).is_symlink())
                    self.assertEqual("keep\n", sentinel.read_text(encoding="utf-8"))

    def test_restore_refuses_symlinked_parent_and_reports_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            _init_repo(repo)

            nested = repo / ".scratch/sub/data.txt"
            nested.parent.mkdir(parents=True)
            nested.write_text("saved\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            # Replace .scratch/sub with a symlink pointing outside the checkout.
            nested.unlink()
            nested.parent.rmdir()
            os.symlink(str(outside), repo / ".scratch/sub")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertFalse((outside / "data.txt").exists())

    def test_restore_refuses_symlinked_parent_created_by_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            _init_repo(repo)

            # Create a head.patch that introduces a tracked symlinked directory.
            os.symlink(str(outside), repo / "linkdir")
            _git(repo, "add", "linkdir")
            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn("head", bak["patches"])

            # Craft a backed-up file under that symlinked directory in the backup.
            crafted = dest / "files/linkdir/escaped.txt"
            crafted.parent.mkdir(parents=True, exist_ok=True)
            crafted.write_text("escaped\n", encoding="utf-8")
            manifest_path = dest / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["copied"] = ["linkdir/escaped.txt"]
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

            # Reset repo so linkdir does not exist prior to restore.
            _git(repo, "reset", "--hard", "HEAD")
            self.assertFalse(os.path.lexists(repo / "linkdir"))

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertFalse((outside / "escaped.txt").exists())

    def test_symlinked_directory_content_still_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            _init_repo(repo)

            (repo / ".scratch/nested").mkdir(parents=True)
            os.symlink(str(outside), repo / ".scratch/linkdir")
            os.symlink("../app.txt", repo / ".scratch/nested/file-link")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)
            self.assertIn(".scratch/linkdir", bak["copied"])
            self.assertIn(".scratch/nested/file-link", bak["copied"])

            (repo / ".scratch/linkdir").unlink()
            (repo / ".scratch/nested/file-link").unlink()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertTrue(res["ok"])
            self.assertTrue((repo / ".scratch/linkdir").is_symlink())
            self.assertEqual(str(outside), os.readlink(repo / ".scratch/linkdir"))
            self.assertTrue((repo / ".scratch/nested/file-link").is_symlink())
            self.assertEqual("../app.txt", os.readlink(repo / ".scratch/nested/file-link"))

            # Second restore is idempotent.
            code, res2 = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res2)
            self.assertTrue(res2["ok"])
            self.assertIn(".scratch/linkdir", res2["skipped_files"])
            self.assertIn(".scratch/nested/file-link", res2["skipped_files"])

    def test_restore_symlinked_parent_skips_identical_and_conflicts_on_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            outside = root / "outside"
            outside.mkdir()
            _init_repo(repo)

            # Prepare tracked change + files under sub/, internal_link/, and after.txt.
            (repo / "app.txt").write_text("line1\npatched\n", encoding="utf-8")
            (repo / ".scratch/sub").mkdir(parents=True)
            (repo / ".scratch/sub/identical.txt").write_text("same\n", encoding="utf-8")
            (repo / ".scratch/sub/different.txt").write_text("backup\n", encoding="utf-8")
            (repo / ".scratch/sub/missing.txt").write_text("new\n", encoding="utf-8")
            (repo / ".scratch/internal_link").mkdir(parents=True)
            (repo / ".scratch/internal_link/missing.txt").write_text("inside\n", encoding="utf-8")
            (repo / ".scratch/after.txt").write_text("later\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            # Reset checkout and replace parent dirs with symlinks (external and in-repo).
            _git(repo, "checkout", "--", "app.txt")
            for p in (
                repo / ".scratch/sub/identical.txt",
                repo / ".scratch/sub/different.txt",
                repo / ".scratch/sub/missing.txt",
                repo / ".scratch/internal_link/missing.txt",
                repo / ".scratch/after.txt",
            ):
                p.unlink()
            (repo / ".scratch/sub").rmdir()
            (repo / ".scratch/internal_link").rmdir()

            (outside / "identical.txt").write_text("same\n", encoding="utf-8")
            (outside / "different.txt").write_text("local\n", encoding="utf-8")
            os.symlink(str(outside), repo / ".scratch/sub")
            (repo / "real_dir").mkdir()
            os.symlink(str(repo / "real_dir"), repo / ".scratch/internal_link")

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(1, code, res)
            self.assertFalse(res["ok"])
            self.assertTrue(res["patches"]["head"].startswith("conflict:"))
            self.assertEqual("line1\n", (repo / "app.txt").read_text(encoding="utf-8"))
            self.assertIn(".scratch/sub/identical.txt", res["skipped_files"])
            self.assertIn(".scratch/sub/different.txt", res["file_conflicts"])
            self.assertIn(".scratch/sub/missing.txt", res["file_conflicts"])
            self.assertIn(".scratch/internal_link/missing.txt", res["file_conflicts"])
            self.assertEqual([], res["restored_files"])
            self.assertFalse((outside / "missing.txt").exists())
            self.assertEqual("local\n", (outside / "different.txt").read_text(encoding="utf-8"))
            self.assertFalse((repo / "real_dir/missing.txt").exists())
            self.assertFalse((repo / ".scratch/after.txt").exists())

            # When only an identical file is restored through a symlinked parent, restore succeeds.
            dest_ok = root / "artifacts-ok"
            manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            manifest["copied"] = [".scratch/sub/identical.txt"]
            manifest["patches"] = {}
            (dest_ok / "files/.scratch/sub").mkdir(parents=True)
            (dest_ok / "files/.scratch/sub/identical.txt").write_text("same\n", encoding="utf-8")
            (dest_ok / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            code, res_ok = _run_script("restore", "--repo", str(repo), "--src", str(dest_ok))
            self.assertEqual(0, code, res_ok)
            self.assertTrue(res_ok["ok"])
            self.assertIn(".scratch/sub/identical.txt", res_ok["skipped_files"])

    def test_backup_normalizes_in_repo_symlinked_parent_for_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)

            (repo / ".gitignore").write_text(".scratch/\n*.ign\n", encoding="utf-8")
            (repo / "docs/reports").mkdir(parents=True)
            (repo / "docs/reports/.keep").write_text("", encoding="utf-8")
            os.symlink("docs/reports", repo / "reports")
            _git(repo, "add", ".gitignore", "docs/reports/.keep", "reports")
            _git(repo, "commit", "-q", "-m", "add tracked symlinked dir")

            (repo / "docs/reports/r.ign").write_text("report data\n", encoding="utf-8")
            os.symlink("../../app.txt", repo / "docs/reports/link.ign")

            code, bak = _run_script(
                "backup",
                "--repo",
                str(repo),
                "--dest",
                str(dest),
                "--path",
                "reports/r.ign",
                "--path",
                "reports/link.ign",
                "--no-untracked",
            )
            self.assertEqual(0, code, bak)
            self.assertIn("docs/reports/r.ign", bak["copied"])
            self.assertIn("docs/reports/link.ign", bak["copied"])

            (repo / "docs/reports/r.ign").unlink()
            (repo / "docs/reports/link.ign").unlink()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertTrue(res["ok"])
            self.assertEqual("report data\n", (repo / "reports/r.ign").read_text(encoding="utf-8"))
            self.assertTrue((repo / "docs/reports/link.ign").is_symlink())
            self.assertEqual("../../app.txt", os.readlink(repo / "docs/reports/link.ign"))

    def test_backup_accepts_dot_and_dot_slash_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            _init_repo(repo)
            (repo / ".scratch").mkdir()
            (repo / ".scratch/a.txt").write_text("hi\n", encoding="utf-8")

            for rel_arg in (".", "./"):
                with self.subTest(path=rel_arg):
                    dest = root / f"dest-{len(rel_arg)}"
                    code, bak = _run_script(
                        "backup",
                        "--repo",
                        str(repo),
                        "--dest",
                        str(dest),
                        "--path",
                        rel_arg,
                        "--no-untracked",
                    )
                    self.assertEqual(0, code, bak)
                    self.assertTrue(bak["ok"])
                    self.assertIn(".scratch/a.txt", bak["copied"])

    def test_restore_reads_from_symlinked_file_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            external_store = root / "external_store"
            _init_repo(repo)
            (repo / "notes.md").write_text("from symlinked store\n", encoding="utf-8")

            code, bak = _run_script("backup", "--repo", str(repo), "--dest", str(dest))
            self.assertEqual(0, code, bak)

            (dest / "files").rename(external_store)
            os.symlink(str(external_store), dest / "files")
            (repo / "notes.md").unlink()

            code, res = _run_script("restore", "--repo", str(repo), "--src", str(dest))
            self.assertEqual(0, code, res)
            self.assertTrue(res["ok"])
            self.assertEqual(
                "from symlinked store\n", (repo / "notes.md").read_text(encoding="utf-8")
            )

    def test_backup_skips_path_under_symlink_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            dest = root / "artifacts"
            _init_repo(repo)
            os.symlink("lnk", repo / "lnk")

            code, bak = _run_script(
                "backup",
                "--repo",
                str(repo),
                "--dest",
                str(dest),
                "--path",
                "lnk/x",
                "--no-untracked",
            )
            self.assertEqual(0, code, bak)
            self.assertTrue(bak["ok"])
            self.assertEqual([], bak["copied"])


def _snapshot(repo: Path) -> dict[str, object]:
    """Git state plus every file on disk outside the top-level .git."""
    files = {}
    for root, dirs, names in os.walk(repo):
        if Path(root) == repo:
            dirs[:] = [name for name in dirs if name != ".git"]
            names = [name for name in names if name != ".git"]
        for name in [*names, *dirs]:
            path = Path(root) / name
            rel = path.relative_to(repo).as_posix()
            if path.is_symlink():
                files[rel] = ("link", os.readlink(path))
            elif path.is_dir():
                files[rel] = ("dir",)
            elif ".git" not in path.relative_to(repo).parts:
                files[rel] = (path.stat().st_mode & 0o100, path.read_bytes())
    return {**_git_state(repo), "stage": _git(repo, "ls-files", "--stage"), "files": files}


def _is_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _git_state(repo: Path) -> dict[str, object]:
    return {
        "status": _git(repo, "status", "--porcelain"),
        "cached": _git(repo, "diff", "--binary", "--cached"),
        "head": _git(repo, "diff", "--binary", "HEAD"),
    }


class ExactStateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.dest = self.root / "artifacts"
        _init_repo(self.repo)

    def write(self, rel: str, text: str, repo: Path | None = None) -> Path:
        path = (repo or self.repo) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def commit(self, **files: str) -> None:
        for rel, text in files.items():
            self.write(rel, text)
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-q", "-m", "setup")

    def add_submodule(self) -> tuple[str, str]:
        """Commit a submodule at `sub`; return its pinned and newer commits."""
        lib = self.root / "lib"
        _init_repo(lib)
        _git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib), "sub")
        self.commit()
        sub = self.repo / "sub"
        old = _git(sub, "rev-parse", "HEAD")
        _git(sub, "-c", "user.name=T", "-c", "user.email=t@example.com",
             "commit", "-q", "--allow-empty", "-m", "newer")
        new = _git(sub, "rev-parse", "HEAD")
        _git(sub, "checkout", "-q", old)
        return old, new

    def backup(self, *args: str) -> dict:
        code, data = _run_script(
            "backup", "--repo", str(self.repo), "--dest", str(self.dest), *args
        )
        self.assertEqual(0, code, data)
        return data

    def assert_backup_refused(self, message: str) -> None:
        code, data = _run_script("backup", "--repo", str(self.repo), "--dest", str(self.dest))
        self.assertEqual(1, code, data)
        self.assertIn(message, data["error"])
        self.assertEqual(["manifest.json"], os.listdir(self.dest))
        self.assertFalse(json.loads((self.dest / "manifest.json").read_text())["ok"])

    def restore(self, repo: Path) -> tuple[int, dict]:
        return _run_script("restore", "--repo", str(repo), "--src", str(self.dest))

    def assert_restores(self, repo: Path, state: dict[str, object]) -> None:
        code, data = self.restore(repo)
        self.assertEqual(0, code, data)
        self.assertEqual(state, _git_state(repo))
        applied = _snapshot(repo)
        code, data = self.restore(repo)
        self.assertEqual(0, code, data)
        self.assertEqual({"already_applied"}, set(data["patches"].values()))
        self.assertEqual(applied, _snapshot(repo))

    def assert_refused(self, repo: Path) -> dict:
        before = _snapshot(repo)
        code, data = self.restore(repo)
        self.assertEqual(1, code, data)
        self.assertFalse(data["ok"])
        self.assertEqual([], data.get("restored_files", []))
        self.assertEqual(before, _snapshot(repo))
        return data

    def fresh(self) -> Path:
        path = self.root / f"fresh-{len(list(self.root.iterdir()))}"
        _git(self.repo, "worktree", "add", "-q", "--detach", str(path), "HEAD")
        return path

    def round_trip(self, *args: str) -> dict:
        """Back up, then restore into the reset checkout and into a fresh worktree."""
        state = _git_state(self.repo)
        data = self.backup(*args)
        fresh = self.fresh()
        self.assert_restores(fresh, state)
        _git(self.repo, "reset", "-q", "--hard")
        _git(self.repo, "clean", "-qfd")
        self.assert_restores(self.repo, state)
        return data

    # Backup captures or refuses.

    def test_backup_refuses_unmerged_index(self):
        _git(self.repo, "checkout", "-q", "-b", "other")
        self.commit(**{"app.txt": "other\n"})
        _git(self.repo, "checkout", "-q", "main")
        self.commit(**{"app.txt": "main\n"})
        with self.assertRaises(subprocess.CalledProcessError):
            _git(self.repo, "merge", "other")
        self.assert_backup_refused("unmerged")

    def test_backup_refuses_unstaged_submodule_changes(self):
        old, new = self.add_submodule()
        sub = self.repo / "sub"
        # Config that hides the change must not hide it from the backup.
        _git(self.repo, "config", "submodule.sub.ignore", "all")
        _git(self.repo, "config", "status.showUntrackedFiles", "no")
        with self.subTest("pointer"):
            _git(sub, "checkout", "-q", new)
            self.assert_backup_refused("submodule changes: sub")
            _git(sub, "checkout", "-q", old)
        with self.subTest("untracked"):
            (sub / "junk").write_text("x")
            self.assert_backup_refused("submodule changes: sub")
            (sub / "junk").unlink()
        with self.subTest("dirty"):
            (sub / "app.txt").write_text("dirty\n")
            self.assert_backup_refused("submodule changes: sub")

    def test_backup_refuses_content_hidden_under_a_gitlink(self):
        _, oid = self.add_submodule()
        self.commit(**{"d/f": "1\n", "e": "1\n"})
        staged_link = ("update-index", "--add", "--cacheinfo")

        def over_tracked_directory():
            self.write("d/f", "edited\n")
            _git(self.repo, "rm", "-rq", "--cached", "d")
            _git(self.repo, *staged_link, f"160000,{oid},d")
            return "d"

        def over_tracked_file():
            _git(self.repo, "rm", "-q", "e")
            _git(self.repo, *staged_link, f"160000,{oid},e")
            self.write("e/h", "x\n")
            return "e"

        def new_pointer():
            _git(self.repo, *staged_link, f"160000,{oid},new")
            self.write("new/notes.txt", "x\n")
            return "new"

        def uninitialized():
            _git(self.repo, "submodule", "deinit", "-q", "-f", "sub")
            self.write("sub/notes.txt", "x\n")
            return "sub"

        def without_git_file():
            (self.repo / "sub/.git").unlink()
            self.write("sub/app.txt", "edited\n")
            return "sub"

        for hide in (
            over_tracked_directory, over_tracked_file, new_pointer, uninitialized, without_git_file
        ):
            with self.subTest(hide.__name__):
                self.assert_backup_refused(f"submodule changes: {hide()}")
                for name in ("d", "e", "new", "sub"):
                    if _is_dir(self.repo / name):
                        shutil.rmtree(self.repo / name)
                _git(self.repo, "reset", "-q", "--hard")
                _git(self.repo, "-c", "protocol.file.allow=always",
                     "submodule", "update", "-q", "--init")

    def test_backup_refuses_submodule_work_hidden_by_config(self):
        inner = self.root / "inner"
        _init_repo(inner)
        allow = ("-c", "protocol.file.allow=always")
        middle = self.root / "middle"
        _init_repo(middle)
        _git(middle, *allow, "submodule", "add", "-q", str(inner), "inner")
        _git(middle, "config", "-f", ".gitmodules", "submodule.inner.ignore", "all")
        _git(middle, "add", ".gitmodules")
        _git(middle, "commit", "-q", "-m", "nest")
        _git(self.repo, *allow, "submodule", "add", "-q", str(middle), "sub")
        self.commit()
        sub = self.repo / "sub"

        with self.subTest("untracked files off in the submodule"):
            _git(sub, "config", "status.showUntrackedFiles", "no")
            junk = self.write("sub/junk", "x\n")
            self.assert_backup_refused("submodule changes: sub")
            junk.unlink()
        _git(sub, *allow, "submodule", "update", "-q", "--init")
        with self.subTest("nested submodule ignored by its parent"):
            self.write("sub/inner/app.txt", "edited\n")
            self.assert_backup_refused("submodule changes: sub")
            _git(sub / "inner", "checkout", "-q", "--", ".")
        with self.subTest("a stash in a clean submodule is fine"):
            _git(sub, "config", "status.showStash", "true")
            self.write("sub/app.txt", "stashed\n")
            _git(sub, "-c", "user.name=T", "-c", "user.email=t@example.com", "stash", "-q")
            self.backup()
        with self.subTest("clean and uninitialized nested submodules are fine"):
            self.backup()
            _git(sub, "submodule", "deinit", "-q", "-f", "inner")
            self.backup()

    def test_backup_refuses_intent_to_add_without_a_file(self):
        path = self.write("new.txt", "x\n")
        _git(self.repo, "add", "-N", "new.txt")
        path.unlink()
        self.assert_backup_refused("intent-to-add")

    def test_restore_refuses_destination_of_failed_backup(self):
        self.write("app.txt", "staged\n")
        _git(self.repo, "add", "app.txt")
        self.write("note.txt", "note\n")
        for kind in ("partway", "refusal"):
            with self.subTest(kind):
                self.backup()
                missing = self.write("new.txt", "x\n")
                if kind == "partway":
                    # The copy of zdir/f fails after the other files were copied.
                    self.write("zdir/f", "x\n")
                    blocker = self.dest / "files/zdir"
                    blocker.write_text("in the way\n")
                else:
                    _git(self.repo, "add", "-N", "new.txt")
                    missing.unlink()
                code, data = _run_script(
                    "backup", "--repo", str(self.repo), "--dest", str(self.dest)
                )
                self.assertEqual(1, code, data)
                self.assertIn("did not complete", self.assert_refused(self.fresh())["error"])
                if kind == "partway":
                    blocker.unlink()
                    (self.repo / "zdir/f").unlink()
                    missing.unlink()
                self.assertTrue((self.dest / "files/note.txt").exists())

    def test_failed_backup_invalidates_read_only_manifest(self):
        self.write("app.txt", "edited\n")
        self.backup()
        os.chmod(self.dest / "manifest.json", 0o444)
        new = self.write("new.txt", "x\n")
        _git(self.repo, "add", "-N", "new.txt")
        new.unlink()
        self.assertEqual(
            1, _run_script("backup", "--repo", str(self.repo), "--dest", str(self.dest))[0]
        )
        self.assertIn("did not complete", self.assert_refused(self.fresh())["error"])

    # Restore is exact.

    def test_staged_unstaged_and_deleted_states_round_trip(self):
        self.commit(**{"gone.txt": "g\n", "both.txt": "1\n", "link": "file\n", "dir/f": "f\n"})
        self.write("both.txt", "2\n")
        self.write("added.txt", "a\n")
        self.write("added-then-deleted.txt", "a\n")
        _git(self.repo, "add", "-A")
        _git(self.repo, "rm", "-q", "gone.txt")
        self.write("both.txt", "3\n")
        (self.repo / "added-then-deleted.txt").unlink()
        (self.repo / "link").unlink()
        os.symlink("app.txt", self.repo / "link")
        (self.repo / "dir/f").unlink()
        (self.repo / "dir").rmdir()
        self.write("dir", "untracked file where a directory was\n")
        self.round_trip()

    def test_unstaged_only_and_staged_only_round_trip(self):
        for stage in (False, True):
            with self.subTest(stage=stage):
                self.write("app.txt", f"edited {stage}\n")
                if stage:
                    _git(self.repo, "add", "app.txt")
                    self.write("app.txt", "line1\n")
                self.round_trip()
                _git(self.repo, "reset", "-q", "--hard")

    def test_index_removed_file_survives_restore(self):
        for ignored in (True, False):
            with self.subTest(ignored=ignored):
                name = "kept.ign" if ignored else "kept.txt"
                self.commit(**{name: "old\n", ".gitignore": ".scratch/\n"})
                self.commit(**{".gitignore": ".scratch/\n*.ign\n"})
                _git(self.repo, "rm", "-q", "--cached", name)
                self.write(name, "edited after removal\n")
                data = self.round_trip()
                self.assertIn(name, data["copied"])
                self.assertEqual("edited after removal\n", (self.repo / name).read_text())
                _git(self.repo, "reset", "-q", "--hard")

    def test_ignored_repository_over_index_removed_directory_survives(self):
        self.commit(**{"dir/a": "1\n"})
        self.write(".git/info/exclude", "dir\n")
        _git(self.repo, "rm", "-rq", "--cached", "dir")
        self.write("dir/a", "edited\n")
        _git(self.repo / "dir", "init", "-q")
        self.backup()
        fresh = self.fresh()
        self.assertEqual(0, self.restore(fresh)[0])
        self.assertEqual("edited\n", (fresh / "dir/a").read_text())

    def test_copied_backup_folder_restores_its_own_patches(self):
        self.write("app.txt", "first\n")
        _git(self.repo, "add", "app.txt")
        state = _git_state(self.repo)
        self.backup()
        copy = self.root / "copy"
        shutil.copytree(self.dest, copy)
        self.write("app.txt", "second\n")
        _git(self.repo, "add", "app.txt")
        self.backup()
        self.dest = copy
        self.assert_restores(self.fresh(), state)

    def test_mode_and_content_changes_on_awkward_names_round_trip(self):
        names = ("caf\u00e9.sh", "x b/y.sh", 'quo"te\n.sh')
        self.commit(**{name: "1\n" for name in names})
        for content in (False, True):
            for stage in (False, True):
                with self.subTest(content=content, stage=stage):
                    for name in names:
                        os.chmod(self.repo / name, 0o755)
                        if content:
                            self.write(name, "2\n")
                    if stage:
                        _git(self.repo, "add", "-A")
                    self.round_trip()
                    for name in names:
                        self.assertTrue(os.access(self.repo / name, os.X_OK))
                    _git(self.repo, "reset", "-q", "--hard")

    def test_case_only_rename_round_trips(self):
        self.commit(**{"Dir/Name.txt": "n\n"})
        _git(self.repo, "mv", "Dir/Name.txt", "Dir/name.txt")
        data = self.round_trip()
        self.assertEqual([], data["copied"])
        self.assertEqual(["name.txt"], os.listdir(self.repo / "Dir"))

    def test_unstaged_case_only_rename_of_index_removed_file_round_trips(self):
        self.commit(**{"Dir/name": "n\n"})
        case_insensitive = (self.repo / "Dir/NAME").exists()
        for ignored in (False, True):
            if ignored and not case_insensitive:
                continue  # There, `Name` is just an ignored file, which is not backed up.
            with self.subTest(ignored=ignored):
                if ignored:
                    self.write(".git/info/exclude", "Name\n")
                _git(self.repo, "rm", "-q", "--cached", "Dir/name")
                (self.repo / "Dir/name").rename(self.repo / "Dir/Name")
                data = self.round_trip()
                self.assertEqual(["Dir/Name"], data["copied"])
                self.assertEqual(["Name"], os.listdir(self.repo / "Dir"))
                shutil.rmtree(self.repo / "Dir")
                _git(self.repo, "reset", "-q", "--hard")

    def test_intent_to_add_round_trips(self):
        self.commit(**{"d/f": "tracked\n", "readd.txt": "1\n", ".gitignore": "*.ign\n"})
        _git(self.repo, "rm", "-rq", "d")
        _git(self.repo, "rm", "-q", "--cached", "readd.txt")
        names = ("d", "readd.txt", "new.ign", "empty", "[a]*.txt")
        self.write("d", "file replacing a directory\n")
        self.write("new.ign", "ignored\n")
        self.write("empty", "")
        self.write("[a]*.txt", "glob\n")
        self.write("a.txt", "untracked, matches the glob\n")
        for name in names:
            _git(self.repo, "--literal-pathspecs", "add", "-N", "-f", name)
        self.round_trip()

    def test_hostile_git_config_round_trips(self):
        self.commit(**{"long.txt": "".join(f"{n}\n" for n in range(40))})
        for key, value in {
            "diff.context": "0",
            "diff.noprefix": "true",
            "diff.renames": "copies",
            "diff.submodule": "log",
            "apply.whitespace": "fix",
            "core.quotePath": "false",
        }.items():
            _git(self.repo, "config", key, value)
        self.write("long.txt", "".join(f"{n}  \n" if n == 20 else f"{n}\n" for n in range(40)))
        _git(self.repo, "mv", "app.txt", "moved.txt")
        self.round_trip()

    def test_copied_tracked_file_matches_patched_content(self):
        self.write("app.txt", "edited\n")
        data = self.round_trip("--path", "app.txt")
        self.assertIn("app.txt", data["copied"])

    def test_copied_tracked_files_keep_their_exact_bytes(self):
        self.commit(**{".gitattributes": "*.txt text eol=lf\n", "tool.sh": "1\n", "link": "x\n"})
        self.write("app.txt", "").write_bytes(b"one\r\ntwo\r\n")
        os.chmod(self.repo / "tool.sh", 0o755)
        (self.repo / "link").unlink()
        os.symlink("app.txt", self.repo / "link")
        names = ("app.txt", "tool.sh", "link")
        state = _git_state(self.repo)
        self.backup(*(arg for name in names for arg in ("--path", name)))

        refused = self.fresh()
        self.write("tool.sh", "local\n", refused)
        self.assert_refused(refused)

        fresh = self.fresh()
        self.assert_restores(fresh, state)
        self.assertEqual(b"one\r\ntwo\r\n", (fresh / "app.txt").read_bytes())
        self.assertTrue(os.access(fresh / "tool.sh", os.X_OK))
        self.assertEqual("app.txt", os.readlink(fresh / "link"))

        # A copy that differs from the patch only in its executable bit changes nothing.
        os.chmod(self.dest / "files/tool.sh", 0o644)
        self.assertEqual(["tool.sh"], self.assert_refused(self.fresh())["file_conflicts"])

    def test_copied_file_with_ignored_executable_bit_restores(self):
        _git(self.repo, "config", "core.filemode", "false")
        os.chmod(self.write("app.txt", "edited\n"), 0o755)
        state = _git_state(self.repo)
        self.backup("--path", "app.txt")
        fresh = self.fresh()
        self.assert_restores(fresh, state)
        self.assertTrue(os.access(fresh / "app.txt", os.X_OK))

    def test_copied_file_with_unstaged_case_only_rename_and_edit_restores(self):
        self.commit(**{"Dir/Name.txt": "1\n"})
        if not (self.repo / "Dir/NAME.TXT").exists():
            self.skipTest("needs a case-insensitive filesystem")
        (self.repo / "Dir/Name.txt").rename(self.repo / "Dir/name.txt")
        self.write("Dir/name.txt", "2\n")
        self.round_trip("--path", "Dir")
        self.assertEqual(["name.txt"], os.listdir(self.repo / "Dir"))

    def test_path_typed_in_another_case_keeps_the_name_on_disk(self):
        self.commit(**{"Dir/Sub/Name.txt": "1\n"})
        if not (self.repo / "dir").exists():
            self.skipTest("needs a case-insensitive filesystem")
        os.symlink("dir/SUB", self.repo / "link")
        _git(self.repo, "add", "link")
        _git(self.repo, "commit", "-q", "-m", "link")
        self.write("Dir/Sub/Name.txt", "2\n")
        self.write("New/Note.txt", "n\n")
        state = _git_state(self.repo)
        for typed, copied in {
            "Dir/Sub/name.txt": "Dir/Sub/Name.txt",
            "dir/sub/Name.txt": "Dir/Sub/Name.txt",
            "DIR": "Dir/Sub/Name.txt",
            "link/Name.txt": "Dir/Sub/Name.txt",
            "new/note.txt": "New/Note.txt",
            "new": "New/Note.txt",
        }.items():
            with self.subTest(typed=typed):
                data = self.backup("--path", typed)
                self.assertEqual({copied, "New/Note.txt"}, set(data["copied"]))
                fresh = self.fresh()
                self.assert_restores(fresh, state)
                files = {path.relative_to(fresh).as_posix() for path in fresh.rglob("*.txt")}
                self.assertEqual({"app.txt", "Dir/Sub/Name.txt", "New/Note.txt"}, files)

    def test_copied_file_restores_when_the_backup_changes_its_attributes(self):
        self.commit(**{".gitattributes": "*.txt text eol=lf\n"})
        self.write(".gitattributes", "*.txt -text\n")
        edited = self.write("app.txt", "")
        edited.write_bytes(b"changed\r\n")
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    _git(self.repo, "add", "-A")
                self.round_trip("--path", "app.txt")
                self.assertEqual(b"changed\r\n", edited.read_bytes())

    def test_copied_file_committed_with_crlf_restores_under_text_auto(self):
        edited = self.write("app.txt", "")
        edited.write_bytes(b"base\r\n")
        self.commit()
        self.commit(**{".gitattributes": "*.txt text=auto\n"})
        self.assertIn("i/crlf", _git(self.repo, "ls-files", "--eol", "app.txt"))
        edited.write_bytes(b"changed\r\n")
        self.round_trip("--path", "app.txt")
        self.assertEqual(b"changed\r\n", edited.read_bytes())

    def test_path_typed_in_another_accent_form_copies_the_file_it_opens(self):
        # Composed on disk, typed decomposed.
        upper, lower = "Caf\u00e9.zz", "caf\u00e9.zz"
        (self.repo / ".git/info/exclude").write_text("*.zz\n")
        self.write(upper, "UP\n")
        if (self.repo / lower).exists():
            self.skipTest("needs a case-sensitive filesystem")
        if not (self.repo / unicodedata.normalize("NFD", upper)).exists():
            self.skipTest("needs a filesystem that ignores accent form")
        self.write("app.txt", "edited\n")
        for hard_linked in (False, True):
            if hard_linked:
                (self.repo / lower).unlink()
                os.link(self.repo / upper, self.repo / lower)
            else:
                self.write(lower, "low\n")
            for name in (upper, lower):
                with self.subTest(name=name, hard_linked=hard_linked):
                    data = self.backup("--path", unicodedata.normalize("NFD", name))
                    self.assertEqual([name], data["copied"])
                    fresh = self.fresh()
                    self.assert_restores(fresh, _git_state(self.repo))
                    self.assertEqual([name], [path.name for path in fresh.glob("*.zz")])
                    self.assertEqual(
                        (self.repo / name).read_bytes(), (fresh / name).read_bytes()
                    )

    def test_hard_link_with_another_case_is_not_overwritten(self):
        self.commit(**{"Name.txt": "base\n"})
        if (self.repo / "NAME.TXT").exists():
            self.skipTest("needs a case-sensitive filesystem")
        _git(self.repo, "mv", "Name.txt", "name.txt")
        self.write("name.txt", "changed\n")
        self.backup()
        fresh = self.fresh()
        os.link(fresh / "Name.txt", fresh / "name.txt")
        self.assertEqual(["name.txt"], self.assert_refused(fresh)["file_conflicts"])

    def test_backup_from_before_this_change_restores(self):
        self.write("app.txt", "edited\n")
        _git(self.repo, "mv", "app.txt", "moved.txt")
        self.write("ita.txt", "i\n")
        _git(self.repo, "add", "-N", "ita.txt")
        state = _git_state(self.repo)
        self.backup()
        # Earlier versions wrote renames and abbreviated object ids.
        for name, arg in (("head", "HEAD"), ("cached", "--cached")):
            patch = _git(self.repo, "diff", "--binary", "-M", arg) + "\n"
            (self.dest / f"{name}.patch").write_text(patch)
        self.assert_restores(self.fresh(), state)

    # Submodules.

    def test_submodule_changes_restore_into_fresh_worktree(self):
        _, new = self.add_submodule()
        sub = self.repo / "sub"

        def bump():
            _git(sub, "checkout", "-q", new)
            _git(self.repo, "add", "sub")

        def remove():
            _git(self.repo, "rm", "-qf", "sub")

        def replace_with_file():
            remove()
            self.write("sub", "file\n")
            _git(self.repo, "add", "sub")

        def replace_with_directory():
            remove()
            self.write("sub/f", "file\n")
            _git(self.repo, "add", "sub/f")

        for change in (bump, remove, replace_with_file, replace_with_directory):
            with self.subTest(change.__name__):
                change()
                state = _git_state(self.repo)
                self.backup()
                self.assert_restores(self.fresh(), state)
                _git(self.repo, "reset", "-q", "--hard")
                _git(self.repo, "submodule", "update", "-q", "--init", "--force")

    def test_tracked_content_replaced_by_submodule_restores(self):
        lib = self.root / "lib"
        _init_repo(lib)
        # app.txt also exists in the submodule.
        self.commit(**{"dir/app.txt": "1\n", "dir/b": "2\n", "file": "3\n"})
        for removed, sub in (("dir", "dir"), ("file", "file/sub")):
            with self.subTest(sub=sub):
                _git(self.repo, "rm", "-rq", removed)
                _git(self.repo, "-c", "protocol.file.allow=always",
                     "submodule", "add", "-q", str(lib), sub)
                state = _git_state(self.repo)
                self.assertEqual([], self.backup()["copied"])
                fresh = self.fresh()
                self.assert_restores(fresh, state)
                _git(fresh, "-c", "protocol.file.allow=always",
                     "submodule", "update", "-q", "--init")
                self.assertEqual("line1\n", (fresh / sub / "app.txt").read_text())
                self.assertEqual(state, _git_state(fresh))
                _git(self.repo, "rm", "-qf", sub)
                _git(self.repo, "reset", "-q", "--hard")

    def test_populated_submodule_that_cannot_match_is_refused(self):
        old, new = self.add_submodule()
        sub = self.repo / "sub"
        _git(sub, "checkout", "-q", new)
        _git(self.repo, "add", "sub")
        self.backup()
        _git(self.repo, "reset", "-q", "--hard")
        _git(sub, "checkout", "-q", old)
        self.assertEqual(["sub"], self.assert_refused(self.repo)["file_conflicts"])

        _git(self.repo, "rm", "-q", "sub")
        self.backup()
        _git(self.repo, "reset", "-q", "--hard")
        _git(self.repo, "submodule", "update", "-q", "--init")
        self.assertEqual(["sub"], self.assert_refused(self.repo)["file_conflicts"])

    def test_submodule_removed_from_index_but_kept_restores(self):
        self.add_submodule()
        _git(self.repo, "rm", "-q", "--cached", "sub")
        state = _git_state(self.repo)
        self.backup()
        _git(self.repo, "reset", "-q")
        self.assert_restores(self.repo, state)
        self.assert_restores(self.fresh(), state)

    # A refused restore changes nothing.

    def staged_and_unstaged_backup(self) -> None:
        self.write("app.txt", "staged\n")
        _git(self.repo, "add", "app.txt")
        self.write("app.txt", "unstaged\n")
        self.write("note.txt", "note\n")
        self.backup()

    def test_other_tracked_changes_are_refused(self):
        self.commit(**{"other.txt": "o\n"})
        self.staged_and_unstaged_backup()
        for edit in ("app.txt", "other.txt"):
            for stage in (False, True):
                with self.subTest(edit=edit, stage=stage):
                    fresh = self.fresh()
                    self.write(edit, "local\n", fresh)
                    if stage:
                        _git(fresh, "add", edit)
                    data = self.assert_refused(fresh)
                    self.assertTrue(data["patches"]["cached"].startswith("conflict:"))

    def test_bad_worktree_patch_leaves_staged_patch_unapplied(self):
        self.staged_and_unstaged_backup()
        patch = self.dest / "head.patch"
        patch.write_text(patch.read_text().replace("-line1", "-other"))
        data = self.assert_refused(self.fresh())
        self.assertTrue(data["patches"]["head"].startswith("conflict:"))

    def test_held_index_lock_changes_nothing(self):
        self.write("app.txt", "edited\n")
        self.write("new.txt", "n\n")
        self.write("note.txt", "note\n")
        _git(self.repo, "add", "-N", "new.txt")
        for stage in (False, True):
            with self.subTest(stage=stage):
                if stage:
                    _git(self.repo, "add", "app.txt")
                state = _git_state(self.repo)
                self.backup()
                fresh = self.fresh()
                lock = Path(_git(fresh, "rev-parse", "--absolute-git-dir")) / "index.lock"
                lock.touch()
                self.assert_refused(fresh)
                lock.unlink()
                self.assert_restores(fresh, state)

    def test_expected_head_cannot_override_recorded_head(self):
        self.staged_and_unstaged_backup()
        fresh = self.fresh()
        _git(fresh, "commit", "-q", "--allow-empty", "-m", "next")
        head = _git(fresh, "rev-parse", "HEAD")
        before = _snapshot(fresh)
        code, data = _run_script(
            "restore", "--repo", str(fresh), "--src", str(self.dest), "--expected-head", head
        )
        self.assertEqual(1, code, data)
        self.assertEqual(before, _snapshot(fresh))

    def test_obstructions_are_refused(self):
        self.commit(**{".gitignore": "*.ign\n", "d/f": "f\n", "blob": "b\n"})
        self.write("new.ign", "backup\n")
        self.write("deep/er/new.txt", "backup\n")
        _git(self.repo, "rm", "-rq", "d", "blob")
        self.write("d", "file\n")
        self.write("blob/inner", "x\n")
        _git(self.repo, "add", "-f", "new.ign", "deep", "d", "blob")
        self.write("note.txt", "note\n")
        self.backup()
        outside = self.root / "outside"
        outside.mkdir()

        def symlink(rel):
            return lambda repo: os.symlink(str(outside), repo / rel)

        cases = {
            "ignored file": (lambda r: self.write("new.ign", "local\n", r), "new.ign"),
            "directory": (lambda r: self.write("new.ign/x", "local\n", r), "new.ign"),
            "symlink": (symlink("new.ign"), "new.ign"),
            "parent file": (lambda r: self.write("deep", "local\n", r), "deep/er/new.txt"),
            "parent symlink": (symlink("deep"), "deep/er/new.txt"),
            "ignored in replaced directory": (lambda r: self.write("d/x.ign", "l\n", r), "d"),
            "copied file": (lambda r: self.write("note.txt", "local\n", r), "note.txt"),
            "copied file directory": (lambda r: self.write("note.txt/x", "l\n", r), "note.txt"),
        }
        for name, (obstruct, path) in cases.items():
            with self.subTest(name):
                fresh = self.fresh()
                obstruct(fresh)
                self.assertEqual([path], self.assert_refused(fresh)["file_conflicts"])
                self.assertEqual([], os.listdir(outside))

        with self.subTest("empty directories do not conflict"):
            fresh = self.fresh()
            (fresh / "note.txt/a/b").mkdir(parents=True)
            (fresh / "d/a/b").mkdir(parents=True)
            self.assert_restores(fresh, _git_state(self.repo))

    def test_file_at_staged_then_deleted_path_is_refused(self):
        self.commit(**{"old.txt": "content\n", "tracked.txt": "1\n"})
        for kind in ("AD", "RD"):
            self.write("tracked.txt", "2\n")
            self.write("note.txt", "note\n")
            if kind == "AD":
                self.write("gone.txt", "content\n")
                _git(self.repo, "add", "gone.txt")
            else:
                _git(self.repo, "mv", "old.txt", "gone.txt")
            (self.repo / "gone.txt").unlink()
            self.assertIn(f"{kind} ", _git(self.repo, "status", "--porcelain"))
            state = _git_state(self.repo)
            self.backup()
            for obstruction in ("untracked", "ignored", "identical"):
                with self.subTest(kind=kind, obstruction=obstruction):
                    ignored = "gone.txt\n" if obstruction == "ignored" else ""
                    self.write(".git/info/exclude", ignored)
                    fresh = self.fresh()
                    text = "content\n" if obstruction == "identical" else "local\n"
                    path = self.write("gone.txt", text, fresh)
                    self.assertEqual(["gone.txt"], self.assert_refused(fresh)["file_conflicts"])
                    path.unlink()
                    self.assert_restores(fresh, state)
            _git(self.repo, "reset", "-q", "--hard")

    def test_copied_file_differing_only_in_executable_bit_conflicts(self):
        path = self.write("tool.sh", "x\n")
        os.chmod(path, 0o755)
        self.backup()
        os.chmod(path, 0o644)
        self.assertEqual(["tool.sh"], self.assert_refused(self.repo)["file_conflicts"])

    def test_untracked_only_backup_restores_over_other_work(self):
        self.write("note.txt", "note\n")
        self.backup()
        (self.repo / "note.txt").unlink()
        self.commit(**{"next.txt": "n\n"})
        self.write("app.txt", "local edit\n")
        code, data = self.restore(self.repo)
        self.assertEqual(0, code, data)
        self.assertEqual("note\n", (self.repo / "note.txt").read_text())
        self.assertEqual("local edit\n", (self.repo / "app.txt").read_text())


if __name__ == "__main__":
    unittest.main()
