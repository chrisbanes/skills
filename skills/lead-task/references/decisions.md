# Decisions

Take reversible in-scope choices without pausing; stop only when undo is not
enough.

## Take reversible choices

For a reversible choice within admitted scope (scoped repairs and permitted
deferrals included), take the recommended option,
[record it](#record-self-taken-decisions), and continue. The user overrides by
replying directly in the task-lead thread (verify the reply is the user's own
message per [chat authority](task-contract.md#verify-chat-authority)) or via
the bot's [`override` message](task-contract.md#receive-bot-messages). Record
the override message ID and adapt/revert the work, then name the override on
your [hand-backs](task-contract.md#send-hand-backs); one already pending needs a
fresh send after the change.

Ask in the task-lead thread, as one plain-text
[`**needs you**` line](../../orchestrate/references/workflow/chat-output.md),
and send [`needs you`](task-contract.md#send-hand-backs) (with your recommended
option in task state) when a choice:

- crosses a security or privacy boundary,
- widens authority or scope beyond admission,
- is irreversible,
- risks data loss or corruption, or a false report of success, or
- has unclear reversibility/scope.

Disputed, repeated, or still unshipped review findings follow
[review escalation](review.md#escalate-review-rounds).

Only the bot merges, through its own gate.

## Record self-taken decisions

Append an entry to `self_decisions` in task state for each choice taken without
asking: `choice`, `option_taken`, `alternatives`, `override` (task-lead thread
link), `recorded_at`, and (only if overridden) `overridden_by` (message ID)
plus the adaptation. The bot's needs-you digest reads this field.

## Approve test-only paths

Approve added test-only paths (tests, fixtures, or test helpers with no shipped
code) inside an already-admitted module yourself: record a `self_decisions`
entry, add them to the worker's approved writes, and append
`, added test paths: <paths>` to your next gate line. Any other new path needs
`<id> paths: …` and the bot's `go`.
