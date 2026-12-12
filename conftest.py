"""Session-wide pytest setup shared by every test directory."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


_direct_git_dir = None


def pytest_configure(config):
    """Skip Apple's /usr/bin/git launcher (an extra xcrun hop per spawn) for the whole run."""
    global _direct_git_dir
    if hasattr(config, "workerinput"):  # xdist workers inherit the controller's PATH
        return
    if sys.platform != "darwin" or shutil.which("git") != "/usr/bin/git":
        return
    result = subprocess.run(["/usr/bin/xcrun", "--find", "git"], text=True, capture_output=True)
    executable = Path(result.stdout.strip())
    if result.returncode != 0 or not executable.is_absolute() or executable == Path("/usr/bin/git"):
        return
    _direct_git_dir = tempfile.mkdtemp(prefix="direct-git-")
    (Path(_direct_git_dir) / "git").symlink_to(executable)
    os.environ["PATH"] = os.pathsep.join((_direct_git_dir, os.environ["PATH"]))


def pytest_unconfigure(config):
    if _direct_git_dir is not None:
        shutil.rmtree(_direct_git_dir, ignore_errors=True)
