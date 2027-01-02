# T3 Code binding

The worker's owner is the task lead on the task-lead path and the bot on the
worker path and investigations.

## Rebuild

Verify project, linked environment, and repository before writes. Resolve
[repository facts](../SKILL.md#repository-defaults) from the trusted default
branch. Filter finished rows first ([ledger-gates step 5](workflow/ledger-gates.md))
so per-row `t3_thread_read` / `pull_request_read` calls run only for rows in
view (shared `t3_thread_list` / `pull_request_list` still run; include settled
threads/subagents when recovering handles). Hold affected rows on
incomplete reads; titles alone are ambiguous.

## Authority

Use paginated `t3_thread_read` for activity, hand-backs, user grants, authority
pointers, task-lead answers, and reviewer verdicts.
- **User-typed message:** only this is the user's word. Require a
  `user_message` item with `createdBy: "user"`, no `senderThreadId`, no
  `visibility` or `sourceThreadId`, a `runId` that is not null, and no `:` in
  its `messageId`. Those fields exclude agent sends, scheduled prompts, dialog
  answers, and forked or imported copies. A Plannotator Inbox reply is never
  the user's word. Read the full text if truncated.
- **Sent while idle:** the user-typed message is the first item of its run
  (`view: "activity"`) and its `updatedAt` equals that run's `requestedAt`.
  Missing data makes the result [unknown](workflow/ledger-gates.md#stop-check).
  Read run times at once with `runLimit: 50`, since T3 returns only recent runs,
  and record the result with the message for later rereads. Require this for
  every merge approval, for lifting a hold, and where [CTO
  answers](workflow/cto-answers.md) says so; otherwise ask the user to send it
  again while the thread is idle.
- **Queued messages:** `t3_thread_read` leaves out messages still waiting in a
  thread's queue. When reading for holds, stops, limits, or corrections, first
  go through `t3_queue` `list` (every page; `read` for cut-off text), then read
  the thread, so a message that starts in between is not missed. A queued
  message that could matter, from the user or a sender the queue does not show,
  makes the result [unknown](workflow/ledger-gates.md#stop-check) until it has
  run.
- **Chat grant / pointer:** read the recorded `messageId` in the thread named
  by the pointer (the original bot thread even after takeover), require a
  user-typed message, and check later messages for revocation. For a message in a
  CTO thread, apply [CTO answers](workflow/cto-answers.md) too.
- **Task-lead answers:** read the bound task-lead thread, or the CTO message per
  [task-thread answers](workflow/cto-answers.md#task-thread-answers).
- **Overrides:** read every thread named in
  [match overrides](workflow/ledger-gates.md#match-overrides).
- **Board pointer:** refetch the issue and event per
  [board authority](workflow/board.md#verify-label-authority).
- **CTO pointer:** verify per [CTO answers](workflow/cto-answers.md).

Run [disposable pre-trial checks](pre-trial-checks.md) once per installed T3
Code version before real tasks.

## Operations

Read this index on every wake; read a linked operation only when reached:

[Launch](t3-code-operations.md#launch) · [Message](t3-code-operations.md#message) · [Review](t3-code-operations.md#review) · [Watch](t3-code-operations.md#watch) · [Merge](t3-code-operations.md#merge) · [Schedule](t3-code-operations.md#schedule) · [Retire](t3-code-operations.md#retire) · [CTO](t3-code-operations.md#cto)
