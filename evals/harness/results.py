from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, TypeVar


class FingerprintMismatch(ValueError):
    """Raised when a persisted result belongs to another experiment."""


T = TypeVar("T")


def result_fingerprint(
    *,
    case_digest: str,
    arm: str,
    skill_sha: str,
    codex_version: str | None,
    model: str,
    reasoning: str,
    judge_model: str | None = None,
    judge_reasoning: str | None = None,
    judge_protocol_digest: str | None = None,
    skill_catalog_digest: str | None = None,
    runtime: str = "codex",
    runtime_version: str | None = None,
    judge_runtime: str = "codex",
    judge_runtime_version: str | None = None,
    builtin_skills: tuple[str, ...] | None = None,
) -> str:
    fields: dict[str, Any] = {
        "arm": arm,
        "case_digest": case_digest,
        "model": model,
        "reasoning": reasoning,
        "skill_sha": skill_sha,
    }
    # codex/codex keeps exactly the legacy field set so existing runs still resume.
    if runtime == judge_runtime == "codex":
        fields["codex_version"] = codex_version
    else:
        if codex_version is not None:
            fields["codex_version"] = codex_version
        fields["runtime"] = runtime
        fields["runtime_version"] = runtime_version
        fields["judge_runtime"] = judge_runtime
        fields["judge_runtime_version"] = judge_runtime_version
    if judge_model is not None:
        fields["judge_model"] = judge_model
    if judge_reasoning is not None:
        fields["judge_reasoning"] = judge_reasoning
    if judge_protocol_digest is not None:
        fields["judge_protocol_digest"] = judge_protocol_digest
    if skill_catalog_digest is not None:
        fields["skill_catalog_digest"] = skill_catalog_digest
    if builtin_skills is not None:
        fields["builtin_skills"] = sorted(builtin_skills)
    encoded = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def write_text_atomically(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False,
        ) as output:
            temporary = Path(output.name)
            output.write(text)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_result(path: Path, fingerprint: str, payload: dict[str, Any]) -> None:
    document = {"fingerprint": fingerprint, "payload": payload}
    write_text_atomically(path, json.dumps(document, indent=2, sort_keys=True) + "\n")


def load_result(path: Path, fingerprint: str) -> dict[str, Any]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("fingerprint") != fingerprint:
        raise FingerprintMismatch(f"result fingerprint mismatch: {path}")
    payload = document.get("payload")
    if not isinstance(payload, dict):
        raise ValueError(f"result payload must be an object: {path}")
    return payload


def run_with_one_retry(
    operation: Callable[[], T], retryable: Callable[[T], bool]
) -> tuple[T, int]:
    result = operation()
    if not retryable(result):
        return result, 0
    return operation(), 1
