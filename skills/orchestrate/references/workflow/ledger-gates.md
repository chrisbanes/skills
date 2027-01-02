# Ledger gates

Treat the ledger as a record of work, questions, and evidence; verify authority
in the runtime.

1. **Recover before acting.** Compaction and resume are wakes, even mid-turn.
   Reread `SKILL.md`, runtime Rebuild/Authority, committed repo facts, and the
   ledger. Apply step 5's view filter to persisted fields first so per-row
   runtime reads run only for rows in view. Reacquire/verify the ledger lock
   and reread under lock before any mutation.
2. **Run the [stop check](#stop-check)** right before any work goes ahead, then
   [match overrides](#match-overrides) where that section asks for it.
3. **Verify grants and decisions.** Record source `messageId`, time, scope, and
   decision (plus task and reviewed head for merges). Reread that message in the
   current lead thread (or the CTO thread on T3 Code, repeating the checks
   [CTO answers](cto-answers.md#verify-an-answer) names), verifying
   user sender metadata, scope, and no later revocation. On T3 Code a merge
   approval counts only when [sent while idle](../t3-code.md#authority),
   wherever it was typed. Replacement leads ask again for merges; on
   user-directed replacement, record `{previous_lead_thread, new_lead_thread,
   authority: {thread, message, restart?}, carried_grants}` in `lead_history`
   under lock before sending `lead replaced` (only `restart` carries
   non-merge/non-setting standing grants, rechecked against their original
   source message).
4. **Persist open questions.** Record every user question as a `needs you` entry
   (`question`, `blocked action`, `question messageId`, and the thread for a
   task lead's question) and keep the action blocked until the reply is
   verified: in the bot thread for bot questions, in the bound task-lead thread
   for task-lead questions, or for either through [CTO answers](cto-answers.md)
   on T3 Code, verifying original user sender metadata per runtime Authority.
   Close a permission question if a committed setting now authorizes it and the
   stop check passes (never close hold, unknown-fact, or bot-rule-change
   questions). Verify label-started authority per [board
   authority](board.md#verify-label-authority) and message-started pointers per
   [chat
   authority](../../../lead-task/references/task-contract.md#verify-chat-authority).
5. **Leave out finished rows on reads.** Filter a row out of Rebuild's view
   when ALL hold: `state: done`, verified structured merge record (merge commit
   + reviewed head verified at host), complete structured cleanup record (all
   worker/reviewer/checkout/branch/watch/task-lead resources verified retired
   or never created, with Git/host branch readback), and no active holds,
   pending cleanup, `needs you`, or pending closure. Keep no-change,
   closure-only, investigation, abandoned, and incomplete-record rows in view.
   Keep filtered rows intact in the ledger file, and return any row to view if
   a shared inventory shows one of its recorded IDs still live.
6. **Record route outages once.** Record an unavailable route under lock as one
   repo-scope note (`route`, `since`, `evidence`) with one `needs you` entry
   (never a repo issue). Task-lead `<id> env:` lines and `env` proposals update
   this single note. Skip the route until cleared by the user or a succeeding
   launch on that route.

## Stop check

It covers a brief, a start, `go`, a worker-row push release, a merge, accepting
a `retired` with no merged PR, and a label or follow-up write that rests on a
[setting](repository-defaults.md#settings) alone. The user's hold stops only
these: a briefed task lead that is not waiting for a `go` continues, pushes
included, until the user types `stop <task>`. When you record a hold typed
outside a CTO thread, tell the user this in your thread. Stopping, recording,
and asking never wait for this check.

1. **Read.** Under lock, read the ledger's recorded `holds`, then the user's
   messages, [queued ones](../t3-code.md#authority) included, in the current bot
   thread, every earlier one in `lead_history`, the row's task-lead and worker
   threads (replaced ones included), and on T3 Code every [CTO
   thread](cto-answers.md#trust) in the shared file or this ledger, whatever its
   state. Before a merge, also read the user's PR comments and reviews. Read
   from the thread's `messages_checked` position, or from its start when it has
   none. Record what you find before moving the position. After a lost or
   restored ledger, also ask once what holds stand.
2. **Stopping needs no trust.** Any user message that restricts work counts, in
   these threads or in one a pointer names. A bare `hold` covers every
   repository in a CTO thread, this repository in a bot thread, and one task in
   that task's threads or PR. A hold or limit stays until the user lifts it,
   through `stop CTO`, a new CTO thread, takeover, and restart. A stopped task
   follows [board stop](board.md#stop-and-resume), resuming included.
3. **Lifting needs all of it.** A lift removes only what it names: `lift hold`
   removes repository-wide holds or, typed in a task's own thread, every hold on
   that task wherever it was typed, and never another task's hold or a limit. It
   counts in this lead's thread, in a task's own thread for that task, or in the
   current trusted CTO thread unless this repository is opted out. A PR comment
   or review can set a hold but never lift one. In a T3 Code thread a lift must
   be [sent while idle](../t3-code.md#authority). If a user's lift, or a PR
   comment or review that reads like one, does not count, keep the hold and ask
   once in this lead's thread whether it still stands, saying to answer there. A
   hold the bot set on evidence clears on evidence.
4. **Decide.** This check and each one in [CTO answers](cto-answers.md) ends in
   one of three results:
   - **Yes:** everything was read and nothing is against it. Go on.
   - **No:** what you read settles it against going on, such as a user message
     that has run or a changed head. Do not act.
   - **Unknown:** you cannot tell, because something is unreadable, queued,
     malformed, or no longer returned. Wait; spend and cancel nothing, and check
     again on the next wake. If it cannot clear by itself, or has not cleared by
     then, ask once in this lead's thread, saying to answer there. That answer
     (sent while idle on T3 Code) settles that message, or stands in for that
     thread until it can be read again.
5. **Show it.** List every hold, limit, and wait in the
   [digest](chat-output.md).

## Match overrides

An **override** is a verified user message that changes a choice an agent took
itself: a [triage choice](board.md#triage-issues) or worker-path tie-break in
the ledger's `self_decisions`, or a task lead's choice in its task state.
Returning to the original option is also an override. On the task-lead path, a
hand-back says which overrides its work reflects; act on it only when that is
all of them. Worker rows name none: do only step 1, except that an override of
a tie-break is yours to apply. Change the work through the worker and set the
entry's `overridden_by` before releasing a push or merging.

1. **Read and record.** Before a brief, sending `go`, releasing a worker-row
   push, merging, or accepting a `retired` with no merged PR, and when the
   digest rechecks this row's choices, read the user messages in every bot,
   task-lead, and CTO thread that the [stop check](#stop-check) names (on a
   worker row, its worker threads too), each from the row's own position in
   `overrides_checked`. Read a thread with no position there from the start; a
   new row has none, because its choice may have been overridden before the row
   existed. Read the row's choices only after the messages: a lead can record a
   choice at any time, and an override judged against older choices looks like
   no change. Then, in one locked write, append each unlisted override of this
   row's choices to its `overrides`, clear its last-sent lead and resend count
   if any was added, and move its positions to the last message read. Never take
   a position from `messages_checked` or another row: those reads record nothing
   here. One typed in a CTO thread counts only after [its
   checks](cto-answers.md#overrides), or when `cto.spent` already lists it as an
   accepted override for this task or its issue. An incomplete read, or an
   unknown result of those checks, moves no position and holds the action; if a
   thread is gone, ask the user once for all tasks and record the answer.
2. **Relay.** Whenever `overrides` is not empty and a live current lead is not
   the last-sent lead, send it
   `<id> override: <thread ID> message <messageId>[, <thread ID> message <messageId>…]`
   with the full list, then record it as last sent. Do this wherever the
   override was typed, the lead's own thread included. A brief to a new,
   replacement, or resumed lead carries the full list and counts as that send.
   While the row is `ci-parked`, send nothing, resends included: it would wake
   the lead without a slot. When the task resumes, do step 1, then send a
   non-empty list.
3. **Match.** Act only when the overrides a hand-back names equal the row's
   `overrides`, in any order; with none recorded, that means no suffix. Match
   each hand-back by itself, including stored ones and those from any lead, a
   replacement included. If it names an unlisted message, read and verify that
   message first: record a verified override per step 1; leave anything else
   unrecorded, which refuses the hand-back.
4. **Refuse.** Clear a mismatched hand-back from the row without acting. If the
   current lead sent it, send the full list again as a new message and count
   the resend, unless step 2 sent it on this wake. When the list is empty, or
   after two resends to that lead for the same list, record a `needs you` entry
   instead, and close it when a matching hand-back arrives.
   Send nothing for a replaced lead's mismatch.
5. **Handle a refused closure.** If the issue was already closed for a refused
   `retired`, treat it as an
   [unintended closure](named-issue.md#reconcile-issue-completion); reopening
   still needs the user's grant.

## Row fields

Per row: task ID, request, source/tracker, expected/refined files, `path`,
authority pointer, launch key, verbatim task-lead (including replaced handles),
worker, and reviewer handles, task-lead model/effort + source, branch, base,
reviewed head and verdict, PR, state, merge answer, last activity, last wake,
stall count, next action, `overrides` (list of `{thread, message}`, with the
lead last sent to and the resend count), `overrides_checked` (last message read
for overrides, by thread; a row without either field is valid), cleanup record,
and Retire backup metadata (`source thread`, `checkout`, `HEAD`, `copied paths`,
`patch paths`).

Top-level ledger fields: `holds`, `label_writes` (`intended` before call,
`reconciled` with event ID/time/window after readback), `labels_since` (set to
now only when the ledger is lost or restored, because `label_writes` may miss
earlier bot writes; absent sets no limit), `created_issues` (intent with
marker/time before call, node ID after readback), `created_issues_since` (set
to now only when `created_issues` or `created_issues_since` is missing, or the
ledger is lost or restored; keep existing entries), `self_decisions`,
`messages_checked` (by thread, for holds only), `lead_history`, `cto`
(`threads`: each CTO thread's ID, setup `messageId` or null, and `replaced`;
`opted_out`: the `stop CTO` message or null; `spent`: list of
`{thread, message, item, result}`, with `result` `accepted` or `refused`, and
`forwarded`, `proposals`, `requestedAt`, or the idle result where
[CTO answers](cto-answers.md) sets them), and `rotation_proposed`.
