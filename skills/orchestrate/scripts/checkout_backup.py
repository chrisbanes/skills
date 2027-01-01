#!/usr/bin/env python3
"""Back up or restore checkout scratch files and binary git patches.

Used by orchestrate before settling a thread (backup) and when resuming a
stopped task lead (restore). Standard-library only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Dict, List, NamedTuple, Optional, Set, Tuple


DEFAULT_SCRATCH_ROOTS = (".scratch",)
FILES_SUBDIR = "files"
GIT_ENV_STRIP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_DIFF_OPTS",
)
ABSENT = "000000"
GITLINK = "160000"
# Pin everything that could make a patch lossy or impossible to apply.
DIFF_ARGS = (
    "-c",
    "color.ui=never",
    "diff",
    "--no-ext-diff",
    "--no-textconv",
    "--no-renames",
    "--no-relative",
    "--ignore-submodules=none",
)
PATCH_ARGS = (
    *DIFF_ARGS,
    "--src-prefix=a/",
    "--dst-prefix=b/",
    "--binary",
    "--full-index",
    "--unified=3",
    "--submodule=short",
    "--ita-invisible-in-index",
)
APPLY_CACHED = ("apply", "--cached", "--whitespace=nowarn", "--no-ignore-whitespace")


def _clean_git_env() -> Dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in GIT_ENV_STRIP}


def _git(
    repo: Path,
    *args: str,
    check: bool = True,
    index: Optional[Path] = None,
    stdin: Optional[bytes] = None,
) -> subprocess.CompletedProcess:
    env = _clean_git_env()
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        check=check,
        env=env,
        input=stdin,
    )


def _split_z(data: bytes) -> List[str]:
    return [os.fsdecode(raw) for raw in data.split(b"\0") if raw]


def _head_sha(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.decode("utf-8").strip()


def _validate_relative(rel_str: str) -> Path:
    rel = Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts or not rel_str:
        raise ValueError(f"path must be checkout-relative: {rel_str}")
    return rel


def _symlink_parent(root: Path, rel: Path) -> Optional[Path]:
    current = root
    for part in rel.parts[:-1]:
        current = current / part
        if current.is_symlink():
            return current
    return None


def _ensure_contained_path(
    root: Path,
    rel: Path,
    *,
    allow_leaf_symlink: bool = False,
) -> Path:
    symlink_parent = _symlink_parent(root, rel)
    if symlink_parent is not None:
        raise ValueError(f"refusing to traverse symlinked parent: {symlink_parent}")
    target = root / rel
    if not allow_leaf_symlink and target.is_symlink():
        raise ValueError(f"refusing to write through symlink: {target}")
    return target


def _normalize_repo_rel(repo: Path, rel: Path) -> Path:
    if not rel.parts:
        return rel
    resolved_parent = Path(os.path.realpath(repo / rel.parent))
    if resolved_parent == repo or repo in resolved_parent.parents:
        return resolved_parent.relative_to(repo) / rel.name
    return rel


def _write_bytes_contained(root: Path, rel: Path, data: bytes) -> Path:
    target = _ensure_contained_path(root, rel, allow_leaf_symlink=False)
    target.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(target, flags, 0o666)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
    return target


def _write_manifest(dest: Path, manifest: Dict[str, object]) -> None:
    data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    target = _ensure_contained_path(dest, Path("manifest.json"))
    # A read-only manifest from an earlier backup must still be invalidated.
    if target.is_file() and not os.access(target, os.W_OK):
        target.chmod(0o644)
    _write_bytes_contained(dest, Path("manifest.json"), data)


def _copy_entry(
    src_root: Path,
    dst_root: Path,
    rel: Path,
    *,
    containment_root: Optional[Path] = None,
) -> str:
    root = containment_root or dst_root
    rel_from_root = (dst_root / rel).relative_to(root)
    dst = _ensure_contained_path(root, rel_from_root, allow_leaf_symlink=True)
    src = src_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(dst):
        dst.unlink()
    if src.is_symlink():
        os.symlink(os.readlink(src), dst)
    else:
        shutil.copy2(src, dst)
    return rel.as_posix()


def _entries_identical(src: Path, dst: Path) -> bool:
    if src.is_symlink() or dst.is_symlink():
        return src.is_symlink() and dst.is_symlink() and os.readlink(src) == os.readlink(dst)
    if not (src.is_file() and dst.is_file()):
        return False
    if (src.stat().st_mode ^ dst.stat().st_mode) & stat.S_IXUSR:
        return False
    return filecmp.cmp(str(src), str(dst), shallow=False)


class Change(NamedTuple):
    old_mode: str
    new_mode: str
    new_oid: str


class TrackedState(NamedTuple):
    """Everything git tracks about a checkout, relative to its HEAD."""

    cached: bytes
    head: bytes
    intent_to_add: Set[str]


def _index_statuses(repo: Path, ita_flag: str) -> Set[Tuple[str, str]]:
    out = _git(repo, *DIFF_ARGS, "--cached", "--name-status", "-z", ita_flag).stdout
    fields = _split_z(out)
    return set(zip(fields[1::2], fields[::2]))


def _intent_to_add(repo: Path) -> Set[str]:
    visible = _index_statuses(repo, "--ita-visible-in-index")
    invisible = _index_statuses(repo, "--ita-invisible-in-index")
    return {path for path, _ in visible ^ invisible}


def _tracked_state(repo: Path) -> TrackedState:
    return TrackedState(
        cached=_git(repo, *PATCH_ARGS, "--cached").stdout,
        head=_git(repo, *PATCH_ARGS, "HEAD").stdout,
        intent_to_add=_intent_to_add(repo),
    )


def _path_key(path: str) -> str:
    return unicodedata.normalize("NFC", path).casefold()


def _same_entry(repo: Path, a: str, b: str) -> bool:
    """True when two spellings name one entry on a case-insensitive filesystem."""
    if _path_key(a) != _path_key(b):
        return False
    try:
        return os.path.samestat(os.lstat(repo / a), os.lstat(repo / b))
    except OSError:
        return False


def _is_real_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _refuse_unrestorable(repo: Path, intent_to_add: Set[str]) -> None:
    if _git(repo, "ls-files", "-u", "-z").stdout:
        raise ValueError("cannot back up an unmerged index; resolve the conflicts first")
    status = _git(
        repo,
        "status",
        "--porcelain=v2",
        "-z",
        "--no-renames",
        "--untracked-files=normal",
        "--ignore-submodules=none",
    ).stdout
    for entry in _split_z(status):
        if not entry.startswith("1 "):
            continue
        _, xy, _, _, index_mode, worktree_mode, _, _, path = entry.split(" ", 8)
        if xy[1] != "." and GITLINK in (index_mode, worktree_mode):
            raise ValueError(f"cannot back up unstaged submodule changes: {path}")
    for path in sorted(intent_to_add):
        target = repo / path
        if not os.path.lexists(target) or _is_real_dir(target):
            raise ValueError(f"cannot back up intent-to-add path without a file: {path}")


def _parents(rel: str) -> List[str]:
    """Checkout-relative ancestors of a path, outermost first."""
    return [parent.as_posix() for parent in reversed(PurePosixPath(rel).parents)][1:]


def _disk_spelling(repo: Path, rel: str) -> str:
    """The name an existing path has on disk; case can differ from git's."""
    found = ""
    for part in PurePosixPath(rel).parts:
        prefix = f"{found}/" if found else ""
        names = os.listdir(repo / found)
        if part not in names:
            part = next((n for n in names if _same_entry(repo, prefix + part, prefix + n)), part)
        found = prefix + part
    spelling = unicodedata.normalize("NFC", found)
    return rel if spelling == unicodedata.normalize("NFC", rel) else spelling


