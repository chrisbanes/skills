"""Behavior tests for the carry `ship` check."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("carry_ship.py")
spec = importlib.util.spec_from_file_location("carry_ship", SCRIPT)
assert spec and spec.loader
carry_ship = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = carry_ship
spec.loader.exec_module(carry_ship)

BASE_FILES = {
    "README.md": "# Project\n",
    "docs/guide.md": "Guide\n",
    "docs/agents/triage.md": "Triage\n",
    "notes.md": "Notes\n",
    "src/Main.kt": "package example\n\n// Adds numbers.\nfun add(a: Int, b: Int) = a + b\n",
    "tool.py": "def run():\n    return 1\n",
    "run.sh": "#!/bin/sh\npython tool.py \\\n  --fast\n",
    "lib.c": "int f(void) {\n    // First. \\\n    // Second.\n    return 1;\n}\n",
    "app.js": "// Explain.\nrun();\n",
    "lib/config.py": "# Settings\n",
    "karma.conf.js": "// Karma\n",
    "skills/demo/run.py": "# Demo\n",
    "config.yaml": "key: 1\n",
    "data.bin": "\0\1\2",
}


class CarryShipTest(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        env = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.env = {**os.environ, **env}
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.ship = self.commit(BASE_FILES)

    def tearDown(self):
        subprocess.run(["rm", "-rf", self.repo], check=True)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True, text=True
        ).stdout.strip()

    def reset(self):
        self.git("reset", "-q", "--hard", self.ship)

    def commit(self, files, remove=()):
        for name, content in files.items():
            path = Path(self.repo, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode())
        for name in remove:
            self.git("rm", "-q", name)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "change")
        return self.git("rev-parse", "HEAD")

    def run_check(self, head, ship=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = carry_ship.main(["--repo", self.repo, ship or self.ship, head])
        return status, out.getvalue()

    def assert_rejects(self, head, reason, ship=None):
        status, output = self.run_check(head, ship)
        self.assertEqual(status, carry_ship.REJECT, output)
        self.assertIn(reason, output)

    def edit_kotlin(self, comment):
        source = BASE_FILES["src/Main.kt"].replace("// Adds numbers.", comment)
        return self.commit({"src/Main.kt": source})

    # Accept paths.
    def test_docs_only_change_carries(self):
        head = self.commit({"README.md": "# Project\n\nMore.\n", "docs/guide.md": "Better guide\n"})
        status, output = self.run_check(head)
        self.assertEqual(status, carry_ship.CARRY, output)
        self.assertIn("rule 4: README.md: docs", output)

    def test_plain_comment_change_needs_context_check(self):
        head = self.edit_kotlin("// Adds two numbers.\n//")
        status, output = self.run_check(head)
        self.assertEqual(status, carry_ship.CHECK_CONTEXT, output)
        self.assertIn("src/Main.kt:3 at <head>: +// Adds two numbers.", output)
        self.assertIn("src/Main.kt:3 at <ship head>: -// Adds numbers.", output)

    # Rule 1.
    def test_rejects_non_ancestor(self):
        head = self.commit({"README.md": "# Changed\n"})
        self.assert_rejects(self.ship, "not an ancestor", ship=head)

    def test_rejects_abbreviated_or_unknown_sha(self):
        self.assert_rejects(self.ship[:12], "not a full commit SHA")
        self.assert_rejects("0" * 40, "rev-parse failed")

    # Rule 2.
    def test_rejects_add_and_delete(self):
        self.assert_rejects(self.commit({"docs/new.md": "New\n"}), "status A")
        self.reset()
        self.assert_rejects(self.commit({}, remove=["notes.md"]), "status D")

    def test_rejects_mode_change(self):
        self.git("update-index", "--chmod=+x", "tool.py")
        self.git("commit", "-q", "-m", "mode")
        self.assert_rejects(self.git("rev-parse", "HEAD"), "modes 100644->100755")

    def test_rejects_symlink_type_change(self):
        Path(self.repo, "notes.md").unlink()
        os.symlink("README.md", Path(self.repo, "notes.md"))
        self.assert_rejects(self.commit({}), "status T")

    def test_rejects_binary_change(self):
        self.assert_rejects(self.commit({"data.bin": "\0\3\4"}), "binary change")

    # Rule 3.
    def test_rejects_agent_and_config_paths(self):
        self.assert_rejects(self.commit({"skills/demo/run.py": "# Demo two\n"}), "rules 3-4: skills/demo/run.py")
        self.reset()
        self.assert_rejects(self.commit({"config.yaml": "key: 2\n"}), "rules 3-4: config.yaml")
        self.reset()
        self.assert_rejects(self.commit({"docs/agents/triage.md": "New\n"}), "rules 3-4: docs/agents")

    # Rule 4.
    def test_rejects_markdown_outside_docs(self):
        self.assert_rejects(self.commit({"notes.md": "Changed\n"}), "rules 3-4: notes.md")

    # Rule 5.
    def test_rejects_code_change(self):
        head = self.commit({"tool.py": "def run():\n    return 2\n"})
        self.assert_rejects(head, "not a whole-line comment")

    def test_rejects_trailing_comment_on_code(self):
        head = self.commit({"tool.py": "def run():\n    return 1  # one\n"})
        self.assert_rejects(head, "not a whole-line comment")

    def test_rejects_block_comment_delimiters(self):
        self.assert_rejects(self.edit_kotlin("/* Adds numbers. */"), "not a whole-line comment")

    def test_rejects_directives_and_tool_read_comments(self):
        for comment in (
            "//go:build linux",
            "// +build linux",
            "/// Doc comment with an example",
            "//! Crate docs",
            "// noinspection UnusedSymbol",
            "// eslint-disable-next-line",
            "// language=sql",
            "// swift-tools-version:5.9",
            "// Output: 3",
            "// >>> add(1, 2)",
        ):
            with self.subTest(comment=comment):
                self.assert_rejects(self.edit_kotlin(comment), "directive")
                self.reset()
        for comment in ("#!/usr/bin/env python3", "# -*- coding: utf-8 -*-", "# type: ignore", "# noqa: E501"):
            with self.subTest(comment=comment):
                head = self.commit({"tool.py": f"{comment}\ndef run():\n    return 1\n"})
                self.assert_rejects(head, "directive")
                self.reset()

    def test_rejects_line_continuation(self):
        self.assert_rejects(self.edit_kotlin("// Adds numbers \\"), "line continuation")
        self.reset()
        self.assert_rejects(self.edit_kotlin("// Adds numbers \\  "), "line continuation")

    def test_rejects_comment_after_continued_line(self):
        head = self.commit({"run.sh": "#!/bin/sh\npython tool.py \\\n# Explain options\n  --fast\n"})
        self.assert_rejects(head, "run.sh:3 at <head>: the line before it ends with a line continuation")
        self.reset()
        head = self.commit({"lib.c": BASE_FILES["lib.c"].replace("    // Second.\n", "")})
        self.assert_rejects(head, "lib.c:3 at <ship head>: the line before it ends with a line continuation")

    def test_rejects_embedded_line_breaks(self):
        for separator in ("\u2028", "\u2029", "\r"):
            with self.subTest(separator=repr(separator)):
                head = self.commit({"app.js": f"// Explain.{separator}console.log(1);\nrun();\n"})
                self.assert_rejects(head, "line break character")
                self.reset()

    def test_rejects_extra_trailing_carriage_return(self):
        self.assert_rejects(self.commit({"app.js": "// Explain.\r\r\nrun();\n"}), "line break character")

    def test_numbers_lines_across_joined_hunks(self):
        self.git("config", "diff.interHunkContext", "10")
        Path(self.repo, "job.sh").write_text("# one\necho hi\npython tool.py \\\n  --fast\n")
        self.ship = self.commit({})
        head = self.commit({"job.sh": "# uno\necho hi\npython tool.py \\\n# Explain\n  --fast\n"})
        self.assert_rejects(head, "job.sh:4 at <head>: the line before it ends with a line continuation")

    def test_rejects_ruby_magic_comment(self):
        Path(self.repo, "lib.rb").write_text("# shareable_constant_value: none\nX = [1]\n")
        self.ship = self.commit({})
        head = self.commit({"lib.rb": "# shareable_constant_value: literal\nX = [1]\n"})
        self.assert_rejects(head, "directive")

    def test_rejects_config_named_sources(self):
        self.assert_rejects(self.commit({"lib/config.py": "# Settings two\n"}), "rules 3-4: lib/config.py")
        self.reset()
        self.assert_rejects(self.commit({"karma.conf.js": "// Karma two\n"}), "rules 3-4: karma.conf.js")

    def test_compares_whole_repository_from_subdirectory(self):
        self.git("config", "diff.relative", "true")
        head = self.commit({"tool.py": "def run():\n    return 2\n"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = carry_ship.main(["--repo", str(Path(self.repo, "docs")), self.ship, head])
        self.assertEqual(status, carry_ship.REJECT, out.getvalue())
        self.assertIn("tool.py", out.getvalue())

    def test_rejects_ignored_submodule_update(self):
        Path(self.repo, ".gitmodules").write_text('[submodule "dep"]\n\tpath = dep\n\turl = ./dep\n\tignore = all\n')
        self.git("add", ".gitmodules")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.ship},dep")
        self.git("commit", "-q", "-m", "submodule")
        self.ship = self.git("rev-parse", "HEAD")
        self.git("update-index", "--cacheinfo", f"160000,{self.ship},dep")
        self.git("commit", "-q", "-m", "bump")
        self.assert_rejects(self.git("rev-parse", "HEAD"), "modes 160000->160000")


if __name__ == "__main__":
    unittest.main()
