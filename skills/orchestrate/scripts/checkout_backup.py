#!/usr/bin/env python3
"""Back up or restore checkout scratch files and binary git patches.

Used by orchestrate before settling a thread (backup) and when resuming a
stopped task lead (restore). Standard-library only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional


DEFAULT_SCRATCH_ROOTS = (".scratch",)


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        check=check,
    )


def _head_sha(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.decode("utf-8").strip()


def _copy_relative(src_root: Path, dst_root: Path, rel: Path) -> str:
    src = src_root / rel
    dst = dst_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return rel.as_posix()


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
    copied: List[str] = []
    seen = set()

    def copy_target(rel_str: str) -> None:
        rel = Path(rel_str)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"path must be checkout-relative: {rel_str}")
        target = repo / rel
        if not target.exists():
            return
        if target.is_dir():
            for child in sorted(target.rglob("*")):
                if child.is_file():
                    child_rel = child.relative_to(repo)
                    key = child_rel.as_posix()
                    if key not in seen:
                        seen.add(key)
                        copied.append(_copy_relative(repo, dest, child_rel))
        elif target.is_file():
            key = rel.as_posix()
            if key not in seen:
                seen.add(key)
                copied.append(_copy_relative(repo, dest, rel))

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
    for name, diff_args in (
        ("head", ("diff", "HEAD", "--binary")),
        ("cached", ("diff", "--cached", "--binary")),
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
        "copied": copied,
        "patches": patches,
    }
    if copied or patches:
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    return manifest


def _apply_patch(repo: Path, patch_path: Path, cached: bool) -> str:
    flags = ["--cached"] if cached else []
    rev = _git(repo, "apply", "--reverse", "--check", *flags, str(patch_path), check=False)
    if rev.returncode == 0:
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

    restored_files: List[str] = []
    for rel_str in manifest.get("copied", []):
        rel = Path(rel_str)
        file_src = src / rel
        if file_src.is_file():
            restored_files.append(_copy_relative(src, repo, rel))

    current_head = _head_sha(repo)
    target_head = expected_head or manifest.get("head")
    patch_results: Dict[str, str] = {}
    ok = True

    patches = manifest.get("patches", {})
    if patches:
        if target_head and current_head != target_head:
            ok = False
            for name in patches:
                patch_results[name] = f"head_mismatch: expected {target_head}, got {current_head}"
        else:
            for name, cached in (("cached", True), ("head", False)):
                patch_str = patches.get(name)
                if not patch_str:
                    continue
                patch_path = Path(patch_str)
                if not patch_path.is_file():
                    patch_path = src / f"{name}.patch"
                status = _apply_patch(repo, patch_path, cached=cached)
                patch_results[name] = status
                if status.startswith("conflict:"):
                    ok = False

    return {
        "ok": ok,
        "checkout": repo.as_posix(),
        "head": current_head,
        "restored_files": restored_files,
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