def _kept_after_index_removal(repo: Path) -> List[str]:
    """Paths removed from the index but still on disk, ignored or not."""
    statuses = _index_statuses(repo, "--ita-visible-in-index")
    added = {_path_key(path): path for path, status in statuses if status == "A"}
    stage = _split_z(_git(repo, "ls-files", "--stage", "-z").stdout)
    gitlinks = [entry.split("\t", 1)[1] for entry in stage if entry.startswith(GITLINK)]
    gitlinks_by_key = {_path_key(path): path for path in gitlinks}
    kept = []
    for path, status in sorted(statuses):
        target = repo / path
        if (
            status != "D"
            or not os.path.lexists(target)
            or _symlink_parent(repo, Path(path)) is not None
        ):
            continue
        # After a case-only rename the old spelling still resolves to the new file.
        if _same_entry(repo, path, added.get(_path_key(path), "")):
            continue
        # Content that a submodule now owns is not the removed path.
        if any(
            _same_entry(repo, parent, gitlinks_by_key.get(_path_key(parent), ""))
            for parent in _parents(path)
        ):
            continue
        # A directory is only the removed path when it is a submodule kept on disk.
        if _is_real_dir(target) and not os.path.lexists(target / ".git"):
            continue
        kept.append(_disk_spelling(repo, path))
    return kept


