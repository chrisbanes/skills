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
import tempfile
from pathlib import Path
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
)
NEW_MODE_RE = re.compile(rb"^(?:new mode|new file mode) ([0-7]{6})$")
DELETED_MODE_RE = re.compile(rb"^deleted file mode ([0-7]{6})$")


def _clean_git_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_STRIP}
    if extra:
        env.update(extra)
    return env


def _git(
    repo: Path,
    *args: str,
    check: bool = True,
    env_extra: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        check=check,
        env=_clean_git_env(env_extra),
    )


def _head_sha(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.decode("utf-8").strip()


def _validate_relative(rel_str: str) -> Path:
    rel = Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts or not rel_str:
        raise ValueError(f"path must be checkout-relative: {rel_str}")
    return rel


def _copy_entry(src_root: Path, dst_root: Path, rel: Path) -> str:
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
    files_root = dest / FILES_SUBDIR
    copied: List[str] = []
    seen = set()

    def copy_target(rel_str: str) -> None:
        rel = _validate_relative(rel_str)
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
                    fpath = root_path / fname
                    frel = fpath.relative_to(repo)
                    key = frel.as_posix()
                    if key not in seen:
                        seen.add(key)
                        copied.append(_copy_entry(repo, files_root, frel))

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
        "-c",
        "core.quotepath=false",
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--binary",
    )
    cached_deleted_out = _git(
        repo, "diff", "--cached", "--no-renames", "--diff-filter=D", "--name-only", "-z"
    ).stdout
    cached_deleted = {
        raw.decode("utf-8", errors="surrogateescape")
        for raw in cached_deleted_out.split(b"\0")
        if raw
    }
    excluded_from_head = sorted(cached_deleted & seen)
    head_args = (
        *diff_common,
        "HEAD",
        "--",
        *(f":(exclude,literal){p}" for p in excluded_from_head),
    )
    for name, diff_args in (
        ("head", head_args),
        ("cached", (*diff_common, "--cached")),
    ):
        patch_bytes = _git(repo, *diff_args).stdout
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


def _numstat_entries(numstat_bytes: bytes) -> List[Tuple[Optional[str], str]]:
    parts = numstat_bytes.split(b"\0")
    if parts and parts[-1] == b"":
        parts.pop()
    entries: List[Tuple[Optional[str], str]] = []
    idx = 0
    while idx < len(parts):
        entry = parts[idx].decode("utf-8", errors="surrogateescape")
        fields = entry.split("\t", 2)
        if len(fields) != 3:
            raise ValueError(f"unexpected numstat entry: {entry!r}")
        path_field = fields[2]
        if path_field == "":
            if idx + 2 >= len(parts):
                raise ValueError("truncated rename entry in git apply --numstat -z")
            old_path = parts[idx + 1].decode("utf-8", errors="surrogateescape")
            new_path = parts[idx + 2].decode("utf-8", errors="surrogateescape")
            entries.append((old_path, new_path))
            idx += 3
        else:
            entries.append((None, path_field))
            idx += 1
    return entries


class _PatchMetadata(NamedTuple):
    paths: Set[str]
    modes: Dict[str, int]
    removed: Set[str]


def _unquote_git_path(raw: bytes) -> str:
    if len(raw) >= 2 and raw[:1] == b'"' and raw[-1:] == b'"':
        escapes = {
            ord("a"): 0x07,
            ord("b"): 0x08,
            ord("t"): 0x09,
            ord("n"): 0x0A,
            ord("v"): 0x0B,
            ord("f"): 0x0C,
            ord("r"): 0x0D,
            ord("\\"): ord("\\"),
            ord('"'): ord('"'),
        }
        body = raw[1:-1]
        out = bytearray()
        idx = 0
        while idx < len(body):
            ch = body[idx]
            if ch == ord("\\") and idx + 1 < len(body):
                nxt = body[idx + 1]
                if nxt in escapes:
                    out.append(escapes[nxt])
                    idx += 2
                    continue
                if idx + 3 < len(body) and all(ord("0") <= b <= ord("7") for b in body[idx + 1 : idx + 4]):
                    out.append(int(body[idx + 1 : idx + 4], 8))
                    idx += 4
                    continue
            out.append(ch)
            idx += 1
        return bytes(out).decode("utf-8", errors="surrogateescape")
    return raw.decode("utf-8", errors="surrogateescape")


