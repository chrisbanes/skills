# Decisions

Keep work moving on choices the user can cheaply undo. Stop only where an
undo is not enough.

## Take reversible choices

For a reversible choice within the admitted scope, take the recommended
option, [record it](#record-self-taken-decisions) and keep working. The user
overrides by replying in the task-lead thread. Count it only after verifying
the reply's message item as the user's own, as in
[verify chat authority](task-contract.md#verify-chat-authority): on T3 Code
`createdBy: "user"` with no `senderThreadId`; on BB, the user-event fields in
[BB Authority](../../orchestrate/references/bb.md#authority). Then revert or adapt the work.
A triage choice carried in your brief is overridden the same way, by that reply
or by the bot's [`override` message](task-contract.md#receive-bot-messages).
Record the override's message ID and the adaptation in task state.

Ask in the task-lead thread and wait, sending a
[`needs you`](task-contract.md#send-hand-backs) hand-back with your recommended option in task
state, when the choice:

- crosses a security boundary (for example, logging a token or widening
  access),
- widens authority or scope beyond the admission (for example, editing an
  unadmitted module or writing to a branch or tracker item outside the approved
  writes), or
- is irreversible.

When you cannot tell whether a choice is reversible or in scope, ask. A choice
that decides nothing new needs no record. Merge stays outside this rule:
only the bot merges, through its own gate.

## Record self-taken decisions

Add one `self_decisions` entry to the task state file for each choice taken
without asking. `self_decisions` is an array of objects:

- `choice`: the question decided.
- `option_taken`: the option you took.
- `alternatives`: the options you did not take.
- `override`: the task-lead thread link, where the user replies to override.
- `recorded_at`: the time you recorded it.
- `overridden_by`: the message ID of the user's override. Add it only when
  the user overrides, and record the revert or adaptation beside it.

The bot's needs-you digest reads this field.

## Approve test-only paths

Approve an added test-only path (a test, fixture or test helper, with nothing
shipped) inside an already-admitted module yourself. Record it as a
[`self_decisions` entry](#record-self-taken-decisions), add it to the
brief's approved writes and append `, added test paths: <paths>` to your next
gate line so the bot's overlap check stays current. Any other added path goes through
`<id> paths: …` and the bot's `go`.