def backup(
    repo: Path,
    dest: Path,
    extra_paths: List[str],
    include_untracked: bool,
) -> Dict[str, object]:
    repo = repo.resolve()
    dest = dest.resolve()
    if dest == repo or repo in dest.parents:
        raise ValueError("backup destination must be outside the checkout")

    # Invalidate any earlier backup first, so a failed or killed one cannot restore.
    _write_manifest(dest, {"ok": False, "error": "backup did not complete"})

    head = _head_sha(repo)
    files_root = _ensure_contained_path(dest, Path(FILES_SUBDIR), allow_leaf_symlink=False)
    _ensure_contained_path(dest, Path("head.patch"), allow_leaf_symlink=False)
    _ensure_contained_path(dest, Path("cached.patch"), allow_leaf_symlink=False)

    # Refuse unrestorable state before copying anything to the destination.
    _refuse_unrestorable(repo, _intent_to_add(repo))
    state = _tracked_state(repo)
    kept = _kept_after_index_removal(repo)

    copied: List[str] = []
    seen = set()

    def copy_target(rel_str: str) -> None:
        rel = _normalize_repo_rel(repo, _validate_relative(rel_str))
        target = repo / rel
        if not os.path.lexists(target):
            return
        if target.is_symlink() or target.is_file():
            key = rel.as_posix()
            if key not in seen:
                seen.add(key)
                copied.append(_copy_entry(repo, files_root, rel, containment_root=dest))
        elif target.is_dir():
            for root_dir, dirnames, filenames in os.walk(target, followlinks=False):
                dirnames.sort()
                filenames.sort()
                root_path = Path(root_dir)
                # Copy directory symlinks as symlinks instead of descending.
                kept_dirs: List[str] = []
                for dname in dirnames:
                    dpath = root_path / dname
                    if dpath.is_symlink():
                        drel = dpath.relative_to(repo)
                        key = drel.as_posix()
                        if key not in seen:
                            seen.add(key)
                            copied.append(
                                _copy_entry(repo, files_root, drel, containment_root=dest)
                            )
                    else:
                        kept_dirs.append(dname)
                dirnames[:] = kept_dirs
                for fname in filenames:
                    fpath = root_path / fname
                    frel = fpath.relative_to(repo)
                    key = frel.as_posix()
                    if key not in seen:
                        seen.add(key)
                        copied.append(
                            _copy_entry(repo, files_root, frel, containment_root=dest)
                        )

    for root_name in DEFAULT_SCRATCH_ROOTS:
        copy_target(root_name)
    for extra in extra_paths:
        copy_target(extra)

    if include_untracked:
        out = _git(repo, "ls-files", "--others", "--exclude-standard", "-z").stdout
        for path in _split_z(out):
            copy_target(path)
    # The worktree patch deletes these, so only a copy can bring them back.
    for path in kept:
        copy_target(path)

    patches: Dict[str, str] = {}
    for name, patch_bytes in (("head", state.head), ("cached", state.cached)):
        if patch_bytes:
            patch_path = _write_bytes_contained(dest, Path(f"{name}.patch"), patch_bytes)
            patches[name] = patch_path.as_posix()

    manifest = {
        "ok": True,
        "checkout": repo.as_posix(),
        "head": head,
        "dest": dest.as_posix(),
        "files_dir": FILES_SUBDIR,
        "copied": copied,
        "patches": patches,
    }
    _write_manifest(dest, manifest)
    return manifest


