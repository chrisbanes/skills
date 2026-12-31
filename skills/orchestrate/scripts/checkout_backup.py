#!/usr/bin/env python3
"""Back up or restore checkout scratch files and binary git patches.

Used by orchestrate before settling a thread (backup) and when resuming a
stopped task lead (restore). Standard-library only, Python 3.9+.

Restore accepts only two tracked states: a clean checkout at the captured HEAD
whose diffs are empty and where the saved patches pass `git apply --check`, or
a checkout whose current `--cached` and `HEAD` diffs equal the saved patches
byte for byte (`already_applied`). Targets with unrelated tracked edits are
refused without modification.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set


DEFAULT_SCRATCH_ROOTS = (".scratch",)
FILES_SUBDIR = "files"
APPLY_FLAGS = {
    "cached": ("--whitespace=nowarn", "--cached"),
    "head": ("--whitespace=nowarn",),
}
GIT_ENV_STRIP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
)


def _clean_git_env() -> Dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in GIT_ENV_STRIP}


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        check=check,
        env=_clean_git_env(),
    )


def _head_sha(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.decode("utf-8").strip()


def _validate_relative(rel_str: str) -> Path:
    rel = Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts or not rel_str:
        raise ValueError(f"path must be checkout-relative: {rel_str}")
    return rel


def _has_symlink_parent(root: Path, rel: Path) -> Optional[Path]:
    for parent in reversed(list(rel.parents)[:-1]):
        candidate = root / parent
        if candidate.is_symlink():
            return candidate
    return None


def _copy_entry(src_root: Path, dst_root: Path, rel: Path) -> str:
    for root in (src_root, dst_root):
        link = _has_symlink_parent(root, rel)
        if link is not None:
            raise ValueError(f"refusing to follow symlinked parent: {link}")
    src = src_root / rel
    dst = dst_root / rel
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
    if (os.lstat(src).st_mode ^ os.lstat(dst).st_mode) & 0o100:
        return False
    return filecmp.cmp(str(src), str(dst), shallow=False)


def _nul_paths(repo: Path, *args: str) -> List[str]:
    out = _git(repo, *args, "-z").stdout
    return [raw.decode("utf-8", errors="surrogateescape") for raw in out.split(b"\0") if raw]


def _intent_to_add(repo: Path) -> List[str]:
    return _nul_paths(repo, "diff", "--name-only", "--no-renames", "--diff-filter=A")


def _state_patches(repo: Path) -> Dict[str, bytes]:
    """Return pinned `--cached` and `HEAD` diffs; equal bytes mean equal tracked state."""
    excludes = [f":(exclude,literal){path}" for path in _intent_to_add(repo)]
    diff = (
        "-c",
        "color.ui=never",
        "-c",
        "core.quotepath=false",
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--full-index",
        "--unified=3",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--binary",
    )
    return {
        "cached": _git(repo, *diff, "--cached").stdout,
        "head": _git(repo, *diff, "HEAD", "--", ".", *excludes).stdout,
    }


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

    head = _head_sha(repo)
    files_root = dest / FILES_SUBDIR
    copied: List[str] = []
    seen: Set[str] = set()

    def copy_target(rel_str: str) -> None:
        rel = _validate_relative(rel_str)
        link = _has_symlink_parent(repo, rel)
        if link is not None:
            raise ValueError(f"refusing to follow symlinked parent: {link}")
        target = repo / rel
        if not os.path.lexists(target):
            return
        if target.is_symlink() or target.is_file():
            key = rel.as_posix()
            if key not in seen:
                seen.add(key)
                copied.append(_copy_entry(repo, files_root, rel))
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
                            copied.append(_copy_entry(repo, files_root, drel))
                    else:
                        kept_dirs.append(dname)
                dirnames[:] = kept_dirs
                for fname in filenames:
                    frel = (root_path / fname).relative_to(repo)
                    key = frel.as_posix()
                    if key not in seen:
                        seen.add(key)
                        copied.append(_copy_entry(repo, files_root, frel))

    for root_name in DEFAULT_SCRATCH_ROOTS:
        copy_target(root_name)
    for extra in extra_paths:
        copy_target(extra)

    # Files removed from the index (even if ignored) and intent-to-add files still on disk.
    removed_or_ita = _nul_paths(
        repo, "diff", "--cached", "--name-only", "--no-renames", "--diff-filter=D"
    ) + _intent_to_add(repo)
    for rel_str in removed_or_ita:
        rel = _validate_relative(rel_str)
        if _has_symlink_parent(repo, rel) is not None:
            continue
        target = repo / rel
        if target.is_symlink() or target.is_file():
            copy_target(rel_str)

    if include_untracked:
        for rel_str in _nul_paths(repo, "ls-files", "--others", "--exclude-standard"):
            copy_target(rel_str)

    patches: Dict[str, str] = {}
    for name, patch_bytes in _state_patches(repo).items():
        if patch_bytes:
            dest.mkdir(parents=True, exist_ok=True)
            patch_path = dest / f"{name}.patch"
            patch_path.write_bytes(patch_bytes)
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
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def _plan_patches(repo: Path, saved: Dict[str, Path]) -> str:
    """Accept only an exact captured tracked state or a clean checkout passing --check."""
    current = _state_patches(repo)
    expected = {
        name: saved[name].read_bytes() if name in saved else b""
        for name in current
    }
    if current == expected:
        return "already_applied"
    if any(current.values()):
        return "conflict: checkout has tracked changes that are not the captured ones"
    for name, path in saved.items():
        proc = _git(repo, "apply", "--check", *APPLY_FLAGS[name], str(path), check=False)
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            return f"conflict: {name}: {err}"
    return "apply"


def _patch_paths(repo: Path, patch_path: Path) -> List[Path]:
    """Return paths touched by a patch via `git apply --numstat -z`."""
    out = _git(repo, "apply", "--whitespace=nowarn", "--numstat", "-z", str(patch_path)).stdout
    paths: List[Path] = []
    for raw in out.split(b"\0"):
        if not raw:
            continue
        fields = raw.decode("utf-8", errors="surrogateescape").split("\t", 2)
        if len(fields) == 3 and fields[2]:
            paths.append(_validate_relative(fields[2]))
    return paths


def _held_by_head(repo: Path, rel: Path, tracked: Set[str]) -> bool:
    """Whether everything occupying rel in a clean checkout is tracked in HEAD."""
    for parent in reversed(list(rel.parents)[:-1]):
        candidate = repo / parent
        if candidate.is_symlink() or candidate.is_file():
            return parent.as_posix() in tracked
    dst = repo / rel
    if dst.is_symlink() or not dst.is_dir():
        return rel.as_posix() in tracked
    for root_dir, dirnames, filenames in os.walk(dst, followlinks=False):
        root_path = Path(root_dir)
        links = [d for d in dirnames if (root_path / d).is_symlink()]
        entries = [(root_path / name).relative_to(repo).as_posix() for name in filenames + links]
        if not dirnames and not filenames:
            if root_path.relative_to(repo).as_posix() not in tracked:
                return False
        elif not tracked.issuperset(entries):
            return False
    return True


def restore(
    repo: Path,
    src: Path,
    expected_head: Optional[str],
) -> Dict[str, object]:
    repo = repo.resolve()
    src = src.resolve()
    manifest_path = src / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing manifest.json in {src}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    files_subdir = manifest.get("files_dir")
    files_root = (src / files_subdir) if files_subdir else src

    current_head = _head_sha(repo)
    target_head = expected_head or manifest.get("head")
    patches = manifest.get("patches", {})
    copied_list = list(manifest.get("copied", []))

    # Validate head before touching any files in the checkout.
    if (expected_head or patches) and target_head and current_head != target_head:
        patch_results = {
            name: f"head_mismatch: expected {target_head}, got {current_head}"
            for name in patches
        }
        return {
            "ok": False,
            "checkout": repo.as_posix(),
            "head": current_head,
            "error": f"head_mismatch: expected {target_head}, got {current_head}",
            "restored_files": [],
            "skipped_files": [],
            "file_conflicts": [],
            "missing_files": [],
            "patches": patch_results,
        }

    # Validate backup completeness before mutating the checkout.
    copied_rels: List[Path] = []
    missing_files: List[str] = []
    for rel_str in copied_list:
        rel = _validate_relative(rel_str)
        copied_rels.append(rel)
        if not os.path.lexists(files_root / rel):
            missing_files.append(rel.as_posix())
    if missing_files:
        return {
            "ok": False,
            "checkout": repo.as_posix(),
            "head": current_head,
            "error": f"missing captured files in backup: {', '.join(missing_files)}",
            "restored_files": [],
            "skipped_files": [],
            "file_conflicts": [],
            "missing_files": missing_files,
            "patches": {},
        }

    # Decide everything before changing anything so a refusal leaves the checkout untouched.
    patch_results: Dict[str, str] = {}
    saved: Dict[str, Path] = {}
    for name in ("cached", "head"):
        patch_str = patches.get(name)
        if not patch_str:
            continue
        path = Path(patch_str)
        resolved = path if path.is_file() else src / f"{name}.patch"
        if not resolved.is_file():
            patch_results[name] = f"missing: {resolved.as_posix()}"
        else:
            saved[name] = resolved

    plan: Optional[str] = None
    if not patch_results:
        plan = _plan_patches(repo, saved)
        if saved:
            patch_results = dict.fromkeys(saved, plan)

    applying = bool(saved) and plan == "apply"
    tracked = set(_nul_paths(repo, "ls-tree", "-r", "--name-only", "HEAD")) if applying else set()

    file_conflicts: List[str] = []
    head_patch_rels = _patch_paths(repo, saved["head"]) if applying and "head" in saved else []
    for rel in head_patch_rels:
        dst = repo / rel
        blocked_parent = any(
            (repo / parent).is_symlink() or (repo / parent).is_file()
            for parent in reversed(list(rel.parents)[:-1])
        )
        free = not blocked_parent and not os.path.lexists(dst)
        if not free and not _held_by_head(repo, rel, tracked):
            file_conflicts.append(rel.as_posix())
    for rel in copied_rels:
        dst = repo / rel
        blocked_parent = any(
            (repo / parent).is_symlink() or (repo / parent).is_file()
            for parent in reversed(list(rel.parents)[:-1])
        )
        free = not blocked_parent and (
            not os.path.lexists(dst) or _entries_identical(files_root / rel, dst)
        )
        if not free and not (applying and _held_by_head(repo, rel, tracked)):
            if rel.as_posix() not in file_conflicts:
                file_conflicts.append(rel.as_posix())

    patches_ok = plan in ("apply", "already_applied")
    ok = patches_ok and not file_conflicts
    restored_files: List[str] = []
    skipped_files: List[str] = []
    if ok:
        if applying:
            for name in ("cached", "head"):
                if name in saved:
                    _git(repo, "apply", *APPLY_FLAGS[name], str(saved[name]), check=True)
                    patch_results[name] = "applied"
        for rel in copied_rels:
            if _entries_identical(files_root / rel, repo / rel):
                skipped_files.append(rel.as_posix())
            else:
                restored_files.append(_copy_entry(files_root, repo, rel))

    result: Dict[str, object] = {
        "ok": ok,
        "checkout": repo.as_posix(),
        "head": current_head,
        "restored_files": restored_files,
        "skipped_files": skipped_files,
        "file_conflicts": file_conflicts,
        "missing_files": missing_files,
        "patches": patch_results,
    }
    if not ok and not saved and plan and plan.startswith("conflict:"):
        result["error"] = plan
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
