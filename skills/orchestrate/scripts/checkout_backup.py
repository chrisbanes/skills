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
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional


DEFAULT_SCRATCH_ROOTS = (".scratch",)
FILES_SUBDIR = "files"
GIT_ENV_STRIP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
)
DIFF_HEADER_RE = re.compile(r"^diff --git a/(.+?) b/(.+)$")
NEW_MODE_RE = re.compile(r"^new mode ([0-7]{6})$")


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
    return filecmp.cmp(str(src), str(dst), shallow=False)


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
    files_root = _ensure_contained_path(dest, Path(FILES_SUBDIR), allow_leaf_symlink=False)
    _ensure_contained_path(dest, Path("manifest.json"), allow_leaf_symlink=False)
    _ensure_contained_path(dest, Path("head.patch"), allow_leaf_symlink=False)
    _ensure_contained_path(dest, Path("cached.patch"), allow_leaf_symlink=False)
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
        for raw in out.split(b"\0"):
            if raw:
                copy_target(raw.decode("utf-8"))

    patches: Dict[str, str] = {}
    diff_common = (
        "-c",
        "color.ui=never",
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--binary",
    )
    for name, diff_args in (
        ("head", (*diff_common, "HEAD")),
        ("cached", (*diff_common, "--cached")),
    ):
        patch_bytes = _git(repo, *diff_args).stdout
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
    _write_bytes_contained(
        dest,
        Path("manifest.json"),
        (json.dumps(manifest, indent=2) + "\n").encode("utf-8"),
    )
    return manifest


def _patch_new_modes(patch_path: Path) -> Dict[str, int]:
    """Return {path: expected_mode} for any `new mode` stanzas in the patch."""
    modes: Dict[str, int] = {}
    current_path: Optional[str] = None
    for line in patch_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m_hdr = DIFF_HEADER_RE.match(line)
        if m_hdr:
            current_path = m_hdr.group(2)
            continue
        if current_path is not None:
            m_mode = NEW_MODE_RE.match(line)
            if m_mode:
                modes[current_path] = int(m_mode.group(1), 8)
    return modes


def _modes_match(repo: Path, modes: Dict[str, int], cached: bool) -> bool:
    for rel_str, expected_mode in modes.items():
        if cached:
            proc = _git(repo, "ls-files", "--stage", "--", rel_str, check=False)
            out = proc.stdout.decode("utf-8", errors="replace").strip()
            if not out:
                return False
            actual_mode = int(out.split()[0], 8)
            if actual_mode != expected_mode:
                return False
        else:
            target = repo / rel_str
            if not os.path.lexists(target):
                return False
            st = os.lstat(target)
            if stat.S_ISLNK(st.st_mode):
                actual_mode = 0o120000
            else:
                actual_mode = 0o100755 if (st.st_mode & 0o111) else 0o100644
            if actual_mode != expected_mode:
                return False
    return True


def _apply_patch(repo: Path, patch_path: Path, cached: bool) -> str:
    flags = ["--cached"] if cached else []
    modes = _patch_new_modes(patch_path)
    rev = _git(repo, "apply", "--reverse", "--check", *flags, str(patch_path), check=False)
    if rev.returncode == 0 and (not modes or _modes_match(repo, modes, cached=cached)):
        return "already_applied"
    chk = _git(repo, "apply", "--check", *flags, str(patch_path), check=False)
    if chk.returncode != 0:
        return f"conflict: {chk.stderr.decode('utf-8', errors='replace').strip()}"
    _git(repo, "apply", *flags, str(patch_path), check=True)
    return "applied"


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
    missing_files: List[str] = []
    for rel_str in copied_list:
        rel = _validate_relative(rel_str)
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

    ok = True
    patch_results: Dict[str, str] = {}
    # Apply tracked-file patches first so untracked/removed-from-index files
    # restored afterwards are not clobbered by patch application.
    for name, cached in (("cached", True), ("head", False)):
        patch_str = patches.get(name)
        if not patch_str:
            continue
        patch_path = Path(patch_str)
        if not patch_path.is_file():
            patch_path = src / f"{name}.patch"
        if not patch_path.is_file():
            patch_results[name] = f"missing: {patch_path.as_posix()}"
            ok = False
            continue
        status = _apply_patch(repo, patch_path, cached=cached)
        patch_results[name] = status
        if status.startswith("conflict:"):
            ok = False

    restored_files: List[str] = []
    skipped_files: List[str] = []
    file_conflicts: List[str] = []
    for rel_str in copied_list:
        rel = _validate_relative(rel_str)
        file_src = files_root / rel
        file_dst = repo / rel
        has_symlink_parent = _symlink_parent(repo, rel) is not None
        if os.path.lexists(file_dst):
            if _entries_identical(file_src, file_dst):
                skipped_files.append(rel.as_posix())
            else:
                file_conflicts.append(rel.as_posix())
                ok = False
            continue
        if has_symlink_parent:
            file_conflicts.append(rel.as_posix())
            ok = False
            continue
        restored_files.append(_copy_entry(files_root, repo, rel))

    return {
        "ok": ok,
        "checkout": repo.as_posix(),
        "head": current_head,
        "restored_files": restored_files,
        "skipped_files": skipped_files,
        "file_conflicts": file_conflicts,
        "missing_files": missing_files,
        "patches": patch_results,
    }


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
