---
name: gradle-run
description: Use when running Gradle (`gradle`, `./gradlew`, or a `gradlew*` script), diagnosing a Gradle build, test, lint, warning, or failure, or resuming a gradle-run workflow.
---

# Gradle run

## Core principle

Treat complete Gradle output as a temporary, sensitive artifact. Every agent-initiated Gradle command runs through the compact-output wrapper as the **entire shell command** for that tool call—no prefixes, assignments, conditionals, pipes, command chains, or follow-up inspection, because they invalidate lifecycle evidence even when Gradle succeeds. Never stream, `tee`, paste, or reopen a full build log.

The wrapper masks labelled credentials, common tokens, and exact values from `--env-file` or secret-named environment variables, but other formats can survive—check bounded outputs before quoting or sharing and replace any remaining secret with `[REDACTED]`. When Gradle needs credentials from an `export NAME=value` file, pass `run --env-file <path>` instead of sourcing it.

## Procedure

1. Classify the request first. For command-only guidance or supplied-evidence review, answer directly using the relevant reference. For authorized execution, reuse a current passing result when unchanged inputs already answer the question. Focused work validating another change is incidental; build/check/warning/failure work is Gradle-centered.
2. Resolve this skill directory. If `python3` or `scripts/gradle_run.py` is unavailable, stop and report that prerequisite—never fall back to raw Gradle. Invoke the project's designated entrypoint (usually `./gradlew`) as provided without reading it to second-guess or replace it.
3. Run Gradle in one call with the narrowest task answering a non-empty verification question:

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py run --scope targeted \
     --question "Does :module:test pass after this change?" -- \
     ./gradlew :module:test
   ```

   Passing runs self-finish (`"finished": true`). Failing or interrupted runs keep a workflow and report its `workflow` ID (also printed to stderr before Gradle starts); pass `--workflow <id>` to every later run for this task so repeats are tracked, and finish it at the end. The wrapper adds `--console=plain` and `--no-scan` by default (unless overridden or `--scan` is user-authorized); pass `--warning-mode all` only for warning discovery or an explicit request. On `workflow is busy`, wait for the owner.

   For lost sessions, busy workflows, unknown outcomes, or status review, follow [status and recovery](references/status-and-recovery.md) with the workflow ID and `--root`. Hold reruns, replacement workflows, cleanup, and `finish` while uncertain.
4. For incidental validation, stay in the current agent. Never substitute compilation for requested fixture tests or skip a requested run because it might find no tests—run it and report the caveat. Read only the bounded JSON summary and report the wrapper command, nested Gradle task, question, and bounded answer.
5. For Gradle-centered work, keep diagnosis, edits, and wrapper execution with the current owner by default. Delegate a bounded read-only helper only when independent analysis adds value, selected via [selection and handoff reference](../delegation/references/subagent-selection.md). Keep one wrapper execution owner at a time; continue directly if no helper is available.
6. Reuse actionable summaries, group warnings/failures by fingerprint, and return source/line evidence plus the narrowest next command. Run broad only for aggregate questions targeted evidence cannot answer. On a repeated primary source/compiler fingerprint, stop rebuilding and inspect the cited source line and nearby declarations, imports, or receivers before revising—name that inspection as the next action and never claim a source fix first. Relabeling `--question` on an unchanged task is still a repeat.
7. On interruption, use the wrapper's recorded signal and bounded partial diagnostics; it owns process-tree cleanup and ledger updates. If a bounded result reports cache access denied before Gradle starts, report the exact path and recommend only an explicit writable-root entry for that existing cache directory, then **stop**—do not apply it, plan a rerun, `finish`, open a new workflow, disable the sandbox, or relocate caches.
8. Finish after the last requested validation passes or report unresolved fingerprints and why validation cannot continue. Quote every non-empty `--question` with its bounded answer (command history does not substitute for reported evidence). If the workflow is not already finished, run:

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py finish --workflow <id>
   ```

   Report that finishing removed only wrapper-owned logs. A finished known ID is idempotent; an unknown ID or active workflow fails closed. This skill does not constrain unrelated review, implementation, or subagents.
