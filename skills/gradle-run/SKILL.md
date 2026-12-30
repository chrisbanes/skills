---
name: gradle-run
description: Use when running Gradle (`gradle`, `./gradlew`, or a `gradlew*` script), diagnosing a Gradle build, test, lint, warning, or failure, or resuming a gradle-run workflow.
---

# Gradle run

## Core principle

Treat complete Gradle output as a temporary, sensitive artifact. Every
agent-initiated Gradle command runs through the compact-output wrapper; never
stream, `tee`, paste, or reopen a full build log.

The wrapper identifies its log by a relative name. In bounded summaries and
ledgers it masks labelled credentials, well-known token formats, and the exact
values from `--env-file` or secret-named environment variables. Other formats
can survive, so check before quoting or sharing those outputs and replace any
remaining secret with `[REDACTED]`, including in handoffs and the final response.

Every wrapper invocation is the entire shell command for that tool call.
Prefixes, assignments, conditionals, pipes, command chains, and follow-up
inspection invalidate lifecycle evidence even when Gradle succeeds. When Gradle
needs credentials from a file of `export NAME=value` lines, pass that file with
`run --env-file <path>` instead of sourcing it; the wrapper loads it without
printing values and masks them.

## Procedure

1. Classify the request before running a wrapper command. For command-only
   guidance or review of supplied evidence, use the relevant reference to
   write the command or interpret the evidence, then finish with the answer.
   For authorized execution, reuse a current successful result when unchanged
   inputs already answer the question. A focused task that validates another
   change is incidental; build/check/warning/failure work is Gradle-centered.
2. Resolve this skill directory. If `python3` or `scripts/gradle_run.py` is
   unavailable (a failing standalone wrapper call shows this), stop and report that
   prerequisite; never run Gradle directly as a fallback. Invoke the project's
   designated entrypoint (normally `./gradlew`) as provided; do not read its
   source to second-guess it or substitute another launcher script.
3. Run Gradle through the wrapper in one call, with the narrowest task that
   answers a non-empty verification question:

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py run --scope targeted \
     --question "Does :module:test pass after this change?" -- \
     ./gradlew :module:test
   ```

   A passing run finishes its own workflow and reports `"finished": true`. A
   failing or interrupted run keeps its workflow and reports its `workflow`
   ID; pass `--workflow <id>` to every later run for this task, so repeated
   commands and failures are detected, and finish that workflow at the end.
   The wrapper supplies `--console=plain` and `--no-scan` unless console
   behavior was selected or the user authorized `--scan`. Add
   `--warning-mode all` only for warning discovery or an explicit request. On
   `workflow is busy`, wait for the execution owner.

   For a lost session, busy workflow, unknown outcome or status review, follow
   [status and recovery](references/status-and-recovery.md) with the workflow
   ID (a one-call run prints it to stderr before Gradle starts) and `--root`. Keep uncertain work
   unresolved until ownership is established. Hold reruns, replacement
   workflows, cleanup and `finish`.
4. For incidental validation, stay in the current agent. Do not substitute
   compilation for requested fixture tests, or skip a requested run because it
   may find no tests; run it and report that caveat. Read only the bounded JSON
   summary; report both the managed wrapper and nested Gradle task, the
   question, and its bounded answer.
5. For Gradle-centered work, keep diagnosis, repository edits, and wrapper
   execution with the current implementation owner by default. Delegate a
   bounded read-only investigation only when it offers useful independent
   analysis. Select and brief an optional helper using the shared
   [selection and handoff reference](../delegation/references/subagent-selection.md).
   Keep one wrapper execution owner at a time; a helper reports evidence and
   recommendations to that owner. Continue directly when no helper is available.
6. Reuse actionable summaries, group warnings/failures by
   fingerprint, and return source/line evidence plus the narrowest next command.
   Run broad only for an aggregate question that targeted evidence cannot
   answer. On a repeated primary source/compiler fingerprint, stop rebuilding;
   inspect the cited source line and nearby declaration, import, or receiver
   context before revising the diagnosis. Verify each source change with the
   same wrapper and narrowest applicable task. In the final diagnosis, name the
   focused inspection as the next action; do not claim a source fix before it.
   A new question does not permit a blind repeat: rerunning an unchanged task
   under a relabeled question is still a repeat.
7. On interruption, use the wrapper's recorded signal and bounded partial
   diagnostics; it owns process-group/process-tree cleanup and durable ledger
   updates. Only logs still represented by the bounded recent-run ledger remain.
   If a bounded result reports cache access denied before Gradle starts, report
   the exact path and recommend only an explicit writable-root entry for that
   existing cache directory, for the user to authorize. Stop there: do not
   apply it, plan a follow-up rerun, `finish`, or new workflow, disable the
   sandbox, or relocate caches.
   If a bounded result reports `java.net.SocketException: Operation not
   permitted`, a socket call was denied; do not treat it as a source failure.
   Report the exact error and check whether local (loopback) networking is
   already allowed (`sandbox.network.allowLocalBinding` in Claude Code). If it
   is not, or you cannot tell, recommend only that permission for the user to
   authorize, without promising a fix. If it is, say this may be a known macOS
   limit: the permission does not match `::ffff:127.0.0.1`, which Java uses by
   default, and process-isolated Gradle workers do not inherit the IPv4
   workaround ([sandbox-runtime #494](https://github.com/anthropic-experimental/sandbox-runtime/issues/494),
   [gradle #38836](https://github.com/gradle/gradle/issues/38836)). Stop there
   in either case, as above; never disable the sandbox.
8. Finish after the last requested validation (targeted or broad) passes, or
   report unresolved fingerprints and why validation cannot continue. In the
   final response, quote each non-empty `--question` and give its bounded
   answer; command history is not a substitute for reported evidence. If the
   workflow is not already finished, run:

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py finish --workflow <id>
   ```

   Report that finishing removed only wrapper-owned logs. A finished known ID
   is idempotent; an unknown ID or active workflow fails closed and leaves files
   in place. This skill does not constrain unrelated review, implementation, or
   subagents.