class TrackedPlan:
    """The index and worktree a backup describes, built in throwaway indexes."""

    def __init__(self, repo: Path, tmp: Path, patch_paths: Dict[str, Path]) -> None:
        self.repo = repo
        self.patch_paths = patch_paths
        self.scratch_index = tmp / "scratch"
        self.indexes = {name: tmp / name for name in ("cached", "head")}
        self.errors: Dict[str, str] = {}
        for name, index in self.indexes.items():
            _git(repo, "read-tree", "HEAD", index=index)
            if name in patch_paths:
                proc = _git(
                    repo, *APPLY_CACHED, str(patch_paths[name]), check=False, index=index
                )
                if proc.returncode != 0:
                    detail = proc.stderr.decode("utf-8", errors="replace").strip()
                    self.errors[name] = f"conflict: {detail}"

    def expected_state(self) -> TrackedState:
        # Regenerating the patches keeps equality independent of the git version
        # and config that produced the saved ones.
        diffs = {
            name: _git(self.repo, *PATCH_ARGS, "--cached", index=index).stdout
            for name, index in self.indexes.items()
        }
        # `git diff HEAD` covers only paths with an index entry, so one missing from
        # the staged content can only be intent-to-add.
        paths = {
            name: set(_split_z(_git(self.repo, "ls-files", "-z", index=index).stdout))
            for name, index in self.indexes.items()
        }
        return TrackedState(diffs["cached"], diffs["head"], paths["head"] - paths["cached"])

    def worktree_changes(self) -> Dict[str, Change]:
        out = _git(
            self.repo,
            *DIFF_ARGS,
            "--cached",
            "--raw",
            "--no-abbrev",
            "-z",
            index=self.indexes["head"],
        ).stdout
        fields = _split_z(out)
        changes = {}
        for meta, path in zip(fields[::2], fields[1::2]):
            old_mode, new_mode, _, new_oid, _ = meta[1:].split(" ")
            changes[path] = Change(old_mode, new_mode, new_oid)
        return changes

    def update_worktree(self, dry_run: bool) -> Optional[str]:
        """Move a worktree that matches HEAD to the planned one; return any error."""
        tree = _git(self.repo, "write-tree", index=self.indexes["head"]).stdout.decode().strip()
        _git(self.repo, "read-tree", "HEAD", index=self.scratch_index)
        _git(
            self.repo, "update-index", "-q", "--refresh", check=False, index=self.scratch_index
        )
        # Not `git apply`: it rejects case-only renames on case-insensitive filesystems.
        proc = _git(
            self.repo,
            "read-tree",
            *(["-n"] if dry_run else []),
            "-m",
            "-u",
            "--no-recurse-submodules",
            "HEAD",
            tree,
            check=False,
            index=self.scratch_index,
        )
        if proc.returncode != 0:
            return proc.stderr.decode("utf-8", errors="replace").strip()
        return None

    def apply(self, intent_to_add: Set[str]) -> None:
        # The index goes first: a held index.lock then fails before any write.
        if "cached" in self.patch_paths:
            _git(self.repo, *APPLY_CACHED, str(self.patch_paths["cached"]))
        elif intent_to_add:
            # Needs files on disk, so prove the index is writable with a no-op write.
            _git(self.repo, "read-tree", "-m", "HEAD")
        error = self.update_worktree(dry_run=False)
        if error:
            raise ValueError(f"worktree update failed: {error}")
        if intent_to_add:
            _git(
                self.repo,
                "--literal-pathspecs",
                "add",
                "-N",
                "-f",
                "--pathspec-from-file=-",
                "--pathspec-file-nul",
                stdin=b"\0".join(os.fsencode(path) for path in sorted(intent_to_add)),
            )


def _submodule_matches(path: Path, oid: str) -> bool:
    head = _git(path, "rev-parse", "HEAD", check=False)
    status = _git(
        path,
        "status",
        "--porcelain",
        "--untracked-files=normal",
        "--ignore-submodules=none",
        check=False,
    )
    return (
        head.returncode == 0
        and head.stdout.decode().strip() == oid
        and status.returncode == 0
        and not status.stdout
    )


