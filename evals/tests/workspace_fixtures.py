import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from functools import cache
from pathlib import Path
from unittest.mock import patch

from evals.harness.cases import load_case
from evals.harness.runner import skill_references
from evals.harness.skills import automatically_invokable_public_skills


def disable_git_maintenance(repo: Path):
    # Detached maintenance can mutate the fixture during copying or cleanup.
    for key, value in (("gc.auto", "0"), ("maintenance.auto", "false")):
        subprocess.run(["git", "config", "--local", key, value], cwd=repo, check=True)
        actual = subprocess.check_output(
            ["git", "config", "--local", "--get", key], cwd=repo, text=True
        ).strip()
        assert actual == value, f"Expected {key}={value}, got {actual!r}"


def load_fixture_case(repo_root: Path, case_id: str):
    return load_case(repo_root / "evals/cases" / case_id / "case.json", repo_root)


def reuse_skill_references():
    """Resolve each skill's references once while staging read-only repository fixtures."""
    return patch("evals.harness.runner.skill_references", new=cache(skill_references))


def reuse_automatic_skill_inventory():
    """Reuse invocation metadata across cases from a read-only checkout."""
    return patch(
        "evals.harness.experiment.automatically_invokable_public_skills",
        new=cache(automatically_invokable_public_skills),
    )


@cache
def _resolve_macos_git(developer_dir: str | None, toolchains: str | None):
    env = {**os.environ}
    for key, value in (("DEVELOPER_DIR", developer_dir), ("TOOLCHAINS", toolchains)):
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    result = subprocess.run(
        ["/usr/bin/xcrun", "--find", "git"], env=env, text=True, capture_output=True,
    )
    executable = Path(result.stdout.strip())
    if result.returncode == 0 and executable.is_absolute() and executable != Path("/usr/bin/git"):
        return executable
    return None


def use_direct_git(test_class: type[unittest.TestCase]):
    """Reuse the developer tool selected by Apple's Git launcher."""
    if sys.platform == "darwin" and shutil.which("git") == "/usr/bin/git":
        executable = _resolve_macos_git(os.environ.get("DEVELOPER_DIR"), os.environ.get("TOOLCHAINS"))
        if executable is not None:
            directory = tempfile.TemporaryDirectory()
            test_class.addClassCleanup(directory.cleanup)
            binary_dir = Path(directory.name)
            (binary_dir / "git").symlink_to(executable)
            path = os.pathsep.join((str(binary_dir), os.environ["PATH"]))
            test_class.enterClassContext(patch.dict(os.environ, {"PATH": path}))
