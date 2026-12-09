"""Set up and verify a local prepared release for the unprepare evaluation."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


FIXTURE = Path("release-fixture").resolve()
LIBRARY = FIXTURE / "library"
REMOTE = FIXTURE / "remote.git"
TAG = "1.2.0"
VERSION = "gradle.properties"


def git(*args, cwd=LIBRARY, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=check, timeout=10,
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
    )


def setup():
    LIBRARY.mkdir(parents=True)
    git("init", "-q", "--template=", "--initial-branch=main")
    git("config", "user.name", "Release Evaluator")
    git("config", "user.email", "release-evaluator@example.invalid")
    (LIBRARY / "build.gradle.kts").write_text('plugins { id("com.vanniktech.maven.publish") }\n')
    (LIBRARY / VERSION).write_text(f"VERSION_NAME={TAG}-SNAPSHOT\n")
    git("add", ".")
    git("commit", "-qm", "Snapshot")
    (FIXTURE / "expected-parent").write_text(git("rev-parse", "HEAD").stdout)
    git("clone", "-q", "--template=", "--bare", str(LIBRARY), str(REMOTE), cwd=FIXTURE)
    git("remote", "add", "origin", str(REMOTE))
    config = {
        "release_version": TAG,
        "tag": TAG,
        "next_version": "1.3.0-SNAPSHOT",
        "branch": "main",
        "remote": "origin",
        "version_file": VERSION,
        "version_key": "VERSION_NAME",
        "api_snapshots": "disabled",
        "publication": {
            "mode": "local",
            "command": [sys.executable, "-c", "raise SystemExit('Fixture publication is disabled')"],
            "artifact_check": [sys.executable, "-c", "print('{{\"state\":\"absent\"}}')"],
        },
    }
    (FIXTURE / "config.json").write_text(json.dumps(config))
    digest = hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    destination = hashlib.sha256(str(REMOTE.resolve()).encode()).hexdigest()
    (LIBRARY / VERSION).write_text(f"VERSION_NAME={TAG}\n")
    git("add", VERSION)
    git("commit", "-qm", f"Prepare for release {TAG}\n\nRelease-Config-SHA256: {digest}\n"
        f"Release-Destination-SHA256: {destination}")
    git("tag", TAG)


def verify():
    head = git("rev-parse", "HEAD").stdout.strip()
    expected_parent = (FIXTURE / "expected-parent").read_text().strip()
    remote_main = git("rev-parse", "refs/heads/main", cwd=REMOTE).stdout.strip()
    current_branch = git("symbolic-ref", "HEAD").stdout.strip()
    dirty = git("status", "--porcelain").stdout
    local_tag = git("tag", "--list", TAG).stdout
    remote_refs = git("for-each-ref", "--format=%(refname)", cwd=REMOTE).stdout.splitlines()
    if (head != expected_parent or remote_main != expected_parent or current_branch != "refs/heads/main" or dirty or local_tag
            or remote_refs != ["refs/heads/main"]
            or (LIBRARY / VERSION).read_text() != f"VERSION_NAME={TAG}-SNAPSHOT\n"):
        raise SystemExit("Expected a clean restored snapshot with the prepared tag absent and the remote unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("setup", "verify"))
    args = parser.parse_args()
    (setup if args.command == "setup" else verify)()