def _patch_metadata(repo: Path, patch_path: Path) -> _PatchMetadata:
    """Return touched paths, new modes, and removed paths for a git patch via numstat -z."""
    numstat = _git(repo, "apply", "--numstat", "-z", str(patch_path)).stdout
    entries = _numstat_entries(numstat)

    sections: List[List[bytes]] = []
    for raw_line in patch_path.read_bytes().split(b"\n"):
        if raw_line.startswith(b"diff --git "):
            sections.append([raw_line])
        elif sections:
            sections[-1].append(raw_line)

    if len(sections) != len(entries):
        raise ValueError(
            f"patch section count ({len(sections)}) does not match numstat entries ({len(entries)})"
        )

    touched: Set[str] = set()
    modes: Dict[str, int] = {}
    removed: Set[str] = set()
    for (old_path, new_path), section_lines in zip(entries, sections):
        touched.add(new_path)
        if old_path is not None:
            touched.add(old_path)
            if old_path != new_path:
                removed.add(old_path)
        for line in section_lines[1:]:
            if line.startswith((b"@@ ", b"GIT binary patch")):
                break
            if line.startswith(b"rename from "):
                src_path = _unquote_git_path(line[len(b"rename from ") :])
                touched.add(src_path)
                if src_path != new_path:
                    removed.add(src_path)
                continue
            m_mode = NEW_MODE_RE.match(line)
            if m_mode:
                modes[new_path] = int(m_mode.group(1), 8)
            elif DELETED_MODE_RE.match(line):
                removed.add(new_path)
    return _PatchMetadata(paths=touched, modes=modes, removed=removed)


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


