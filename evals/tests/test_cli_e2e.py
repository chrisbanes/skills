import json
import os
import shlex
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
# The first call prints the payload; later calls print the second one.

def fake_script(payload, second):
    called, payload, second = (shlex.quote(str(x)) for x in (f"{payload}.called", payload, second))
    return (
        "#!/bin/sh\n[ \"$1\" = --version ] && echo 'fake 1.0.0' && exit 0\n"
        f"if [ -e {called} ]; then cat {second}; else touch {called}; cat {payload}; fi\n"
    )


class FakeScriptTest(unittest.TestCase):
    def test_payload_paths_with_apostrophes_are_quoted(self):
        with tempfile.TemporaryDirectory(prefix="o'q-") as temp:
            work = Path(temp)
            payload, second = work / "p.jsonl", work / "s.jsonl"
            payload.write_text("first\n", encoding="utf-8")
            second.write_text("second\n", encoding="utf-8")
            script = work / "fake"
            script.write_text(fake_script(payload, second), encoding="utf-8")
            script.chmod(0o755)
            outputs = []
            for _ in range(2):
                completed = subprocess.run([str(script)], text=True, capture_output=True, timeout=30, check=False)
                self.assertEqual(0, completed.returncode, completed.stderr)
                outputs.append(completed.stdout)
            self.assertEqual(["first\n", "second\n"], outputs)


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
            second_judge = {**judge, "rationale": "second"}
            for name, lines, second in (
                ("codex", CODEX_EVENTS, CODEX_EVENTS),
                ("claude", [{"type": "result", "structured_output": judge, "usage": {"input_tokens": 1}}],
                 [{"type": "result", "structured_output": second_judge, "usage": {"input_tokens": 1}}]),
            ):
                payload = self.work / f"{name}.jsonl"
                second_payload = self.work / f"{name}.second.jsonl"
                for path_, content in ((payload, lines), (second_payload, second)):
                    path_.write_text("".join(json.dumps(line) + "\n" for line in content), encoding="utf-8")
                (bin_dir / name).write_text(fake_script(payload, second_payload), encoding="utf-8")
                (bin_dir / name).chmod(0o755)
            home = self.work / "home"
            home.mkdir()
            path = f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"
            # Case validators run `python3`; resolve it to this interpreter on hosts without /usr/bin/python3.
            (bin_dir / "python3").write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} \"$@\"\n", encoding="utf-8")
            (bin_dir / "python3").chmod(0o755)
            for name in ("codex", "claude", "python3"):
                self.assertEqual(str(bin_dir / name), shutil.which(name, path=path))
            self.env = {
                "PATH": path, "HOME": str(home),
                "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1",
            }
            judge_args = ("--judge-runtime", "claude", "--judge-model", "j", "--judge-reasoning", "low")
            self.run_cli(
                "run", "--execute", "--output-dir", str(out), "--model", "m", "--reasoning", "low",
                *judge_args, "--suite", "workflows-writing", "--case", CASE_ID, "--arm", "none", "--repetitions", "1",
                "--subject-cost-per-call-usd", "0", "--judge-cost-per-call-usd", "0",
            )
            self.assertLessEqual({"results.json", "scorecard.md", "audit-queue.json"}, {p.name for p in out.iterdir()})
            (record,) = json.loads((out / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(CASE_ID, record["case_id"])
            self.assertEqual(SUBJECT_OUTPUT, record["subject"]["final_output"])
            self.assertEqual(judge, record["judge"]["output"])
            self.assertEqual(0, record["judge"]["returncode"])
            self.assertTrue(record["outcome_pass"])
            self.assertEqual(1, len(list((out / "judge-packets").glob("*.json"))))
            self.assertEqual(1, len(list((out / "subject-stdout").rglob("*.jsonl"))))

            # report rewrites the top-level reports in place: remove them so only it can recreate them.
            original = {name: (out / name).read_text(encoding="utf-8") for name in ("results.json", "scorecard.md")}
            for name in (*original, "audit-queue.json"):
                (out / name).unlink()
            completed = self.run_cli("report", "--output-dir", str(out))
            self.assertEqual(str(out / "scorecard.md"), completed.stdout.strip())
            for name, content in original.items():
                self.assertEqual(content, (out / name).read_text(encoding="utf-8"))
            self.assertTrue((out / "audit-queue.json").is_file())

            # regrade must replace a stale deterministic grade with the real one.
            raw = out / "raw" / CASE_ID / "none" / "1.json"
            raw_text = raw.read_text(encoding="utf-8")
            stale = json.loads(raw_text)
            stale["payload"].update(objective_pass=False, objective_failures=["stale"])
            raw.write_text(json.dumps(stale), encoding="utf-8")
            self.assertFalse((out / "regraded").exists())
            completed = self.run_cli("regrade", "--output-dir", str(out))
            self.assertEqual(str(out / "regraded" / "scorecard.md"), completed.stdout.strip())
            (regraded,) = json.loads((out / "regraded" / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(record["id"], regraded["id"])
            self.assertEqual((True, []), (regraded["objective_pass"], regraded["objective_failures"]))
            self.assertTrue((out / "regraded" / "scorecard.md").is_file())
            self.assertTrue((out / "regraded" / "audit-queue.json").is_file())
            raw.write_text(raw_text, encoding="utf-8")

            # judge --execute is the second claude call: its different judgment must reach the report.
            completed = self.run_cli("judge", "--execute", "--output-dir", str(out), *judge_args)
            self.assertIn("1 eligible persisted packets", completed.stdout)
            (rejudgment,) = (out / "rejudgments").glob("*/*.json")
            payload = json.loads(rejudgment.read_text(encoding="utf-8"))["payload"]["judge"]
            self.assertEqual(second_judge, payload["output"])
            self.assertEqual(0, payload["returncode"])
            self.assertFalse((out / "rejudged").exists())
            completed = self.run_cli("rejudged-report", "--output-dir", str(out))
            self.assertEqual(str(out / "rejudged" / "scorecard.md"), completed.stdout.strip())
            (rejudged,) = json.loads((out / "rejudged" / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(record["id"], rejudged["id"])
            self.assertEqual(second_judge, rejudged["judge"]["output"])
            self.assertTrue((out / "rejudged" / "scorecard.md").is_file())
            self.assertTrue((out / "rejudged" / "audit-queue.json").is_file())

            completed = self.run_cli(
                "audit", "--output-dir", str(out), "--id", record["id"],
                "--decision", "accept", "--rationale", "checked",
            )
            ledger = Path(completed.stdout.strip())
            self.assertEqual(out / "audit-decisions.jsonl", ledger)
            (entry,) = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual((record["id"], "accept", "checked"), (entry["id"], entry["decision"], entry["rationale"]))