def _matches_change(repo: Path, src: Path, rel: str, change: Change) -> bool:
    """True when git would store `src` as exactly the content the patch writes."""
    if src.is_symlink():
        mode = "120000"
        proc = _git(repo, "hash-object", "--stdin", stdin=os.fsencode(os.readlink(src)))
    elif src.is_file():
        mode = "100755" if src.stat().st_mode & stat.S_IXUSR else "100644"
        proc = _git(repo, "hash-object", "--path", rel, "--", str(src))
    else:
        return False
    return (mode, proc.stdout.decode().strip()) == (change.new_mode, change.new_oid)


def _plan_files(
    repo: Path,
    files_root: Path,
    copied: List[str],
    changes: Dict[str, Change],
) -> Tuple[List[str], List[str], List[str]]:
    """Sort copied files into (to restore, to skip, conflicts) without writing.

    `changes` is what the worktree update will do first; conflicts also name
    anything on disk that it would overwrite or could not reproduce.
    """
    # Tracked files and symlinks that the update takes away.
    leaving = {
        path
        for path, change in changes.items()
        if change.old_mode not in (ABSENT, GITLINK) and change.old_mode[:2] != change.new_mode[:2]
    }
    leaving_by_key = {_path_key(path): path for path in leaving}
    written = {path for path, c in changes.items() if c.new_mode not in (ABSENT, GITLINK)}
    written_parents = {parent for path in written for parent in _parents(path)}
    copied_set = set(copied)

    def leaves(rel: str) -> bool:
        return rel in leaving or _same_entry(repo, rel, leaving_by_key.get(_path_key(rel), ""))

    def remains(rel: str) -> bool:
        """Something other than empty directories is at `rel` after the update."""
        target = repo / rel
        if not os.path.lexists(target) or any(leaves(parent) for parent in _parents(rel)):
            return False
        if _is_real_dir(target):
            return any(remains(f"{rel}/{name}") for name in os.listdir(target))
        return not leaves(rel)

    def blocked(rel: str) -> bool:
        """A file or symlink stands where `rel` needs a directory."""
        for parent in _parents(rel):
            target = repo / parent
            if os.path.lexists(target) and not _is_real_dir(target):
                return not leaves(parent)
        return False

    def uncopied_content(rel: str) -> bool:
        target = repo / rel
        if _is_real_dir(target):
            return any(uncopied_content(f"{rel}/{name}") for name in os.listdir(target))
        return rel not in copied_set

    conflicts: List[str] = []
    for path, change in changes.items():
        target = repo / path
        if change.new_mode == ABSENT:
            # Git leaves a removed submodule's populated directory in place.
            bad = (
                change.old_mode == GITLINK
                and _is_real_dir(target)
                and uncopied_content(path)
            )
        elif blocked(path):
            bad = True
        elif change.new_mode == GITLINK and os.path.lexists(target / ".git"):
            bad = not _submodule_matches(target, change.new_oid)
        else:
            appears = change.old_mode == ABSENT or (
                change.old_mode == GITLINK and change.new_mode != GITLINK
            )
            bad = appears and remains(path)
        if bad:
            conflicts.append(path)

    to_restore: List[str] = []
    skipped: List[str] = []
    for rel in copied:
        src = files_root / rel
        if rel in written:
            matches = _matches_change(repo, src, rel, changes[rel])
            (skipped if matches else conflicts).append(rel)
        elif rel in written_parents or any(parent in written for parent in _parents(rel)):
            conflicts.append(rel)
        elif remains(rel):
            identical = _entries_identical(src, repo / rel)
            (skipped if identical else conflicts).append(rel)
        elif blocked(rel):
            conflicts.append(rel)
        else:
            to_restore.append(rel)
    return to_restore, skipped, list(dict.fromkeys(conflicts))


