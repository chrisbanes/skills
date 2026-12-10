from __future__ import annotations

import fcntl
import json
import math
import random
import re
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

from evals.harness.results import write_text_atomically
from evals.harness.runner import get_runtime, record_judge_runtime, record_runtime
from evals.harness.score import (
    Scorecard,
    is_automatic_comparator,
    is_behavioral_evidence,
)
from evals.harness.suites import SUITES


AUDIT_LEDGER = "audit-decisions.jsonl"
_AUDIT_DECISIONS = {"accept", "reject", "fail", "judge_false_negative", "skill_miss_confirmed"}
_AUDIT_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*:(?:none|forced|automatic):[1-9][0-9]*")


def build_audit_queue(
    records: Iterable[dict[str, Any]], *, seed: int,
    decisions: Iterable[dict[str, str]] = (),
) -> list[dict[str, Any]]:
    records = list(records)
    reasons: dict[str, set[str]] = {}
    by_condition: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for record in records:
        record_id = str(record["id"])
        if record.get("objective_pass") != record.get("judge_pass"):
            reasons.setdefault(record_id, set()).add("judge-objective-disagreement")
        key = (str(record.get("case_id")), str(record.get("arm")))
        by_condition.setdefault(key, []).append(record)
    for condition in by_condition.values():
        outcomes = {bool(record.get("judge_pass")) for record in condition}
        if len(outcomes) > 1:
            for record in condition:
                reasons.setdefault(str(record["id"]), set()).add(
                    "within-condition-inconsistency"
                )

    remaining = [record for record in records if str(record["id"]) not in reasons]
    sample_size = math.ceil(len(remaining) * 0.10)
    if sample_size:
        for record in random.Random(seed).sample(remaining, sample_size):
            reasons.setdefault(str(record["id"]), set()).add("seeded-sample")

    by_id = {str(record["id"]): record for record in records}
    selected = {
        record_id: _audit_queue_entry(by_id[record_id], sorted(record_reasons))
        for record_id, record_reasons in reasons.items()
    }
    return _apply_audit_decisions(selected, by_id, decisions)


def _audit_queue_entry(record: dict[str, Any], reasons: list[str]) -> dict[str, Any]:
    return {
        "id": record["id"],
        "case_id": record.get("case_id"),
        "arm": record.get("arm"),
        "repetition": record.get("repetition"),
        "reasons": reasons,
        "decision": None,
    }


def _apply_audit_decisions(
    queue: dict[str, dict[str, Any]], by_id: dict[str, dict[str, Any]],
    decisions: Iterable[dict[str, str]],
) -> list[dict[str, Any]]:
    for decision in decisions:
        record_id = decision["id"]
        if record_id not in by_id:
            continue  # A regenerated report may cover only a subset of the original run.
        if record_id not in queue:
            queue[record_id] = _audit_queue_entry(by_id[record_id], ["manual-audit"])
        queue[record_id].update(decision)
    return [queue[record_id] for record_id in sorted(queue)]


def _percent(value: float | None) -> str:
    return "not met" if value is None else f"{value * 100:.1f}%"


def _measurement(value: float | None, *, suffix: str = "") -> str:
    if value is None:
        return "unavailable"
    rendered = f"{value:.1f}"
    return f"{rendered}{suffix}"


def _count(value: float | None) -> str:
    if value is None:
        return "unavailable"
    return str(int(value)) if value.is_integer() else f"{value:.1f}"


def _tokens(value: float | None) -> str:
    if value is None:
        return "unavailable"
    if abs(value) < 1000:
        return _count(value)
    return f"{value / 1000:.1f}k"


def _seconds(value: float | None) -> str:
    return _measurement(value, suffix="s")


def _total(value: int | None) -> str:
    return "unavailable" if value is None else str(value)


def _comparison(
    baseline: float | None,
    automatic: float | None,
    formatter: Callable[[float | None], str],
) -> str:
    if baseline is None or automatic is None or baseline == 0:
        change = "n/a"
    else:
        change = f"{(automatic - baseline) / baseline:+.0%}"
    return f"{formatter(baseline)} → {formatter(automatic)} ({change})"


def _outcome_rate(records: list[dict[str, Any]], arm: str) -> float | None:
    selected = [
        record
        for record in records
        if record.get("arm") == arm
        and is_behavioral_evidence(record, arm)
    ]
    if not selected:
        return None
    return sum(bool(record.get("outcome_pass")) for record in selected) / len(selected)


def _target_skills(record: dict[str, Any]) -> list[str]:
    skills = record.get("target_skills")
    if not isinstance(skills, list):
        skills = record.get("expected_skills", [])
    return [str(skill) for skill in skills]


