# T3 Code binding

The worker's owner is the task lead on the task-lead path and the bot on the
worker path and for investigations.

## Rebuild

The bot verifies the current project, linked environment and repository
before any write. Resolve [repository facts](../SKILL.md#repository-defaults)
from the trusted default branch and the skill defaults.
Apply [ledger-gates step 5](workflow/ledger-gates.md) to persisted ledger
fields first and make per-row reads (`t3_thread_read`, `pull_request_read`)
only for rows that stay in view; shared inventory listings still run.
Rebuild with paginated `t3_thread_list` (include settled threads and
subagents when recovering handles), `t3_thread_read`, `pull_request_list`
and `pull_request_read` for unfinished rows, pending cleanup or conflicting
evidence. Read `~/.agents/orchestrate/trusted-coordinators.json` per
[coordinator answers](workflow/coordinator-answers.md) whenever the file is
present or the ledger holds `coordinators` records (so a deleted or unreadable
file ends existing records; never create or edit it). If a list or required read is incomplete, hold the
affected row and report what is missing. A task title alone is ambiguous.

## Authority

Use `t3_thread_read` with pagination for activity, handbacks, the original
user grant, authority pointer, task-lead question answers and reviewer verdict.
For a task-lead answer, read the row's bound task-lead thread; for a triage override typed outside the bot thread, read any task-lead thread that has worked on the issue. For a bot grant, read
the current bound bot thread, except for a grant carried by a verified `restart`: read it at its
`source.thread` per [ledger-gates step 3](workflow/ledger-gates.md). For a named-issue outcome, verify the sender
against the admitted task lead and refresh the exact tracker and host facts.
For a [board authority pointer](workflow/board.md#verify-label-authority), the bot
and task lead refetch the exact issue and event and verify current authority.
For a chat authority pointer, read the bot thread
named in the pointer. Match the recorded `messageId` to an original local
item from that thread with `createdBy: "user"` and no `senderThreadId`.
Read the full item if truncated. Check text, scope and later revocation.
For a [coordinator answer pointer](workflow/coordinator-answers.md) to one of
this repository lead's own `needs you` questions, read the exact `messageId` in
the named confirmed coordinator thread (original local message,
`createdBy: "user"`, no `senderThreadId`, full text) and verify every rule in
[coordinator answers](workflow/coordinator-answers.md), including reading later
user messages in both threads right before acting.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these tools, and record outcomes for the installed T3 Code version.

## Operations

On every wake read this index, including Rebuild and Authority. Before an operation, read its linked section through the next heading, following any prerequisite it names. For a routine rebuild, this index suffices for the runtime instructions.

[Launch](t3-code-operations.md#launch) · [Message](t3-code-operations.md#message) · [Review](t3-code-operations.md#review) · [Watch](t3-code-operations.md#watch) · [Merge](t3-code-operations.md#merge) · [Schedule](t3-code-operations.md#schedule) · [Retire](t3-code-operations.md#retire) · [Coordinate](t3-code-operations.md#coordinate)