def restore(
    repo: Path,
    src: Path,
    expected_head: Optional[str],
) -> Dict[str, object]:
    """Reproduce the backed-up state, or refuse and change nothing."""
    repo = repo.resolve()
    src = src.resolve()
    manifest_path = src / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing manifest.json in {src}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("ok") is not True:
        raise ValueError(f"the last backup to {src} did not complete; nothing changed")

    files_subdir = manifest.get("files_dir")
    files_root = (src / files_subdir) if files_subdir else src

    current_head = _head_sha(repo)
    patches = manifest.get("patches", {})
    copied = [_validate_relative(rel).as_posix() for rel in manifest.get("copied", [])]
    result: Dict[str, object] = {
        "ok": False,
        "checkout": repo.as_posix(),
        "head": current_head,
        "restored_files": [],
        "skipped_files": [],
        "file_conflicts": [],
        "missing_files": [],
        "patches": {},
    }

    # Patches only reproduce the state on the commit they were taken from.
    for target_head in (expected_head, manifest.get("head") if patches else None):
        if target_head and current_head != target_head:
            error = f"head_mismatch: expected {target_head}, got {current_head}"
            return {**result, "error": error, "patches": {name: error for name in patches}}

    missing_files = [rel for rel in copied if not os.path.lexists(files_root / rel)]
    if missing_files:
        return {
            **result,
            "error": f"missing captured files in backup: {', '.join(missing_files)}",
            "missing_files": missing_files,
        }

    patch_paths: Dict[str, Path] = {}
    missing_patches: Dict[str, str] = {}
    for name in ("cached", "head"):
        if not patches.get(name):
            continue
        patch_path = Path(patches[name])
        if not patch_path.is_file():
            patch_path = src / f"{name}.patch"
        if patch_path.is_file():
            patch_paths[name] = patch_path
        else:
            missing_patches[name] = f"missing: {patch_path.as_posix()}"
    if missing_patches:
        return {**result, "error": "missing patches in backup", "patches": missing_patches}

    with tempfile.TemporaryDirectory() as tmp:
        plan: Optional[TrackedPlan] = None
        changes: Dict[str, Change] = {}
        expected: Optional[TrackedState] = None
        already_applied = False
        if patch_paths:
            plan = TrackedPlan(repo, Path(tmp), patch_paths)
            if plan.errors:
                return {
                    **result,
                    "error": "patches do not apply; nothing changed",
                    "patches": plan.errors,
                }
            expected = plan.expected_state()
            current = _tracked_state(repo)
            already_applied = current == expected
            if not already_applied:
                if any(current):
                    error = "conflict: checkout has other tracked changes; nothing changed"
                    return {
                        **result,
                        "error": error,
                        "patches": {name: error for name in patch_paths},
                    }
                changes = plan.worktree_changes()

        to_restore, skipped, conflicts = _plan_files(repo, files_root, copied, changes)
        result["skipped_files"] = skipped
        update_error = None
        if plan and not already_applied and not conflicts:
            update_error = plan.update_worktree(dry_run=True)
        if conflicts or update_error:
            status = "already_applied" if already_applied else "conflict: nothing changed"
            return {
                **result,
                "error": update_error or "files in the checkout conflict; nothing changed",
                "file_conflicts": conflicts,
                "patches": {name: status for name in patch_paths},
            }

        if plan and expected and not already_applied:
            plan.apply(expected.intent_to_add)
        # Copies follow the patches, which delete files removed from the index.
        for rel in to_restore:
            if _is_real_dir(repo / rel):
                for empty_dir, _, _ in os.walk(repo / rel, topdown=False):
                    os.rmdir(empty_dir)
            _copy_entry(files_root, repo, Path(rel))
        result["restored_files"] = to_restore
        status = "already_applied" if already_applied else "applied"
        result["patches"] = {name: status for name in patch_paths}

        if plan and _tracked_state(repo) != plan.expected_state():
            result["error"] = "restored state does not match the backup"
            return result

    result["ok"] = True
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_bak = sub.add_parser("backup", help="copy scratch/untracked files and patches")
    p_bak.add_argument("--repo", required=True, type=Path)
    p_bak.add_argument("--dest", required=True, type=Path)
    p_bak.add_argument("--path", action="append", default=[], help="extra checkout-relative path")
    p_bak.add_argument("--no-untracked", action="store_true")

    p_res = sub.add_parser("restore", help="restore copied files and patches idempotently")
    p_res.add_argument("--repo", required=True, type=Path)
    p_res.add_argument("--src", required=True, type=Path)
    p_res.add_argument("--expected-head", default=None)

    args = parser.parse_args()
    try:
        if args.command == "backup":
            result = backup(args.repo, args.dest, args.path, not args.no_untracked)
        else:
            result = restore(args.repo, args.src, args.expected_head)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1

    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