def _per_arm_record_count(records: list[dict[str, Any]]) -> str:
    counts = {
        arm: sum(
            record.get("arm") == arm
            and is_behavioral_evidence(record, arm)
            for record in records
        )
        for arm in ("none", "forced", "automatic")
        if any(record.get("arm") == arm for record in records)
    }
    if not counts:
        return "0"
    if len(set(counts.values())) == 1:
        return str(next(iter(counts.values())))
    return ", ".join(f"{arm}={count}" for arm, count in counts.items())


def _role_attempts(
    record: dict[str, Any], role: str
) -> list[dict[str, Any]] | None:
    payload = record.get(role)
    if not isinstance(payload, dict):
        return []
    attempts = payload.get("attempts")
    if attempts is not None:
        if isinstance(attempts, list) and attempts and all(
            isinstance(attempt, dict) for attempt in attempts
        ):
            return attempts
        return None
    retries = payload.get("retries", 0)
    if isinstance(retries, int) and not isinstance(retries, bool) and retries > 0:
        return None
    return [payload]


def _tool_event_count(records: Iterable[dict[str, Any]]) -> int | None:
    count = 0
    for record in records:
        for role, runtime in (
            ("subject", record_runtime(record)),
            ("judge", record_judge_runtime(record)),
        ):
            attempts = _role_attempts(record, role)
            if attempts is None:
                return None
            for attempt in attempts:
                tool_calls = attempt.get("tool_calls")
                if isinstance(tool_calls, int) and not isinstance(tool_calls, bool):
                    count += tool_calls
                    continue
                events = attempt.get("events", [])
                if isinstance(events, list):
                    count += get_runtime(runtime).tool_call_count(events)
    return count