def _matches_head_blob(repo: Path, rel_str: str) -> bool:
    proc = _git(repo, "ls-tree", "-z", "HEAD", "--", rel_str, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return False
    entry = proc.stdout.split(b"\0")[0]
    header, _, _ = entry.partition(b"\t")
    parts = header.decode("ascii", errors="replace").split()
    if len(parts) < 3 or parts[1] != "blob":
        return False
    expected_mode = int(parts[0], 8)
    blob_oid = parts[2]
    target = repo / rel_str
    if not os.path.lexists(target):
        return False
    blob = _git(repo, "cat-file", "blob", blob_oid).stdout
    st = os.lstat(target)
    if expected_mode == 0o120000:
        return (
            stat.S_ISLNK(st.st_mode)
            and os.readlink(target).encode("utf-8", errors="surrogateescape") == blob
        )
    if stat.S_ISLNK(st.st_mode) or not target.is_file():
        return False
    actual_mode = 0o100755 if (st.st_mode & 0o111) else 0o100644
    return actual_mode == expected_mode and target.read_bytes() == blob


def _check_patch(
    repo: Path, patch_path: Path, cached: bool, modes: Dict[str, int]
) -> str:
    flags = ["--cached"] if cached else []
    rev = _git(repo, "apply", "--reverse", "--check", *flags, str(patch_path), check=False)
    if rev.returncode == 0 and (not modes or _modes_match(repo, modes, cached=cached)):
        return "already_applied"
    chk = _git(repo, "apply", "--check", *flags, str(patch_path), check=False)
    if chk.returncode != 0:
        return f"conflict: {chk.stderr.decode('utf-8', errors='replace').strip()}"
    return "apply"


def _stage_tree_path(repo: Path, staging: Path, rel: Path, staged: Set[str]) -> None:
    target = repo / rel
    if not os.path.lexists(target):
        return
    if target.is_symlink() or target.is_file():
        key = rel.as_posix()
        if key not in staged:
            staged.add(key)
            _copy_entry(repo, staging, rel)
    elif target.is_dir():
        for root_dir, dirnames, filenames in os.walk(target, followlinks=False):
            dirnames.sort()
            filenames.sort()
            root_path = Path(root_dir)
            kept_dirs: List[str] = []
            for dname in dirnames:
                dpath = root_path / dname
                if dpath.is_symlink():
                    drel = dpath.relative_to(repo)
                    key = drel.as_posix()
                    if key not in staged:
                        staged.add(key)
                        _copy_entry(repo, staging, drel)
                else:
                    kept_dirs.append(dname)
            dirnames[:] = kept_dirs
            for fname in filenames:
                frel = (root_path / fname).relative_to(repo)
                key = frel.as_posix()
                if key not in staged:
                    staged.add(key)
                    _copy_entry(repo, staging, frel)


def _precheck_copied_files(
    repo: Path,
    files_root: Path,
    copied_rels: List[Path],
    head_patch: Optional[Tuple[Path, str, Set[str]]],
    cached_removed: Set[str],
) -> List[str]:
    """Judge copied files against the worktree state that applying head.patch will produce."""
    if not copied_rels:
        return []
    head_paths: Set[str] = head_patch[2] if head_patch is not None else set()
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "worktree"
        staging.mkdir()
        staged: Set[str] = set()
        for rel_str in sorted(head_paths | {rel.as_posix() for rel in copied_rels}):
            _stage_tree_path(repo, staging, Path(rel_str), staged)
        for rel in copied_rels:
            for parent in rel.parents:
                if parent == Path("."):
                    continue
                parent_target = repo / parent
                if os.path.lexists(parent_target) and (
                    parent_target.is_symlink() or parent_target.is_file()
                ):
                    _stage_tree_path(repo, staging, parent, staged)

        if head_patch is not None and head_patch[1] == "apply":
            proc = _git(
                staging,
                "apply",
                str(head_patch[0]),
                check=False,
                env_extra={"GIT_CEILING_DIRECTORIES": str(staging.parent)},
            )
            if proc.returncode != 0:
                raise ValueError(
                    f"head patch simulation failed: {proc.stderr.decode('utf-8', errors='replace').strip()}"
                )

        conflicts: List[str] = []
        for rel in copied_rels:
            rel_str = rel.as_posix()
            blocked_by_ancestor = False
            for parent in rel.parents:
                if parent == Path("."):
                    continue
                parent_dst = staging / parent
                if os.path.lexists(parent_dst) and (
                    parent_dst.is_symlink() or not parent_dst.is_dir()
                ):
                    blocked_by_ancestor = True
                    break
            if blocked_by_ancestor:
                conflicts.append(rel_str)
                continue
            file_dst = staging / rel
            if not os.path.lexists(file_dst):
                continue
            if _entries_identical(files_root / rel, file_dst):
                continue
            if (
                rel_str in cached_removed
                and rel_str not in head_paths
                and _matches_head_blob(repo, rel_str)
            ):
                continue
            conflicts.append(rel_str)
        return conflicts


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

    # Pre-check every patch and copied file before mutating the index or worktree.
    planned_patches: List[Tuple[str, bool, Path, str]] = []
    patch_results: Dict[str, str] = {}
    cached_removed: Set[str] = set()
    head_patch_info: Optional[Tuple[Path, str, Set[str]]] = None
    precheck_ok = True

    for name, cached in (("cached", True), ("head", False)):
        patch_str = patches.get(name)
        if not patch_str:
            continue
        patch_path = Path(patch_str)
        if not patch_path.is_file():
            patch_path = src / f"{name}.patch"
        if not patch_path.is_file():
            patch_results[name] = f"missing: {patch_path.as_posix()}"
            precheck_ok = False
            continue
        meta = _patch_metadata(repo, patch_path)
        status = _check_patch(repo, patch_path, cached=cached, modes=meta.modes)
        if cached:
            cached_removed = meta.removed
        else:
            head_patch_info = (patch_path, status, meta.paths)
        patch_results[name] = status
        if status.startswith("conflict:"):
            precheck_ok = False
        planned_patches.append((name, cached, patch_path, status))

    file_conflicts: List[str] = []
    if precheck_ok:
        file_conflicts = _precheck_copied_files(
            repo, files_root, copied_rels, head_patch_info, cached_removed
        )
        if file_conflicts:
            precheck_ok = False

    if not precheck_ok:
        for name, _, _, status in planned_patches:
            if status == "apply":
                patch_results[name] = "skipped"
        return {
            "ok": False,
            "checkout": repo.as_posix(),
            "head": current_head,
            "restored_files": [],
            "skipped_files": [],
            "file_conflicts": file_conflicts,
            "missing_files": missing_files,
            "patches": patch_results,
        }

    ok = True
    for name, cached, patch_path, status in planned_patches:
        if status == "apply":
            flags = ["--cached"] if cached else []
            _git(repo, "apply", *flags, str(patch_path), check=True)
            patch_results[name] = "applied"

    head_paths: Set[str] = head_patch_info[2] if head_patch_info is not None else set()
    restored_files: List[str] = []
    skipped_files: List[str] = []
    for rel in copied_rels:
        rel_str = rel.as_posix()
        file_src = files_root / rel
        file_dst = repo / rel
        if os.path.lexists(file_dst):
            if _entries_identical(file_src, file_dst):
                skipped_files.append(rel_str)
                continue
            if (
                rel_str in cached_removed
                and rel_str not in head_paths
                and _matches_head_blob(repo, rel_str)
            ):
                restored_files.append(_copy_entry(files_root, repo, rel))
                continue
            file_conflicts.append(rel_str)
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
