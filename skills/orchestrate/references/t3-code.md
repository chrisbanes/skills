# T3 Code binding

The worker's owner is the task lead on the task-lead path and the bot on the
worker path and investigations.

## Rebuild

Verify project, linked environment, and repository before writes. Resolve
[repository facts](../SKILL.md#repository-defaults) from the trusted default
branch. Filter finished rows first ([ledger-gates step 5](workflow/ledger-gates.md))
so per-row `t3_thread_read` / `pull_request_read` calls run only for rows in
view (shared `t3_thread_list` / `pull_request_list` still run; include settled
threads/subagents when recovering handles). Settle coordinator trust per
[coordinator answers](workflow/coordinator-answers.md). Hold affected rows on
incomplete reads; titles alone are ambiguous.

## Authority

Use paginated `t3_thread_read` for activity, hand-backs, user grants, authority
pointers, task-lead answers, and reviewer verdicts.
- **Chat grant / pointer:** read the recorded `messageId` in the thread named
  by the pointer (the original bot thread even after takeover; require an
  original local item, `createdBy: "user"`, no `senderThreadId`; read full
  text if truncated; check later messages for revocation).
- **Task-lead answers:** read the bound task-lead thread.
- **Overrides:** read every thread named in
  [match overrides](workflow/ledger-gates.md#match-overrides).
- **Board pointer:** refetch the issue and event per
  [board authority](workflow/board.md#verify-label-authority).
- **Coordinator answer pointer:** verify per
  [coordinator answers](workflow/coordinator-answers.md).

Run [disposable pre-trial checks](pre-trial-checks.md) once per installed T3
Code version before real tasks.

## Operations

Read this index on every wake; read a linked operation only when reached:

[Launch](t3-code-operations.md#launch) · [Message](t3-code-operations.md#message) · [Review](t3-code-operations.md#review) · [Watch](t3-code-operations.md#watch) · [Merge](t3-code-operations.md#merge) · [Schedule](t3-code-operations.md#schedule) · [Retire](t3-code-operations.md#retire) · [Coordinate](t3-code-operations.md#coordinate)