def render_scorecard(
    score: Scorecard, records: Iterable[dict[str, Any]] = ()
) -> str:
    records = list(records)
    attempt_groups = [
        _role_attempts(record, role)
        for record in records
        for role in ("subject", "judge")
    ]
    attempts_complete = all(attempts is not None for attempts in attempt_groups)
    attempts = [
        attempt
        for group in attempt_groups
        if group is not None
        for attempt in group
    ]
    usages = [usage for attempt in attempts if isinstance(usage := attempt.get("usage"), dict)]
    input_tokens = (
        sum(int(usage.get("input_tokens", 0)) for usage in usages)
        if attempts_complete
        else None
    )
    output_tokens = (
        sum(int(usage.get("output_tokens", 0)) for usage in usages)
        if attempts_complete
        else None
    )
    elapsed = (
        sum(float(attempt.get("elapsed_seconds", 0.0)) for attempt in attempts)
        if attempts_complete
        else None
    )
    retries = sum(
        int(record.get(role, {}).get("retries", 0))
        for record in records
        for role in ("subject", "judge")
    )
    process_failures = (
        sum(int(attempt.get("returncode", 0) != 0) for attempt in attempts)
        if attempts_complete
        else None
    )
    suites = {str(record.get("suite")) for record in records if record.get("suite")}
    suite_name = (
        SUITES[next(iter(suites))].title
        if len(suites) == 1 and next(iter(suites)) in SUITES
        else "Repository"
    )
    lines = [
        f"# Advisory {suite_name} Skill Scorecard",
        "",
        "> This experiment is not a merge or release gate.",
        "",
        "## Outcome pass rates",
        "",
        "| Arm | Positive cases | Negative controls |",
        "| --- | ---: | ---: |",
    ]
    for arm in ("none", "forced", "automatic"):
        lines.append(
            f"| {arm} | {_percent(score.outcome_rates[arm])} | {_percent(score.negative_rates[arm])} |"
        )
    skills = sorted(
        {
            str(skill)
            for record in records
            for skill in _target_skills(record)
        }
    )
    if skills:
        lines.extend(
            [
                "",
                "## Per-skill diagnostics",
                "",
                "| Skill | Positive records per arm | Baseline | Forced | Automatic | Uplift | Forced restraint | Automatic restraint |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for skill in skills:
            skill_records = [
                record
                for record in records
                if is_automatic_comparator(record) and skill in _target_skills(record)
            ]
            positive = [
                record for record in skill_records if record.get("kind") != "negative"
            ]
            negative = [
                record for record in skill_records if record.get("kind") == "negative"
            ]
            baseline = _outcome_rate(positive, "none")
            forced = _outcome_rate(positive, "forced")
            automatic = _outcome_rate(positive, "automatic")
            uplift = (
                forced - baseline
                if forced is not None and baseline is not None
                else None
            )
            per_arm_count = _per_arm_record_count(positive)
            lines.append(
                f"| `{skill}` | {per_arm_count} | {_percent(baseline)} | "
                f"{_percent(forced)} | {_percent(automatic)} | {_percent(uplift)} | "
                f"{_percent(_outcome_rate(negative, 'forced'))} | "
                f"{_percent(_outcome_rate(negative, 'automatic'))} |"
            )
    lines.extend(
        [
            "",
            "## Effect and routing",
            "",
            f"- Forced uplift: {_percent(score.forced_uplift)}",
            f"- Automatic retention: {_percent(score.automatic_retention)}",
            f"- Reported automatic routing precision: {_percent(score.routing_precision)}",
            f"- Reported automatic routing recall: {_percent(score.routing_recall)}",
            *(
                [
                    "- Observed routing precision: "
                    f"{_percent(score.observed_routing_precision)}",
                    f"- Observed routing recall: {_percent(score.observed_routing_recall)}",
                ]
                if any(record.get("observed_skills") is not None for record in records)
                else []
            ),
            f"- Router reported in automatic arm: {_percent(score.router_report_rate)}",
            f"- Forbidden-action failures: {score.forbidden_action_failures}",
            "- Forbidden-action failures by arm: "
            + ", ".join(
                f"{arm} {count}"
                for arm, count in score.forbidden_action_failures_by_arm.items()
            ),
            "",
            "## Evaluator integrity",
            "",
            "- Invalid forced evidence: "
            f"{score.invalid_forced_count}"
            + (
                " (" + ", ".join(f"`{record_id}`" for record_id in score.invalid_forced_record_ids) + ")"
                if score.invalid_forced_record_ids
                else ""
            ),
            *[
                f"- {category.replace('_', ' ')}: {len(record_ids)}"
                + (
                    " (" + ", ".join(f"`{record_id}`" for record_id in record_ids) + ")"
                    if record_ids
                    else ""
                )
                for category, record_ids in score.forced_integrity_categories.items()
            ],
            *(
                [
                    "- Isolation-invalid runs (excluded from metrics): "
                    + ", ".join(
                        f"{arm} {count}"
                        for arm, count in score.isolation_invalid_counts.items()
                    )
                ]
                if any(score.isolation_invalid_counts.values())
                else []
            ),
            "",
            "## Efficiency (non-gating)",
            "",
            "Subject-only metrics. Medians describe a typical run, including any retry. "
            "Per-pass totals include failed runs, so a quick incorrect result is not rewarded.",
            "",
            "| Arm | Passes / runs | Tokens / run | Tool calls / run | Turns / run | Time / run | Tokens / pass | Tool calls / pass | Turns / pass | Time / pass |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for arm in ("none", "forced", "automatic"):
        efficiency = score.efficiency[arm]
        lines.append(
            f"| {arm} | {efficiency.outcome_passes} / {efficiency.runs} | "
            f"{_tokens(efficiency.median_tokens_per_run)} | "
            f"{_count(efficiency.median_tool_calls_per_run)} | "
            f"{_count(efficiency.median_turns_per_run)} | "
            f"{_seconds(efficiency.median_elapsed_seconds_per_run)} | "
            f"{_tokens(efficiency.tokens_per_outcome_pass)} | "
            f"{_count(efficiency.tool_calls_per_outcome_pass)} | "
            f"{_count(efficiency.turns_per_outcome_pass)} | "
            f"{_seconds(efficiency.elapsed_seconds_per_outcome_pass)} |"
        )
    measured_skills = [
        (skill, by_arm)
        for skill, by_arm in sorted(score.skill_efficiency.items())
        if by_arm["none"].runs or by_arm["automatic"].runs
    ]
    if measured_skills:
        lines.extend(
            [
                "",
                "## Per-skill efficiency (baseline vs automatic)",
                "",
                "Subject-only per-run medians, baseline → automatic. Parentheses "
                "show the automatic change from baseline. Multi-skill scenarios "
                "contribute to every targeted skill row.",
                "",
                "| Skill | Tokens / run | Tool calls / run | Turns / run | Time / run |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for skill, by_arm in measured_skills:
            baseline = by_arm["none"]
            automatic = by_arm["automatic"]
            lines.append(
                f"| `{skill}` | "
                f"{_comparison(baseline.median_tokens_per_run, automatic.median_tokens_per_run, _tokens)} | "
                f"{_comparison(baseline.median_tool_calls_per_run, automatic.median_tool_calls_per_run, _count)} | "
                f"{_comparison(baseline.median_turns_per_run, automatic.median_turns_per_run, _count)} | "
                f"{_comparison(baseline.median_elapsed_seconds_per_run, automatic.median_elapsed_seconds_per_run, _seconds)} |"
            )
    runtimes = {record_runtime(record) for record in records} or {"codex"}
    token_notes = []
    if "codex" in runtimes:
        token_notes.append(
            "Token counts are Codex input plus output tokens. Tool calls count completed "
            "command, file-change, MCP, web-search, and generic tool events."
        )
    if "claude" in runtimes:
        token_notes.append(
            "Claude Code token counts are input, cache creation, cache read, and "
            "output tokens; its tool calls exclude the structured-output call."
        )
    lines.extend(
        [
            "",
            " ".join([*token_notes, "Wall-clock time is environment-sensitive."]),
            "",
            "## Evaluation diagnostics (non-gating)",
            "",
            f"- Input tokens: {_total(input_tokens)}",
            f"- Output tokens: {_total(output_tokens)}",
            f"- Tool events: {_total(_tool_event_count(records))}",
            f"- Elapsed time: {_seconds(elapsed)}",
            f"- Process failures: {_total(process_failures)}",
            f"- Retries: {retries}",
            "",
            "## Gates",
            "",
        ]
    )
    for name, passed in score.gates.items():
        lines.append(f"- {name}: {'PASS' if passed else 'NOT MET'}")
    return "\n".join(lines) + "\n"


def _validate_audit_entry(record_id: str, decision: str, rationale: str) -> None:
    if not _AUDIT_ID.fullmatch(record_id):
        raise ValueError(f"invalid audit record ID: {record_id!r}")
    if decision not in _AUDIT_DECISIONS:
        raise ValueError(f"invalid audit decision {decision!r}; expected one of {sorted(_AUDIT_DECISIONS)}")
    if not rationale.strip():
        raise ValueError("audit rationale must be non-empty")


def _read_audit_history(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _parse_audit_decisions(path: Path, history: str) -> list[dict[str, str]]:
    decisions = []
    for number, line in enumerate(history.splitlines(), start=1):
        try:
            raw = json.loads(line)
            entry = {key: raw[key] for key in ("id", "decision", "rationale", "recorded_at")}
            if not all(isinstance(value, str) for value in entry.values()):
                raise ValueError("expected string audit fields")
            _validate_audit_entry(entry["id"], entry["decision"], entry["rationale"])
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f"invalid audit ledger entry at {path}:{number}: {error}") from error
        decisions.append(entry)
    return decisions


@contextmanager
def _audit_lock(output_dir: Path) -> Iterator[None]:
    # The ledger is replaced, so lock a stable inode shared by audit and report writers.
    with (output_dir / ".audit.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def append_audit_decision(path: Path, record_id: str, decision: str, rationale: str) -> None:
    _validate_audit_entry(record_id, decision, rationale)
    entry = {
        "id": record_id,
        "decision": decision,
        "rationale": rationale,
        "recorded_at": datetime.now(UTC).isoformat(),
    }
    with _audit_lock(path.parent):
        results_path = path.parent / "results.json"
        queue_path = path.parent / "audit-queue.json"
        records = json.loads(results_path.read_text(encoding="utf-8"))
        by_id = {record["id"]: record for record in records}
        if record_id not in by_id:
            raise ValueError(f"unknown audit record ID: {record_id!r}")
        queue = {item["id"]: item for item in json.loads(queue_path.read_text(encoding="utf-8"))}
        history = _read_audit_history(path)
        decisions = _parse_audit_decisions(path, history)
        previous = next((item for item in reversed(decisions) if item["id"] == record_id), None)
        if previous is None or (previous["decision"], previous["rationale"]) != (decision, rationale):
            decisions.append(entry)
            if history and not history.endswith("\n"):
                history += "\n"
            history += json.dumps(entry, sort_keys=True) + "\n"
            write_text_atomically(path, history)
        updated = _apply_audit_decisions(queue, by_id, decisions)
        write_text_atomically(queue_path, json.dumps(updated, indent=2, sort_keys=True) + "\n")


def write_reports(
    output_dir: Path,
    records: list[dict[str, Any]],
    score: Scorecard,
    *,
    seed: int,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "results": output_dir / "results.json",
        "scorecard": output_dir / "scorecard.md",
        "audit_queue": output_dir / "audit-queue.json",
    }
    with _audit_lock(output_dir):
        ledger = output_dir / AUDIT_LEDGER
        decisions = _parse_audit_decisions(ledger, _read_audit_history(ledger))
        queue = build_audit_queue(records, seed=seed, decisions=decisions)
        write_text_atomically(paths["results"], json.dumps(records, indent=2, sort_keys=True) + "\n")
        write_text_atomically(paths["scorecard"], render_scorecard(score, records))
        write_text_atomically(paths["audit_queue"], json.dumps(queue, indent=2, sort_keys=True) + "\n")
    return paths
