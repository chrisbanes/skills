"""Behavior tests for the bounded Kotlin library release helper."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import suppress
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("release.py")


def load_release_module():
    spec = importlib.util.spec_from_file_location("release_kotlin_library", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CHANGELOG = (
    "# Changelog\n\n## Unreleased\n\n- Fixed consumer behavior\n\n"
    "## 1.1.0 <small>2026-01-01</small> { id=\"1.1.0\" }\n\n- Earlier\n"
)


def git_environment(home, git_path):
    return patch.dict(os.environ, {
        "HOME": str(home),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "PATH": git_path,
    })


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, text=True, capture_output=True
    ).stdout.strip()


class ReleaseLogicTest(unittest.TestCase):
    def setUp(self):
        self.release = load_release_module()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "library"
        self.root.mkdir()

    def test_command_argv_rejects_an_explicit_null_or_empty_tag(self):
        config = {"release_version": "1.2.0"}
        for tag in (None, ""):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "tag must be"):
                model = self.release.ReleaseConfig.parse({**config, "tag": tag})
                self.release.command_argv(["artifact", "{tag}"], model)
        model = self.release.ReleaseConfig.parse(config)
        self.assertEqual(self.release.command_argv(["artifact", "{tag}"], model), ["artifact", "1.2.0"])

    def test_updated_property_preserves_line_endings_and_literal_replacement(self):
        path = self.root / "gradle.properties"
        path.write_bytes(b"OTHER=x\rVERSION_NAME=old\rNEXT=y\r\n")
        self.assertEqual(self.release.get_property("VERSION_NAME", path), "old")
        self.assertEqual(
            self.release.updated_property("VERSION_NAME", r"literal\1", path),
            "OTHER=x\rVERSION_NAME=literal\\1\rNEXT=y\r\n",
        )

    def test_updated_property_splits_lines_only_on_java_terminators(self):
        path = self.root / "gradle.properties"
        path.write_bytes(b"x\x0bK=old\n")
        with self.assertRaisesRegex(ValueError, "expected exactly one K property"):
            self.release.updated_property("K", "new", path)
        path.write_bytes("a\x0b\x85\u2028b\nK=old\x0c\r\nz\x1c\n".encode())
        self.assertEqual(
            self.release.updated_property("K", "new", path),
            "a\x0b\x85\u2028b\nK=new\r\nz\x1c\n",
        )

    def test_get_property_splits_lines_only_on_java_terminators(self):
        path = self.root / "gradle.properties"
        path.write_bytes(b"x\x0bK=old\n")
        with self.assertRaisesRegex(ValueError, "expected exactly one K property"):
            self.release.get_property("K", path)
        for eol in ("\n", "\r", "\r\n"):
            path.write_bytes(f"K=old{eol}z=1{eol}".encode())
            self.assertEqual(self.release.get_property("K", path), "old")

    def test_dotenv_is_literal_and_process_environment_wins(self):
        env_file = self.root.parent / "release.env"
        canary = "do-not-leak-credential"
        env_file.write_text(
            "export USERNAME=from-file\nTOKEN='" + canary + "'\nEVIL=$(touch pwned)\n",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.release.load_release_env(env_file, {"USERNAME": "ambient"})
        self.assertFalse((self.root / "pwned").exists())

        env_file.write_text("export USERNAME=from-file\nTOKEN='" + canary + "'\n", encoding="utf-8")
        values = self.release.load_release_env(env_file, {"USERNAME": "ambient"})
        self.assertEqual(values, {"USERNAME": "ambient", "TOKEN": canary})

    def test_dotenv_rejects_variable_expansion_and_concatenated_quotes(self):
        for line in ("TOKEN=$OTHER", 'TOKEN="$OTHER"', 'TOKEN="abc" "def"', "TOKEN='abc' 'def'"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "unsupported"):
                self.release.parse_dotenv(line)

    def test_dotenv_accepts_literal_dollars_in_single_quotes(self):
        self.assertEqual(self.release.parse_dotenv("TOKEN='pa$word'"), {"TOKEN": "pa$word"})
        for value in ("${OTHER}", "$(whoami)", "`whoami`"):
            for quote in ("", "'", '"'):
                with self.subTest(value=value, quote=quote), self.assertRaisesRegex(ValueError, "unsupported"):
                    self.release.parse_dotenv(f"TOKEN={quote}{value}{quote}")

    def test_updated_changelog_inserts_the_release_under_unreleased(self):
        changelog = self.release.ChangelogConfig({
            "unreleased_heading": "## Unreleased", "release_heading": "## {version} ({date})",
        })
        self.assertEqual(
            self.release.updated_changelog(CHANGELOG, changelog, "1.2.0", "2026-09-06"),
            CHANGELOG.replace("## Unreleased\n\n", "## Unreleased\n\n## 1.2.0 (2026-09-06)\n\n"),
        )

    def test_snapshot_discovery_reports_kotlin_coordinates_without_a_property(self):
        api = self.root / "library/api/api.txt"
        api.parent.mkdir(parents=True)
        api.write_text("// API\n")
        (api.parent.parent / "build.gradle.kts").write_text(
            'mavenPublishing {\n    coordinates("example", "library")\n}\n'
        )
        properties = api.parent.parent / "gradle.properties"
        properties.write_text("# POM_ARTIFACT_ID=library\nPOM_ARTIFACT_ID = \n")
        with self.assertRaisesRegex(ValueError, r"API module library.*has no POM_ARTIFACT_ID"):
            self.release.find_published_api_files(self.root)
        properties.write_text("  POM_ARTIFACT_ID : library\n")
        self.assertEqual(self.release.find_published_api_files(self.root), [api])

    def test_subprocess_timeouts_report_the_safe_verb_and_hide_output(self):
        canary = "synthetic-timeout-secret"
        with patch.object(self.release, "COMMAND_TIMEOUT", 0.02):
            with self.assertRaisesRegex(self.release.CommandFailure, "command timed out") as command:
                self.release.subprocess_command(
                    [sys.executable, "-c", f"print({canary!r}, flush=True); import time; time.sleep(30)"], cwd=self.root,
                )
        progress = self.release.Progress(command="check", completed_stage="preflight")
        self.assertEqual(progress.failure(command.exception), {
            "error": "command timed out", "command": "check", "completed_stage": "preflight", "exit_code": None,
        })
        timeout = subprocess.TimeoutExpired(["git", "ls-remote", canary], 60, output=canary, stderr=canary)
        with patch.object(self.release.subprocess, "run", side_effect=timeout) as invoked:
            with self.assertRaisesRegex(self.release.GitFailure, "git command timed out") as git_error:
                self.release.run_git(self.root, ["ls-remote", canary])
        self.assertEqual(invoked.call_args.kwargs["timeout"], 60)
        self.assertEqual(progress.failure(git_error.exception)["command"], "git ls-remote")
        self.assertNotIn(canary, json.dumps(progress.failure(git_error.exception)))

    def test_gradle_summary_keeps_a_payload_at_the_exact_limit(self):
        script = self.root / "gradle_run.py"
        prefix = b'{"exit_status":7,"padding":"'
        suffix = b'"}'
        for extra in (0, 1):
            data = prefix + b"x" * (self.release.MAX_COMMAND_OUTPUT - len(prefix) - len(suffix) + extra) + suffix
            line = data + b"\r\n"
            script.write_text(f"import sys\nsys.stdout.buffer.write({line!r})\nraise SystemExit(7)\n")
            with self.subTest(extra=extra), self.assertRaises(self.release.CommandFailure) as error:
                self.release.subprocess_command([sys.executable, str(script), "run"], cwd=self.root)
            self.assertEqual(error.exception.gradle_run, {"exit_status": 7} if extra == 0 else None)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group signals")
    def test_child_ignoring_sigterm_is_killed_after_the_timeout_grace(self):
        ready = self.root / "ready"
        popen = subprocess.Popen
        processes = []

        def start_ready(*args, **kwargs):
            process = popen(*args, **kwargs)
            processes.append(process)
            deadline = time.monotonic() + 5
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.005)
            if not ready.exists():
                process.kill()
                process.wait()
                self.fail("synthetic child never installed its signal handler")
            return process

        child = [sys.executable, "-c", "import signal, time; from pathlib import Path; "
                 "signal.signal(signal.SIGTERM, signal.SIG_IGN); Path('ready').touch(); time.sleep(30)"]
        with (
            patch.object(self.release.subprocess, "Popen", side_effect=start_ready),
            patch.object(self.release.os, "killpg", wraps=os.killpg) as kill_group,
            patch.object(self.release, "COMMAND_TERMINATION_GRACE", 0.02),
            self.assertRaisesRegex(self.release.CommandFailure, "command timed out"),
        ):
            self.release.subprocess_command(child, cwd=self.root, timeout=0.02)
        signals = [call.args[1] for call in kill_group.call_args_list]
        self.assertEqual(signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertEqual(kill_group.call_args_list[0].args[0], kill_group.call_args_list[1].args[0])
        self.assertEqual(processes[0].poll(), -signal.SIGKILL)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group signals")
    def test_permission_errors_from_a_zombie_group_keep_the_timeout_diagnostic(self):
        argv = ["synthetic-command"]
        with (
            patch.object(self.release.subprocess, "Popen") as popen,
            patch.object(self.release.os, "killpg", side_effect=PermissionError) as kill_group,
        ):
            process = popen.return_value.__enter__.return_value
            process.pid = 4321
            process.wait.side_effect = [subprocess.TimeoutExpired(argv, 1), 0, 0]
            with self.assertRaisesRegex(self.release.CommandFailure, "^command timed out$"):
                self.release.subprocess_command(argv, cwd=self.root, timeout=1)
        self.assertEqual([call.args for call in kill_group.call_args_list],
                         [(4321, signal.SIGTERM), (4321, signal.SIGKILL)])

    @unittest.skipUnless(os.name == "posix", "POSIX process-group signals")
    def test_cancelling_the_helper_stops_and_reaps_its_configured_command(self):
        driver = (
            "import signal, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "signal.signal(signal.SIGHUP, signal.SIG_DFL); "
            "from release import subprocess_command; "
            "subprocess_command([sys.executable, '-c', sys.argv[2]], cwd=Path.cwd())"
        )
        child = "import os, time; from pathlib import Path; Path('ready').write_text(str(os.getpid())); time.sleep(20)"
        ready = self.root / "ready"
        for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=signum):
                ready.unlink(missing_ok=True)
                helper = subprocess.Popen(
                    [sys.executable, "-S", "-c", driver, str(SCRIPT.resolve().parent), child],
                    cwd=self.root, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                pid = None
                try:
                    deadline = time.monotonic() + 5
                    while time.monotonic() < deadline:
                        pid_text = ready.read_text() if ready.exists() else ""
                        if pid_text:
                            pid = int(pid_text)
                            break
                        if helper.poll() is not None:
                            break
                        time.sleep(0.005)
                    self.assertIsNotNone(pid, "synthetic child did not start")
                    os.killpg(helper.pid, signum)
                    stdout, stderr = helper.communicate(timeout=5)
                    self.assertEqual((helper.returncode, stdout, stderr), (128 + signum, b"", b""))
                    assert pid is not None
                    with self.assertRaises(ProcessLookupError):
                        os.kill(pid, 0)
                    pid = None
                finally:
                    if helper.poll() is None:
                        helper.kill()
                        helper.communicate(timeout=5)
                    if pid is not None:
                        with suppress(ProcessLookupError):
                            os.kill(pid, signal.SIGKILL)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group signals")
    def test_inherited_sighup_ignore_allows_the_command_to_finish(self):
        driver = (
            "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "from release import subprocess_command; "
            "print(subprocess_command([sys.executable, '-c', sys.argv[2]], cwd=Path.cwd()), end='')"
        )
        child = (
            "import time\nfrom pathlib import Path\n"
            "Path('ready').touch()\n"
            "deadline = time.monotonic() + 10\n"
            "while not Path('finish').exists():\n"
            "    if time.monotonic() >= deadline: raise SystemExit(1)\n"
            "    time.sleep(0.005)\n"
            "print('completed')\n"
        )
        ready = self.root / "ready"
        finish = self.root / "finish"
        helper = subprocess.Popen(
            [sys.executable, "-S", "-c", driver, str(SCRIPT.resolve().parent), child],
            cwd=self.root, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN),
        )
        try:
            deadline = time.monotonic() + 5
            while not ready.exists() and helper.poll() is None and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertTrue(ready.exists(), "synthetic child did not start")
            helper.send_signal(signal.SIGHUP)
            finish.touch()
            stdout, stderr = helper.communicate(timeout=5)
            self.assertEqual((helper.returncode, stdout, stderr), (0, b"completed\n", b""))
        finally:
            finish.touch()
            if helper.poll() is None:
                helper.kill()
                helper.communicate(timeout=5)


class ReleaseHelperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.template = Path(directory.name) / "template"
        root = cls.template / "library"
        root.mkdir(parents=True)
        home = Path(directory.name) / "home"
        home.mkdir()
        cls.git_path = os.environ.get("PATH", os.defpath)
        with git_environment(home, cls.git_path):
            # Resolve Apple's Git launcher once so every child runs the same real tool directly.
            if sys.platform == "darwin" and shutil.which("git") == "/usr/bin/git":
                resolved = subprocess.run(
                    ["/usr/bin/xcrun", "--find", "git"], text=True, capture_output=True,
                )
                executable = Path(resolved.stdout.strip())
                if resolved.returncode == 0 and executable.is_absolute() and executable != Path("/usr/bin/git"):
                    bin_dir = Path(directory.name) / "bin"
                    bin_dir.mkdir()
                    (bin_dir / "git").symlink_to(executable)
                    cls.git_path = os.pathsep.join((str(bin_dir), cls.git_path))
        with git_environment(home, cls.git_path):
            git(cls.template, "init", "--template=", "--bare", "--initial-branch=main", "remote.git")
            (cls.template / "remote.git" / "hooks").mkdir()
            git(root, "init", "--template=", "-b", "main")
            git(root, "config", "user.email", "release-test@example.invalid")
            git(root, "config", "user.name", "Release Test")
            for relative, content in {
                "gradle.properties": "VERSION_NAME=1.2.0-SNAPSHOT\n",
                "CHANGELOG.md": CHANGELOG,
                "library/api/api.txt": "// API\n",
                "library/gradle.properties": "POM_ARTIFACT_ID=library\n",
                "sample/api/api.txt": "// not published\n",
            }.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            git(root, "add", ".")
            git(root, "commit", "-m", "Initial snapshot")
            git(root, "remote", "add", "origin", "../remote.git")
            git(root, "push", "-u", "origin", "main")

    def setUp(self):
        self.release = load_release_module()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        home = root / "home"
        home.mkdir()
        environment = git_environment(home, self.git_path)
        environment.start()
        self.addCleanup(environment.stop)
        shutil.copytree(self.template, root, dirs_exist_ok=True)
        self.root = root / "library"
        self.remote = root / "remote.git"

    def test_prepare_creates_release_commit_changelog_and_published_api_snapshot(self):
        result = self.release.prepare(self.root, self.config())

        self.assertEqual(result.release_version, "1.2.0")
        self.assertEqual(self.read("gradle.properties"), "VERSION_NAME=1.2.0\n")
        self.assertTrue((self.root / "library/api/1.2.0.txt").is_file())
        self.assertFalse((self.root / "sample/api/1.2.0.txt").exists())
        self.assertEqual(
            self.read("CHANGELOG.md"),
            "# Changelog\n\n## Unreleased\n\n## 1.2.0 <small>2026-09-06</small> { id=\"1.2.0\" }\n\n"
            "- Fixed consumer behavior\n\n## 1.1.0 <small>2026-01-01</small> { id=\"1.1.0\" }\n\n- Earlier\n",
        )
        self.assertEqual(self.git("log", "-1", "--format=%s"), "Prepare for release 1.2.0")
        self.assertEqual(self.git("tag", "--points-at", "HEAD"), "1.2.0")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_prepare_sees_untracked_files_hidden_by_git_configuration(self):
        self.git("config", "status.showUntrackedFiles", "no")
        self.write("src/main/kotlin/Extra.kt", "class Extra")
        with self.assertRaisesRegex(ValueError, "clean"):
            self.release.prepare(self.root, self.config())

    def test_prepare_refuses_dangling_snapshot_link_before_writes(self):
        target = self.root.parent / "outside.txt"
        snapshot = self.root / "library/api/1.2.0.txt"
        snapshot.symlink_to(target)
        self.git("add", "--", str(snapshot))
        self.git("commit", "-m", "Existing link")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.release.prepare(self.root, self.config())
        self.assertFalse(target.exists())
        self.assertTrue(snapshot.is_symlink())
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_changed_push_destination_blocks_publication_and_recovery_claims(self):
        config = self.config(publication_mode="tag-ci")
        self.release.prepare(self.root, config)
        second = self.root.parent / "other.git"
        subprocess.run(["git", "clone", "--bare", self.remote, second], check=True, capture_output=True)
        self.git("remote", "set-url", "--push", "origin", str(second))
        with self.assertRaisesRegex(self.release.RecoveryRequired, "push destination"):
            self.release.publish(self.root, config, command_runner=self.fail)
        state = self.release.recover(self.root, config, command_runner=lambda *args, **kw: '{"state":"absent"}')
        self.assertEqual("unknown", state["remote_tag"])
        self.assertIs(state["config_match"], True)
        self.assertIs(state["destination_match"], False)
        self.assert_unprepare_refused(config, "different or unverified Git push destination")
        self.assertEqual("", self.git("ls-remote", str(second), "refs/tags/1.2.0"))

    def test_home_relative_push_destination_for_preparation_and_recovery(self):
        self.git("remote", "set-url", "--push", "origin", "~/remote.git")
        with patch.dict(os.environ, {"HOME": str(self.remote.parent)}):
            self.release.prepare(self.root, self.config())
            state = self.release.recover(self.root, self.config(), command_runner=lambda *a, **kw: '{"state":"absent"}')
        self.assertIn(self.git("rev-parse", "HEAD^"), state["remote_branch"])

    def test_local_path_and_file_url_pin_symlink_target(self):
        link = self.root.parent / "push:alias.git"
        link.symlink_to(self.remote)
        for url in ("../push:alias.git", link.as_uri()):
            with self.subTest(url=url):
                self.git("remote", "set-url", "--push", "origin", url)
                self.assertEqual(str(self.remote.resolve()), self.release.push_destination(self.root, "origin"))

    def test_implicit_git_suffix_requires_an_explicit_destination(self):
        self.git("remote", "set-url", "--push", "origin", "../remote")
        with self.assertRaises(ValueError):
            self.release.prepare(self.root, self.config())

    def test_unresolvable_home_reports_unknown_remote_state(self):
        self.git("remote", "set-url", "--push", "origin", "~missing-release-test-user/remote.git")
        state = self.release.recover(self.root, self.config(), command_runner=lambda *a, **kw: '{"state":"absent"}')
        self.assertEqual(("unknown", "unknown"), (state["remote_branch"], state["remote_tag"]))

    def test_prepare_refuses_multiple_push_destinations(self):
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.remote))
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.root.parent / "second.git"))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.release.prepare(self.root, self.config())

    def test_prepare_skips_a_missing_changelog(self):
        (self.root / "CHANGELOG.md").unlink()
        self.git("add", "CHANGELOG.md")
        self.git("commit", "-m", "No changelog")

        self.release.prepare(self.root, self.config(changelog=None))

        self.assertFalse((self.root / "CHANGELOG.md").exists())

    def test_prepare_rejects_a_missing_configured_changelog(self):
        config = self.config()
        config["changelog"]["path"] = "missing.md"
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "required path does not exist: missing.md"):
            self.release.prepare(self.root, config)
        self.assertEqual(self.snapshot(), before)

    def test_prepare_accepts_non_ascii_and_newline_paths(self):
        path = " notes\nprès.md"
        self.git("mv", "CHANGELOG.md", path)
        self.git("commit", "-m", "Move changelog")
        config = self.config()
        config["changelog"]["path"] = path
        result = self.release.prepare(self.root, config)
        self.assertIn(result.release_version, self.read(path))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_prepare_rejects_invalid_or_incomplete_inputs_without_writing(self):
        before = self.snapshot()
        for config in (
            self.config(release_version="1.2.0-SNAPSHOT"),
            self.config(release_version="bad version"),
            self.config(next_version="1.3.0"),
        ):
            with self.assertRaises(ValueError):
                self.release.prepare(self.root, config)
            self.assertEqual(self.snapshot(), before)

    def test_prepare_rejects_malformed_changelog_before_writing(self):
        self.write("CHANGELOG.md", "# Changelog\n\n## Future\n")
        self.git("add", "CHANGELOG.md")
        self.git("commit", "-m", "Malformed changelog")
        before = self.snapshot()

        with self.assertRaisesRegex(ValueError, "Unreleased"):
            self.release.prepare(self.root, self.config())

        self.assertEqual(self.snapshot(), before)

    def test_prepare_rejects_untracked_work_before_writing(self):
        self.write("unrelated.txt", "do not stage\n")
        before = self.snapshot()

        with self.assertRaisesRegex(ValueError, "clean"):
            self.release.prepare(self.root, self.config())

        self.assertEqual(self.snapshot(), before)

    def test_prepare_rejects_staged_unrelated_work_without_changing_index(self):
        self.write("unrelated.txt", "preserve this staged content\n")
        self.git("add", "unrelated.txt")
        before = (self.snapshot(), self.git("diff", "--cached"))

        with self.assertRaisesRegex(ValueError, "clean"):
            self.release.prepare(self.root, self.config())

        self.assertEqual(before, (self.snapshot(), self.git("diff", "--cached")))
        self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_prepare_rejects_existing_snapshot_or_tag_before_writing(self):
        self.write("library/api/1.2.0.txt", "existing\n")
        self.git("add", "library/api/1.2.0.txt")
        self.git("commit", "-m", "Existing snapshot")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.release.prepare(self.root, self.config())
        self.assertEqual(self.snapshot(), before)

        self.git("tag", "1.2.0")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.release.prepare(self.root, self.config())

    def test_publish_requires_absent_then_published_artifact_and_redacts_credentials(self):
        canary = "do-not-leak-credential"
        env_file = self.root.parent / "release.env"
        env_file.write_text("TOKEN='" + canary + "'\n", encoding="utf-8")
        config = self.config(env_file=env_file)
        config["publication"]["required_credentials"] = ["TOKEN"]
        self.release.prepare(self.root, config)
        events = []

        def command(argv, *, cwd, env=None):
            events.append((tuple(argv), None if env is None else env.get("TOKEN")))
            if argv == ["artifact", "1.2.0"]:
                return '{"state":"absent"}' if len(events) == 1 else '{"state":"published"}'
            if argv == ["publish"]:
                assert env is not None
                self.assertEqual(env["TOKEN"], canary)
                return "published " + canary
            raise AssertionError(argv)

        result = self.release.publish(
            self.root,
            config,
            command_runner=command,
            process_env={},
        )

        self.assertTrue(result.completed)
        self.assertEqual(events, [(("artifact", "1.2.0"), None), (("publish",), canary), (("artifact", "1.2.0"), None)])
        self.assertNotIn(canary, repr(result))
        self.assertNotIn("output", vars(result))

    def test_publish_stops_when_artifact_state_is_published_or_unknown(self):
        self.release.prepare(self.root, self.config())
        commands = []
        for state in ("published", "unknown"):
            def command(argv, *, cwd, env=None, state=state):
                commands.append(tuple(argv))
                return json.dumps({"state": state})

            with self.assertRaisesRegex(self.release.RecoveryRequired, state):
                self.release.publish(self.root, self.config(), command_runner=command, process_env={})
        self.assertEqual(commands, [("artifact", "1.2.0"), ("artifact", "1.2.0")])

    def test_publish_refuses_configuration_changed_after_preparation(self):
        config = self.config()
        self.release.prepare(self.root, config)
        config["checks"] = [["changed-check"]]

        with self.assertRaisesRegex(self.release.RecoveryRequired, "different release configuration"):
            self.release.publish(self.root, config, command_runner=lambda *_args, **_kwargs: '{"state":"absent"}', process_env={})

    def test_failed_publication_requires_fresh_unknown_state_to_stop_a_rerun(self):
        config = self.config()
        self.release.prepare(self.root, config)
        calls = []
        state = {"value": "absent"}

        def command(argv, *, cwd, env=None):
            calls.append(tuple(argv))
            if argv == ["artifact", "1.2.0"]:
                return json.dumps({"state": state["value"]})
            if argv == ["publish"]:
                state["value"] = "unknown"
                raise RuntimeError("interrupted publication")
            raise AssertionError(argv)

        with self.assertRaisesRegex(self.release.RecoveryRequired, "publication command failed"):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        with self.assertRaisesRegex(self.release.RecoveryRequired, "artifact state is unknown"):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(calls, [("artifact", "1.2.0"), ("publish",), ("artifact", "1.2.0")])

    def test_cli_never_prints_a_credential_from_a_failing_publish_child(self):
        canary = "do-not-leak-from-child"
        env_file = self.root.parent / "release.env"
        env_file.write_text("TOKEN='" + canary + "'\n", encoding="utf-8")
        publisher = self.root.parent / "publish"
        publisher.write_text("#!/bin/sh\nprintf '%s\\n' \"$TOKEN\"\nexit 7\n", encoding="utf-8")
        publisher.chmod(0o755)
        artifact = self.root.parent / "artifact"
        artifact.write_text("#!/bin/sh\nprintf '%s\\n' '{\"state\":\"absent\"}'\n", encoding="utf-8")
        artifact.chmod(0o755)
        config = self.config(env_file=env_file)
        config["publication"].update({
            "command": [str(publisher)],
            "artifact_check": [str(artifact)],
            "required_credentials": ["TOKEN"],
        })
        config_path = self.root.parent / "release.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        prepared = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(config_path), "prepare"],
            text=True, capture_output=True,
        )
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        published = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(config_path), "publish"],
            text=True, capture_output=True,
        )
        self.assertNotEqual(published.returncode, 0)
        self.assertNotIn(canary, published.stdout + published.stderr)
        self.assertEqual(published.stderr, "")
        self.assertEqual(json.loads(published.stdout), {
            "command": "publish", "exit_code": 7, "completed_stage": "artifact_absence_verified",
            "error": "publication command failed; inspect remote and artifact state before retrying (command failed)",
        })

    def test_cli_prepare_exposes_only_safe_gradle_diagnostics_after_rollback(self):
        canary = "synthetic-raw-build-secret"
        gradle_script = SCRIPT.resolve().parents[2] / "gradle-run/scripts/gradle_run.py"
        wrapper_root = self.root.parent / "managed-gradle"
        wrapper = [sys.executable, "-S", str(gradle_script), "--root", str(wrapper_root)]
        created = subprocess.run([*wrapper, "create"], capture_output=True, text=True, check=True)
        workflow = json.loads(created.stdout)["workflow"]
        launcher = self.root.parent / "gradlew-synthetic"
        launcher.write_text(f"#!/bin/sh\nprintf '%s\\n' '> Task :{canary} FAILED' 'e: {canary}'\nexit 7\n")
        launcher.chmod(0o755)
        config = self.config(checks=[[
            *wrapper, "run", "--workflow", workflow, "--scope", "targeted", "--question", "Do tests pass?",
            "--", str(launcher),
        ]])
        before = self.snapshot()

        failed = self.cli(config, "prepare")

        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stderr, "")
        self.assertNotIn(canary, failed.stdout)
        self.assertNotIn(str(wrapper_root), failed.stdout)
        outcome = json.loads(failed.stdout)
        self.assertEqual(outcome["command"], "gradle-run run")
        self.assertEqual(outcome["completed_stage"], "release_files_written")
        self.assertEqual(outcome["exit_code"], 7)
        self.assertEqual(outcome["gradle_run"]["exit_status"], 7)
        self.assertEqual(outcome["gradle_run"]["failed_tasks_count"], 1)
        self.assertGreater(outcome["gradle_run"]["failure_fingerprints_count"], 0)
        self.assertEqual(self.snapshot(), before)

    def test_tag_ci_publishes_only_by_pushing_prepared_commit_and_tag_then_verifies(self):
        self.git("tag", "-a", "unrelated", "-m", "Keep local")
        self.git("config", "push.followTags", "true")
        approved = self.root.parent / "publish=library.git"
        subprocess.run(["git", "clone", "--bare", self.remote, approved], check=True, capture_output=True)
        self.git("remote", "set-url", "--push", "origin", str(approved))
        # An explicit push URL takes precedence over pushInsteadOf.
        wrong = self.root.parent / "wrong.git"
        self.git("config", f"url.{wrong}.pushInsteadOf", str(approved))
        self.release.prepare(self.root, self.config(publication_mode="tag-ci"))
        events = []

        def command(argv, *, cwd, env=None):
            events.append(tuple(argv))
            if argv == ["artifact", "1.2.0"]:
                return '{"state":"absent"}' if events.count(tuple(argv)) == 1 else '{"state":"published"}'
            if argv == ["ci", "1.2.0"]:
                return '{"state":"passed"}'
            raise AssertionError(argv)

        self.release.publish(self.root, self.config(publication_mode="tag-ci"), command_runner=command, process_env={})

        self.assertEqual("", self.git("ls-remote", str(approved), "refs/tags/unrelated"))
        self.assertEqual("", self.git("ls-remote", "origin", "refs/tags/1.2.0"))
        self.assertIn(self.git("rev-parse", "1.2.0"), self.git("ls-remote", str(approved), "refs/tags/1.2.0"))
        self.assertEqual(events, [("artifact", "1.2.0"), ("ci", "1.2.0"), ("artifact", "1.2.0")])
        self.assertEqual(self.git("log", "-1", "--format=%s"), "Prepare next development version")
        self.assertEqual(self.read("gradle.properties"), "VERSION_NAME=1.3.0-SNAPSHOT\n")

    def test_artifact_inspection_cannot_change_code_before_publication(self):
        config = self.config()
        self.release.prepare(self.root, config)
        published = []

        def command(argv, *, cwd, env=None):
            if argv == ["artifact", "1.2.0"]:
                self.write("unexpected.txt", "changed during inspection")
                return '{"state":"absent"}'
            published.append(argv)
            return ""

        with self.assertRaises(self.release.RecoveryRequired):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual([], published)

    def test_invalid_check_contract_fails_before_preparation_writes(self):
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.release.prepare(self.root, self.config(checks=["not-an-argv-array"]))
        self.assertEqual(before, self.snapshot())

    def test_checks_observe_release_version_and_cannot_stage_unrelated_work(self):
        config = self.config(checks=[["check"]])
        initial_sha = self.git("rev-parse", "HEAD")

        def command(argv, *, cwd, env=None):
            self.assertEqual("VERSION_NAME=1.2.0\n", self.read("gradle.properties"))
            self.write("unrelated.txt", "must not commit")
            self.git("add", "unrelated.txt")
            return ""

        with self.assertRaises(ValueError):
            self.release.prepare(self.root, config, command_runner=command)
        self.assertEqual(initial_sha, self.git("rev-parse", "HEAD"))

    def test_remote_inspection_failure_is_unknown_and_blocks_preparation(self):
        self.git("remote", "set-url", "origin", str(self.root.parent / "missing.git"))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.release.prepare(self.root, self.config())
        self.assertEqual(before, self.snapshot())
        state = self.release.recover(self.root, self.config(), command_runner=lambda *a, **kw: '{"state":"unknown"}')
        self.assertEqual("unknown", state["remote_tag"])
        self.assertEqual("unknown", state["remote_branch"])

    def test_missing_credentials_prevent_publication(self):
        config = self.config()
        config["publication"]["required_credentials"] = ["TOKEN"]
        self.release.prepare(self.root, config)
        calls = []
        def command(argv, *, cwd, env=None):
            calls.append(argv)
            return '{"state":"absent"}'
        with self.assertRaisesRegex(ValueError, "credentials"):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual([["artifact", "1.2.0"]], calls)

    def test_ci_failure_preserves_release_without_advancing_development(self):
        config = self.config(publication_mode="tag-ci")
        prepared = self.release.prepare(self.root, config)
        def command(argv, *, cwd, env=None):
            return '{"state":"absent"}' if argv[0] == "artifact" else '{"state":"failed"}'
        with self.assertRaises(self.release.RecoveryRequired):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(prepared.release_sha, self.git("rev-parse", "HEAD"))
        self.assertEqual("VERSION_NAME=1.2.0\n", self.read("gradle.properties"))

    def test_tag_push_failure_after_upload_does_not_republish(self):
        config = self.config()
        initial = self.git("rev-parse", "HEAD")
        self.release.prepare(self.root, config)
        hook = self.remote / "hooks/update"
        hook.write_text('#!/bin/sh\ncase "$1" in refs/tags/*) exit 1;; esac\nexit 0\n')
        hook.chmod(0o755)
        published = []
        def command(argv, *, cwd, env=None):
            if argv[0] == "publish":
                published.append(True)
                return ""
            return '{"state":"published"}' if published else '{"state":"absent"}'
        with self.assertRaises(self.release.RecoveryRequired):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/main").split()[0], initial)
        self.assertEqual(self.git("ls-remote", "origin", "refs/tags/1.2.0"), "")
        with self.assertRaises(self.release.RecoveryRequired):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual([True], published)
        self.assertEqual("VERSION_NAME=1.2.0\n", self.read("gradle.properties"))

    def test_failed_check_restores_unchanged_helper_owned_files(self):
        before = self.snapshot()
        def command(argv, *, cwd, env=None):
            raise RuntimeError("failed check")
        with self.assertRaises(RuntimeError):
            self.release.prepare(self.root, self.config(checks=[["check"]]), command_runner=command)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_mid_write_failure_preserves_original_files_and_removes_temps(self):
        before = self.snapshot()
        open_temp = tempfile.NamedTemporaryFile

        def open_broken_temp(*args, **kwargs):
            handle = open_temp(*args, **kwargs)
            def write(data):
                handle.write(data[:1])
                raise OSError("write failed")
            handle.write = write
            return handle

        with patch.object(self.release.tempfile, "NamedTemporaryFile", side_effect=open_broken_temp) as open_file:
            with self.assertRaisesRegex(RuntimeError, "preparation"):
                self.release.prepare(self.root, self.config())
        open_file.assert_called_once()
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_unprepare_restores_the_parent_and_all_release_files_via_cli(self):
        config = self.config()
        config["publication"]["artifact_check"] = [sys.executable, "-c", "print('{{\"state\":\"absent\"}}')"]
        before = self.snapshot()
        parent = self.git("rev-parse", "HEAD")
        prepared = self.release.prepare(self.root, config)

        result = self.cli(config, "unprepare")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "head_sha": parent, "removed_release_sha": prepared.release_sha, "removed_tag": prepared.tag,
        })
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.release.prepare(self.root, config).tag, "1.2.0")

    def test_unprepare_refuses_dirty_workspace_or_diverged_head_and_tag(self):
        config = self.config()
        prepared = self.release.prepare(self.root, config)
        self.git("switch", "--detach")
        self.assert_unprepare_refused(config, "HEAD is not on the prepared release branch")
        self.git("switch", "main")
        self.git("update-index", "--assume-unchanged", "gradle.properties")
        self.assert_unprepare_refused(config, "Git index flags hide workspace changes")
        self.git("update-index", "--no-assume-unchanged", "gradle.properties")
        self.write("untracked", "keep this")
        self.assert_unprepare_refused(config, "state changed")
        self.git("add", "untracked")
        self.assert_unprepare_refused(config, "state changed")
        self.git("commit", "-m", "Later work")
        self.assert_unprepare_refused(config, "tag changed")
        self.git("reset", "--hard", prepared.release_sha)
        self.git("tag", "-f", prepared.tag, "HEAD^")
        self.assert_unprepare_refused(config, "tag changed")
        self.git("tag", "-f", prepared.tag, prepared.release_sha)
        self.assert_unprepare_refused({**config, "next_version": "1.4.0-SNAPSHOT"}, "different release configuration")

    def test_unprepare_refuses_an_active_lock_shared_by_linked_worktrees(self):
        config = self.config()
        self.release.prepare(self.root, config)
        linked = self.root.parent / "linked"
        self.git("worktree", "add", "--detach", str(linked))
        before = self.snapshot()
        with self.release.repository_lock(linked):
            refused = self.cli(config, "unprepare")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("lock is held", json.loads(refused.stdout)["error"])
        self.assertEqual(self.snapshot(), before)

    def test_unprepare_refuses_release_tag_and_remote_refs_containing_the_commit(self):
        config = self.config()
        prepared = self.release.prepare(self.root, config)
        self.git("push", str(self.remote), f"HEAD^:refs/tags/{prepared.tag}")
        self.assert_unprepare_refused(config, "release tag exists remotely")
        git(self.remote, "update-ref", "-d", f"refs/tags/{prepared.tag}")
        self.git("switch", "-c", "later")
        self.git("commit", "--allow-empty", "-m", "Descendant of prepared release")
        self.git("switch", "main")
        self.git("tag", "-a", "other-tag", "later", "-m", "Other tag")
        for source, target in (("later", "refs/heads/other"), ("refs/tags/other-tag", "refs/tags/other-tag")):
            with self.subTest(ref=target):
                self.git("push", str(self.remote), f"{source}:{target}")
                self.assert_unprepare_refused(config, "remote branch or tag contains")
                git(self.remote, "update-ref", "-d", target)

    def test_unprepare_refuses_missing_or_unresolvable_remote_state(self):
        config = self.config()
        self.release.prepare(self.root, config)
        shallow = self.root / ".git/shallow"
        shallow.write_text(self.git("rev-parse", "HEAD^") + "\n")
        self.assert_unprepare_refused(config, "shallow Git history cannot verify")
        shallow.unlink()
        writer = self.root.parent / "other-write"
        git(self.root.parent, "clone", str(self.remote), str(writer))
        git(writer, "-c", "user.email=test@example.invalid", "-c", "user.name=Release Test",
            "commit", "--allow-empty", "-m", "Unknown remote commit")
        git(writer, "push", "origin", "HEAD:refs/heads/remote-only")
        self.assert_unprepare_refused(config, "history is unverified")
        git(self.remote, "update-ref", "-d", "refs/heads/main")
        self.assert_unprepare_refused(config, "remote branch is absent")
        self.remote.rename(self.remote.with_name("missing.git"))
        self.assert_unprepare_refused(config, "push destination is unverified")

    def test_unprepare_refuses_push_history_after_the_remote_tip_moves_back(self):
        config = self.config()
        self.release.prepare(self.root, config)
        self.git("push", "origin", "HEAD:refs/heads/main")
        self.git("push", "--force", str(self.remote), "HEAD^:refs/heads/main")
        self.assert_unprepare_refused(config, "locally recorded push")

    def test_unprepare_refuses_artifact_uncertainty_and_helper_publication_attempts(self):
        config = self.config()
        self.release.prepare(self.root, config)
        for state in ("unknown", "published"):
            with self.subTest(state=state):
                self.assert_unprepare_refused(config, f"artifact state is {state}", self.artifact(state))
        self.assert_unprepare_refused(config, "artifact state is unknown", self.fail)

        def failed_publisher(argv, **kwargs):
            if argv[0] == "artifact":
                return '{"state":"absent"}'
            raise RuntimeError("simulated interrupted publication")

        with self.assertRaisesRegex(self.release.RecoveryRequired, "publication command failed"):
            self.release.publish(self.root, config, command_runner=failed_publisher)
        self.assert_unprepare_refused(config, "recorded a publication attempt", self.fail)

    def test_unprepare_preserves_the_local_tag_if_git_cannot_finish_deletion(self):
        config = self.config()
        parent = self.git("rev-parse", "HEAD")
        prepared = self.release.prepare(self.root, config)
        (self.root / f".git/refs/tags/{prepared.tag}.lock").touch()
        progress = self.release.Progress()

        with self.assertRaisesRegex(self.release.RecoveryRequired, "unprepare could not finish"):
            self.release.unprepare(self.root, config, command_runner=self.artifact("absent"), progress=progress)

        self.assertEqual(self.git("rev-parse", "HEAD"), parent)
        self.assertEqual(self.git("rev-parse", f"refs/tags/{prepared.tag}"), prepared.release_sha)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(progress.completed_stage, "prepared_commit_removed_from_branch")

    def test_unprepare_leaves_git_state_intact_if_git_reset_cannot_lock_the_index(self):
        config = self.config()
        self.release.prepare(self.root, config)
        index = self.root / ".git/index"
        before = index.read_bytes()
        index.with_suffix(".lock").touch()
        self.assert_unprepare_refused(config, "unprepare could not finish")
        self.assertEqual(index.read_bytes(), before)

    def test_configured_checks_and_publisher_use_independent_timeout_overrides(self):
        config = self.config(checks=[["check"]], command_timeout_seconds=1234, publication_timeout_seconds=4567)
        seen = []

        def command(argv, *, cwd, env=None, timeout=None):
            seen.append((argv[0], timeout))
            if argv[0] == "artifact":
                return '{"state":"published"}' if ("publish", 4567) in seen else '{"state":"absent"}'
            return ""

        with patch.object(self.release, "subprocess_command", side_effect=command):
            self.release.prepare(self.root, config)
            self.release.publish(self.root, config)
        self.assertEqual(seen, [("check", 1234), ("check", 1234), ("artifact", 1234),
                                ("publish", 4567), ("artifact", 1234)])
        defaults = self.release.ReleaseConfig.parse({})
        self.assertEqual((defaults.command_timeout_seconds, defaults.publication_timeout_seconds), (900, 3600))
        for field in ("command_timeout_seconds", "publication_timeout_seconds"):
            for invalid in (True, 0, -1, 14_401, 1.5, "30"):
                with self.subTest(field=field, invalid=invalid), self.assertRaisesRegex(ValueError, field):
                    getattr(self.release.ReleaseConfig.parse({field: invalid}), field)

    def test_prepare_git_add_and_commit_failures_restore_owned_changes(self):
        before = self.snapshot()
        run_git = self.release.run_git
        for operation in ("add", "commit"):
            with self.subTest(operation=operation):
                def fail_git(root, args, **kwargs):
                    if args[0] == operation:
                        if operation == "add":
                            run_git(root, args, **kwargs)
                        raise ValueError("git failed")
                    return run_git(root, args, **kwargs)

                with patch.object(self.release, "run_git", side_effect=fail_git):
                    with self.assertRaisesRegex(ValueError, "preparation"):
                        self.release.prepare(self.root, self.config())
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_prepare_tag_failure_reports_recovery_and_preserves_the_commit(self):
        run_git = self.release.run_git

        def fail_tag(root, args, **kwargs):
            if args[0] == "tag":
                raise ValueError("git failed")
            return run_git(root, args, **kwargs)

        with patch.object(self.release, "run_git", side_effect=fail_tag):
            with self.assertRaisesRegex(self.release.RecoveryRequired, "prepared release commit"):
                self.release.prepare(self.root, self.config())
        self.assertEqual(self.git("log", "-1", "--format=%s"), "Prepare for release 1.2.0")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("tag"), "")

    def test_cli_preflight_prepare_publish_and_recover(self):
        marker_path = self.root.parent / "published"
        config = self.config(checks=[[
            sys.executable, "-c", "import sys; assert sys.argv[1] == '1.2.0'", "{tag}",
        ]])
        config["publication"]["command"] = [
            sys.executable, "-c",
            "from pathlib import Path; import sys; Path(sys.argv[1]).touch(); print('synthetic-sensitive-output')",
            str(marker_path),
        ]
        config["publication"]["artifact_check"] = [
            sys.executable, "-c", "from pathlib import Path; import json, sys; "
            "print(json.dumps(dict(state='published' if Path(sys.argv[1]).exists() else 'absent')))",
            str(marker_path),
        ]
        path = self.root.parent / "release.json"
        path.write_text(json.dumps(config))
        cli = [sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(path)]
        before = self.snapshot()
        (self.root / "untracked.txt").touch()
        failed = subprocess.run([*cli, "preflight"], capture_output=True, text=True)
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stderr, "")
        self.assertIn("must be clean", json.loads(failed.stdout)["error"])
        (self.root / "untracked.txt").unlink()

        preflight = subprocess.run([*cli, "preflight"], capture_output=True, text=True)
        self.assertEqual(preflight.returncode, 0, preflight.stderr)
        self.assertEqual((preflight.stdout, preflight.stderr), ("", ""))
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(marker_path.exists())
        for phase, field, value in (("prepare", "tag", "1.2.0"), ("publish", "completed", True),
                                    ("recover", "artifact", "published")):
            with self.subTest(phase=phase):
                result = subprocess.run([*cli, phase], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                output = json.loads(result.stdout)
                self.assertEqual(output[field], value)
                if phase == "publish":
                    self.assertEqual(output, {
                        "completed": True, "output": "publication and verification completed",
                    })

    def test_publish_next_version_write_failure_requires_recovery(self):
        config = self.config()
        prepared = self.release.prepare(self.root, config)
        published = []

        def command(argv, *, cwd, env=None):
            if argv[0] == "publish":
                published.append(True)
                return ""
            return '{"state":"published"}' if published else '{"state":"absent"}'

        with patch.object(self.release.os, "fsync", side_effect=OSError("write failed")):
            with self.assertRaisesRegex(self.release.RecoveryRequired, "next development version"):
                self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(self.read("gradle.properties"), "VERSION_NAME=1.2.0\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/main").split()[0], prepared.release_sha)
        self.assertEqual(self.git("ls-remote", "origin", "refs/tags/1.2.0").split()[0], prepared.release_sha)
        with self.assertRaises(self.release.RecoveryRequired):
            self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(published, [True])

    def test_publish_next_version_push_failure_preserves_local_commit_for_recovery(self):
        config = self.config()
        prepared = self.release.prepare(self.root, config)
        artifact_states = iter(('{"state":"absent"}', '{"state":"published"}'))

        def command(argv, *, cwd, env=None):
            return next(artifact_states) if argv[0] == "artifact" else ""

        git_at_destination = self.release.git_at_destination

        def fail_next_push(root, destination, operation, *args, **kwargs):
            if operation == "push" and not kwargs.get("atomic"):
                raise ValueError("next push failed")
            return git_at_destination(root, destination, operation, *args, **kwargs)

        with patch.object(self.release, "git_at_destination", side_effect=fail_next_push):
            with self.assertRaisesRegex(self.release.RecoveryRequired, "next development version"):
                self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(self.git("log", "-1", "--format=%s"), "Prepare next development version")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/main").split()[0], prepared.release_sha)
        self.assertEqual(self.git("ls-remote", "origin", "refs/tags/1.2.0").split()[0], prepared.release_sha)

    def test_divergent_remote_branch_blocks_before_preparation_writes(self):
        base = self.git("rev-parse", "HEAD")
        self.write("remote-only.txt", "remote change")
        self.git("add", "remote-only.txt")
        self.git("commit", "-m", "Remote branch advance")
        self.git("push", "origin", "main")
        # Create a different descendant in this temporary test repository.
        self.git("checkout", "-B", "main", base)
        self.write("local-only.txt", "local change")
        self.git("add", "local-only.txt")
        self.git("commit", "-m", "Local branch advance")
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.release.prepare(self.root, self.config())
        self.assertEqual(before, self.snapshot())

    def test_cleanup_preserves_check_edits_and_staging(self):
        def command(argv, *, cwd, env=None):
            self.write("gradle.properties", "VERSION_NAME=check-owned\n")
            self.git("add", "gradle.properties")
            raise RuntimeError("check failed after writing")
        with self.assertRaises(RuntimeError):
            self.release.prepare(self.root, self.config(checks=[["check"]]), command_runner=command)
        self.assertEqual("VERSION_NAME=check-owned\n", self.read("gradle.properties"))
        self.assertEqual("gradle.properties", self.git("diff", "--cached", "--name-only"))
        self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_exported_credentials_are_removed_from_checks_and_verifiers(self):
        config = self.config(publication_mode="tag-ci", checks=[["check"]])
        config["publication"]["required_credentials"] = ["RELEASE_TEST_TOKEN"]
        seen = []
        def command(argv, *, cwd, env=None):
            probe = [sys.executable, "-c", "import os; print('present' if 'RELEASE_TEST_TOKEN' in os.environ else 'absent')"]
            self.assertEqual("absent", self.release.subprocess_command(probe, cwd=cwd, env=env).strip())
            seen.append(argv[0])
            if argv[0] == "artifact":
                return '{"state":"published"}' if seen.count("artifact") > 1 else '{"state":"absent"}'
            return '{"state":"passed"}'
        with patch.dict(os.environ, {"RELEASE_TEST_TOKEN": "synthetic-only"}):
            self.release.prepare(self.root, config, command_runner=command)
            self.release.publish(self.root, config, command_runner=command)
            self.release.recover(self.root, config, command_runner=command)
        self.assertIn("ci", seen)
        self.assertEqual(3, seen.count("artifact"))

    def test_recovery_needs_only_readback_fields_not_next_version_or_publisher(self):
        config = self.config()
        config.pop("next_version")
        config["publication"].pop("mode")
        config["publication"].pop("command")
        before = self.snapshot()
        calls = []
        def command(argv, *, cwd, env=None):
            calls.append(argv)
            return '{"state":"published"}'
        result = self.release.recover(self.root, config, command_runner=command)
        self.assertEqual("published", result["artifact"])
        self.assertEqual("absent", result["remote_tag"])
        self.assertEqual(result["head_sha"], self.git("rev-parse", "HEAD"))
        self.assertIsNone(result["local_tag_sha"])
        self.assertIsNone(result["config_match"])
        self.assertIsNone(result["destination_match"])
        self.assertNotIn("ci", result)
        self.assertIn(self.git("rev-parse", "HEAD"), result["remote_branch"])
        self.assertEqual([["artifact", "1.2.0"]], calls)
        self.assertEqual(before, self.snapshot())

    def test_recovery_reports_bindings_and_optional_ci_with_no_tag_after_partial_prepare(self):
        config = self.config(publication_mode="tag-ci")
        config["publication"]["required_credentials"] = ["TOKEN"]
        prepared = self.release.prepare(self.root, config)
        calls = []

        def readback(argv, *, cwd, env):
            self.assertNotIn("TOKEN", env)
            calls.append(argv[0])
            return '{"state":"absent"}' if argv[0] == "artifact" else '{"state":"pending"}'

        before = self.snapshot()
        with patch.dict(os.environ, {"TOKEN": "synthetic-recovery-secret"}):
            state = self.release.recover(self.root, config, command_runner=readback)
        self.assertEqual(state["head_sha"], prepared.release_sha)
        self.assertEqual(state["local_tag_sha"], prepared.release_sha)
        self.assertIs(state["config_match"], True)
        self.assertIs(state["destination_match"], True)
        self.assertEqual(state["ci"], "pending")
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.snapshot(), before)

        self.git("tag", "-d", prepared.tag)
        state = self.release.recover(self.root, {**config, "next_version": "1.4.0-SNAPSHOT"}, command_runner=readback)
        self.assertIsNone(state["local_tag_sha"])
        self.assertEqual(state["local_tag"], "absent")
        self.assertIs(state["config_match"], False)
        self.assertIs(state["destination_match"], True)
        self.assertEqual(state["remote_tag"], "absent")

    def test_cli_rejects_malformed_field_types_without_tracebacks_or_writes(self):
        cases = [{"branch": 123}, {"version_key": 123}, {"api_snapshots": []},
                 {"publication_mode": []}, {"branch": ["main"]}]
        for fields in cases:
            with self.subTest(fields=fields):
                config = self.config()
                if "publication_mode" in fields:
                    config["publication"]["mode"] = fields["publication_mode"]
                else:
                    config.update(fields)
                config_path = self.root.parent / "invalid.json"
                config_path.write_text(json.dumps(config))
                before = self.snapshot()
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--root", str(self.root),
                     "--config", str(config_path), "prepare"],
                    capture_output=True, text=True,
                )
                self.assertEqual(1, result.returncode)
                self.assertEqual(result.stderr, "")
                self.assertNotIn("Traceback", result.stdout)
                self.assertIn("must be", json.loads(result.stdout)["error"])
                self.assertEqual(before, self.snapshot())

    def test_publication_keeps_exported_credentials_while_artifact_checks_do_not(self):
        config = self.config()
        config["publication"]["required_credentials"] = ["RELEASE_TEST_TOKEN"]
        self.release.prepare(self.root, config)
        published = []
        def command(argv, *, cwd, env=None):
            probe = [sys.executable, "-c", "import os; print('present' if 'RELEASE_TEST_TOKEN' in os.environ else 'absent')"]
            observed = self.release.subprocess_command(probe, cwd=cwd, env=env).strip()
            if argv[0] == "publish":
                self.assertEqual("present", observed)
                published.append(True)
                return ""
            self.assertEqual("absent", observed)
            return '{"state":"published"}' if published else '{"state":"absent"}'
        with patch.dict(os.environ, {"RELEASE_TEST_TOKEN": "synthetic-only"}):
            self.release.publish(self.root, config, command_runner=command)
        self.assertEqual([True], published)

    def test_release_preserves_crlf_through_preparation_and_next_version(self):
        originals = {}
        for name in ["gradle.properties", "CHANGELOG.md", "library/api/api.txt"]:
            path = self.root / name
            originals[name] = path.read_bytes().replace(b"\n", b"\r\n")
            path.write_bytes(originals[name])
        self.git("add", ".")
        self.git("commit", "-m", "CRLF release fixture")
        config = self.config()
        self.release.prepare(self.root, config)
        self.assertEqual(b"VERSION_NAME=1.2.0\r\n", (self.root / "gradle.properties").read_bytes())
        expected = originals["CHANGELOG.md"].replace(
            b"## Unreleased", b'## Unreleased\r\n\r\n## 1.2.0 <small>2026-09-06</small> { id="1.2.0" }', 1)
        self.assertEqual(expected, (self.root / "CHANGELOG.md").read_bytes())
        self.assertEqual(originals["library/api/api.txt"], (self.root / "library/api/1.2.0.txt").read_bytes())
        published = []
        def command(argv, *, cwd, env=None):
            if argv[0] == "publish":
                published.append(True)
                return ""
            return '{"state":"published"}' if published else '{"state":"absent"}'
        self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertEqual(b"VERSION_NAME=1.3.0-SNAPSHOT\r\n", (self.root / "gradle.properties").read_bytes())
        self.assertEqual(expected, (self.root / "CHANGELOG.md").read_bytes())

    def test_release_date_rejects_alternative_iso_forms_before_writes(self):
        before = self.snapshot()
        for value in ["20260906", "2026-W36-7", "2026-02-30", "2026-9-6"]:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
                    self.release.prepare(self.root, self.config(release_date=value))
                self.assertEqual(before, self.snapshot())
                self.assertFalse((self.root / "library/api/1.2.0.txt").exists())

    def test_tag_ci_ignores_local_dotenv_and_local_publication_credentials(self):
        config = self.config(publication_mode="tag-ci")
        config["publication"]["required_credentials"] = ["CI_ONLY_TOKEN"]
        Path(config["env_file"]).write_text("not a dotenv assignment\n")
        self.release.prepare(self.root, config)
        calls = []
        def command(argv, *, cwd, env=None):
            assert env is not None
            self.assertNotIn("CI_ONLY_TOKEN", env)
            calls.append(argv[0])
            if argv[0] == "ci":
                return '{"state":"passed"}'
            return '{"state":"published"}' if calls.count("artifact") > 1 else '{"state":"absent"}'
        result = self.release.publish(self.root, config, command_runner=command, process_env={})
        self.assertTrue(result.completed)
        self.assertEqual(["artifact", "ci", "artifact"], calls)
        self.assertEqual("VERSION_NAME=1.3.0-SNAPSHOT\n", self.read("gradle.properties"))

    def config(self, **overrides):
        config = {
            "release_version": "1.2.0",
            "next_version": "1.3.0-SNAPSHOT",
            "version_file": "gradle.properties",
            "version_key": "VERSION_NAME",
            "branch": "main",
            "remote": "origin",
            "tag": "1.2.0",
            "release_date": "2026-09-06",
            "env_file": str(self.root.parent / "missing-release.env"),
            "changelog": {
                "path": "CHANGELOG.md",
                "unreleased_heading": "## Unreleased",
                "release_heading": "## {version} <small>{date}</small> { id=\"{version}\" }",
            },
            "api_snapshots": "haze-published",
            "checks": [],
            "publication": {
                "mode": "local",
                "command": ["publish"],
                "artifact_check": ["artifact", "{release_version}"],
                "required_credentials": [],
            },
        }
        for key, value in overrides.items():
            if key == "changelog":
                config[key] = value
            elif key == "publication_mode":
                config["publication"] = dict(config["publication"], mode=value)
                if value == "tag-ci":
                    config["publication"].pop("command")
                    config["publication"]["ci_check"] = ["ci", "{release_version}"]
            elif key == "env_file":
                config["env_file"] = str(value)
            else:
                config[key] = value
        return config

    def git(self, *args):
        return git(self.root, *args)

    def cli(self, config, command):
        path = self.root.parent / "test-release-config.json"
        path.write_text(json.dumps(config))
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(path), command],
            capture_output=True, text=True, timeout=12,
        )

    @staticmethod
    def artifact(state):
        return lambda *args, **kwargs: json.dumps({"state": state})

    def assert_unprepare_refused(self, config, message, verifier=None):
        before = self.snapshot(), self.git("show-ref")
        with self.assertRaisesRegex(self.release.RecoveryRequired, message):
            self.release.unprepare(self.root, config, command_runner=verifier or self.artifact("absent"))
        self.assertEqual((self.snapshot(), self.git("show-ref")), before)

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def read(self, relative):
        return (self.root / relative).read_text(encoding="utf-8")

    def snapshot(self):
        return (
            self.git("status", "--porcelain=v2", "--branch"),
            self.read("gradle.properties"),
            self.read("CHANGELOG.md"),
        )


if __name__ == "__main__":
    unittest.main()
