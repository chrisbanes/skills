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
            self.assertEqual("applied", res["patches"]["head"])
            self.assertIn(".scratch/sub/identical.txt", res["skipped_files"])
            self.assertIn(".scratch/sub/different.txt", res["file_conflicts"])
            self.assertIn(".scratch/sub/missing.txt", res["file_conflicts"])
            self.assertIn(".scratch/internal_link/missing.txt", res["file_conflicts"])
            self.assertIn(".scratch/after.txt", res["restored_files"])
            self.assertFalse((outside / "missing.txt").exists())
            self.assertEqual("local\n", (outside / "different.txt").read_text(encoding="utf-8"))
            self.assertFalse((repo / "real_dir/missing.txt").exists())
            self.assertEqual("later\n", (repo / ".scratch/after.txt").read_text(encoding="utf-8"))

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


if __name__ == "__main__":
    unittest.main()
