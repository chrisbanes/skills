import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evals.harness.cases import load_case


REPO_ROOT = Path(__file__).resolve().parents[2]
CASE_ID = "grounded-writing-novel"
SUBJECT_OUTPUT = {"summary": "Reviewed.", "skills_used": [], "evidence": ["read the code"]}
CODEX_EVENTS = [
    {"type": "thread.started", "thread_id": "t"},
    {"type": "item.completed", "item": {"id": "m", "type": "agent_message", "text": json.dumps(SUBJECT_OUTPUT)}},
    {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}},
]
FAKE = "#!/bin/sh\n[ \"$1\" = --version ] && echo 'fake 1.0.0' && exit 0\ncat '{payload}'\n"


class CliEndToEndTest(unittest.TestCase):
    def run_cli(self, *args, expect=0):
        completed = subprocess.run(
            [sys.executable, str(REPO_ROOT / "evals" / "run.py"), *args],
            cwd=self.work, env=self.env, text=True, capture_output=True, timeout=120, check=False,
        )
        self.assertEqual(expect, completed.returncode, completed.stdout + completed.stderr)
        return completed

    def test_every_stage_runs_against_fake_codex_subject_and_claude_judge(self):
        with tempfile.TemporaryDirectory() as temp:
            self.work = Path(temp).resolve()
            bin_dir = self.work / "bin"
            bin_dir.mkdir()
            out = self.work / "out"
            self.assertFalse(out.is_relative_to(REPO_ROOT))
            case = load_case(REPO_ROOT / "evals" / "cases" / CASE_ID / "case.json", REPO_ROOT)
            judge = {
                "criteria": [{"id": item["id"], "pass": True, "evidence": "ok"} for item in case.rubric],
                "overall_pass": True,
                "rationale": "ok",
            }
            for name, lines in (
                ("codex", CODEX_EVENTS),
                ("claude", [{"type": "result", "structured_output": judge, "usage": {"input_tokens": 1}}]),
            ):
                payload = self.work / f"{name}.jsonl"
                payload.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
                (bin_dir / name).write_text(FAKE.format(payload=payload), encoding="utf-8")
                (bin_dir / name).chmod(0o755)
            home = self.work / "home"
            home.mkdir()
            path = f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"
            for name in ("codex", "claude"):
                self.assertEqual(str(bin_dir / name), shutil.which(name, path=path))
            self.env = {
                "PATH": path, "HOME": str(home),
                "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
            }
            judge_args = ("--judge-runtime", "claude", "--judge-model", "j", "--judge-reasoning", "low")
            self.run_cli(
                "run", "--execute", "--output-dir", str(out), "--model", "m", "--reasoning", "low",
                *judge_args, "--suite", "workflows-writing", "--case", CASE_ID, "--arm", "none", "--repetitions", "1",
                "--subject-cost-per-call-usd", "0", "--judge-cost-per-call-usd", "0",
            )
            artifacts = {"results.json", "scorecard.md", "audit-queue.json"}
            run_files = {path.name for path in out.iterdir()}
            self.assertLessEqual(artifacts, run_files)
            (record,) = json.loads((out / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(CASE_ID, record["case_id"])
            self.assertEqual(SUBJECT_OUTPUT, record["subject"]["final_output"])
            self.assertEqual(1, len(list((out / "judge-packets").glob("*.json"))))
            self.assertEqual(1, len(list((out / "subject-stdout").rglob("*.jsonl"))))
            for stage, scorecard in (("report", out / "scorecard.md"), ("regrade", out / "regraded" / "scorecard.md")):
                completed = self.run_cli(stage, "--output-dir", str(out))
                self.assertEqual(str(scorecard), completed.stdout.strip())
                self.assertTrue(scorecard.is_file())
            completed = self.run_cli("judge", "--execute", "--output-dir", str(out), *judge_args)
            self.assertIn("1 eligible persisted packets", completed.stdout)
            self.assertTrue(list(out.rglob("rejudg*")), sorted(p.name for p in out.iterdir()))
            completed = self.run_cli("rejudged-report", "--output-dir", str(out))
            self.assertTrue(Path(completed.stdout.strip()).is_file())
            completed = self.run_cli(
                "audit", "--output-dir", str(out), "--id", record["id"],
                "--decision", "accept", "--rationale", "checked",
            )
            ledger = Path(completed.stdout.strip())
            self.assertEqual(out / "audit-decisions.jsonl", ledger)
            self.assertEqual(record["id"], json.loads(ledger.read_text(encoding="utf-8"))["id"])
