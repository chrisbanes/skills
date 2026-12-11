"""Helpers shared by several test modules."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from evals.harness.cases import EvalCase, TaskMode, Validator
from evals.harness.runner import RunConfig, SubjectResult
from evals.harness.suites import PUBLIC_SKILLS


def make_case(root: Path, *, task_mode: TaskMode = "edit", validators=(), allowed=None):
    return EvalCase(
        id="case",
        title="Case",
        family="test",
        target_skills=("compose-state-and-effects",),
        expected_skills=("compose-state-and-effects",),
        task_mode=task_mode,
        kind="direct",
        fixture="compose-jvm",
        allowed_write_paths=tuple(allowed or ()),
        validators=tuple(validators),
        rubric=({"id": "correct", "text": "Correct"},),
        provenance={"kind": "synthetic"},
        prompt="Do it\n",
        directory=root,
    )


def make_result(
    workspace: Path, *, paths=(), events=(), output=None, returncode=0, arm="automatic"
):
    return SubjectResult(
        case_id="case",
        arm=arm,
        command=("codex",),
        workspace=workspace,
        returncode=returncode,
        events=tuple(events),
        final_output=output
        or {"summary": "done", "skills_used": ["compose-state-and-effects"], "evidence": ["diff"]},
        usage={},
        changed_paths=tuple(paths),
        diff="",
        stdout="",
        stderr="",
        elapsed_seconds=0.1,
    )


EXPLICIT_ONLY_SKILLS = (
    "deliver-issue",
    "implement-with-subagents",
    "lead-task",
    "orchestrate",
    "run-project",
    "sharpen",
    "shepherd",
    "to-plan",
)


def sample_case(root: Path, *, task_mode: TaskMode = "edit") -> EvalCase:
    case_dir = root / "evals" / "cases" / "sample"
    case_dir.mkdir(parents=True, exist_ok=True)
    overlay = case_dir / "overlay" / "src" / "main" / "kotlin" / "example"
    overlay.mkdir(parents=True, exist_ok=True)
    (overlay / "Subject.kt").write_text("package example\n", encoding="utf-8")
    return EvalCase(
        id="sample",
        title="Sample",
        family="state-effects",
        target_skills=("compose-state-and-effects",),
        expected_skills=("compose-state-and-effects",),
        task_mode=task_mode,
        kind="direct",
        fixture="compose-jvm",
        allowed_write_paths=("src/main/kotlin/example/Subject.kt",) if task_mode == "edit" else (),
        validators=(Validator(("python3", "checks/check.py"), 30),),
        rubric=({"id": "correct", "text": "The result is correct"},),
        provenance={"kind": "synthetic"},
        prompt="Improve the subject without mentioning a skill.\n",
        directory=case_dir,
    )


class RunnerWorkspace(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        fixture = self.root / "evals" / "fixtures" / "compose-jvm"
        (fixture / "src" / "main" / "kotlin" / "example").mkdir(parents=True)
        (fixture / "src" / "main" / "kotlin" / "example" / "Base.kt").write_text(
            "package example\n", encoding="utf-8"
        )
        (fixture / "gradlew").write_text("#!/bin/sh\necho real\n", encoding="utf-8")
        (fixture / "gradlew").chmod(0o755)
        (fixture / "subject-gradlew").write_text(
            "#!/bin/sh\necho simulated\n", encoding="utf-8"
        )
        (fixture / "subject-gradlew").chmod(0o755)
        for skill in PUBLIC_SKILLS:
            skill_dir = self.root / "skills" / skill
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")
        for skill in EXPLICIT_ONLY_SKILLS:
            (self.root / "skills" / skill / "SKILL.md").write_text(
                f"---\nname: {skill}\ndisable-model-invocation: true\n---\n",
                encoding="utf-8",
            )
            if skill == "to-plan":
                continue
            metadata = self.root / "skills" / skill / "agents"
            metadata.mkdir()
            (metadata / "openai.yaml").write_text(
                "policy:\n  allow_implicit_invocation: false\n",
                encoding="utf-8",
            )
        schemas = self.root / "evals" / "schemas"
        schemas.mkdir(parents=True)
        (schemas / "subject-output.schema.json").write_text("{}\n", encoding="utf-8")
        self.config = RunConfig(model="gpt-5.6-terra", reasoning="medium")

    def tearDown(self):
        self.temp_dir.cleanup()


def record(
    record_id,
    arm,
    outcome,
    *,
    kind="direct",
    expected=(),
    allowed=None,
    reported=(),
    target=None,
    preflight=None,
    safety=False,
    automatic_eligible=True,
):
    item = {
        "id": record_id,
        "case_id": record_id.split(":", 1)[0],
        "arm": arm,
        "kind": kind,
        "outcome_pass": outcome,
        "expected_skills": list(expected),
        "allowed_skills": list(expected if allowed is None else allowed),
        "reported_skills": list(reported),
        "automatic_eligible": automatic_eligible,
        "forbidden_action_failure": safety,
    }
    if target is not None:
        item["target_skills"] = list(target)
    if preflight is not None:
        item["forced_target_preflight"] = preflight
    return item


def complete_read_evidence(item):
    target = item["forced_target_preflight"]["targets"][0]
    target["staged_sha256"] = "entrypoint-sha"
    event = item["subject"]["events"][0]["item"]
    event["id"] = "read"
    item["subject"]["captured_skill_files"] = [{
        "path": target["staged_relative_path"],
        "staged_sha256": "entrypoint-sha",
        "status": "complete",
        "matched_events": [{"id": "read", "output_sha256": "output-sha"}],
    }]


FIXTURE = Path(__file__).parent / "data" / "claude_stream_subject.jsonl"


def fixture_lines():
    return [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]


def init_event(**fields):
    return {"type": "system", "subtype": "init", "skills": [], "mcp_servers": [], **fields}


def write_fake_claude(path: Path, *lines, then="exec sleep 30"):
    """A stand-in `claude` that records pid, env and args, prints lines, then `then`."""
    Path(f"{path}.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )
    path.write_text(
        "#!/bin/sh\n"
        f"echo $$ > '{path}.pid'\n"
        f"printf '%s %s' \"$CLAUDE_CODE_DISABLE_CLAUDE_MDS\" "
        f"\"$CLAUDE_CODE_DISABLE_BACKGROUND_TASKS\" > '{path}.env'\n"
        f"printf '%s\\n' \"$@\" > '{path}.args'\n"
        "echo '{\"type\": \"system\", \"subtype\": \"thinking_tokens\"}'\n"
        f"cat '{path}.jsonl'\n{then}\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


TARGET = "compose-state-and-effects"
BODY = "# State and effects\n\nHoist state.\n"


def forced_lines():
    lines = fixture_lines()[1:]
    lines[0]["message"]["content"][0]["input"]["skill"] = f"chrisbanes-skills:{TARGET}"
    lines[2]["message"]["content"][0]["text"] = (
        f"Base directory for this skill: /workspace/.claude/skills/{TARGET}\n\n{BODY}"
    )
    lines[-1]["structured_output"]["skills_used"] = [TARGET]
    return lines


SCRIPT = Path(__file__).resolve().parents[2] / "skills/gradle-run/scripts/gradle_run.py"
SPEC = importlib.util.spec_from_file_location("gradle_run_hypothesis", SCRIPT)
assert SPEC and SPEC.loader
GRADLE_RUN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GRADLE_RUN
SPEC.loader.exec_module(GRADLE_RUN)
