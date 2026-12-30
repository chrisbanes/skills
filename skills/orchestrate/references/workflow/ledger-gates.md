# Ledger gates

Treat the ledger as a record of work, questions, and evidence; verify authority
in the runtime.

1. **Recover before acting.** Compaction and resume are wakes, even mid-turn.
   Reread `SKILL.md`, runtime Rebuild/Authority, committed repo facts, and the
   ledger. Apply step 5's view filter to persisted fields first so per-row
   runtime reads run only for rows in view. Reacquire/verify the ledger lock
   and reread under lock before any mutation.
2. **Apply holds.** Check repository- and task-scope `holds` under lock before
   every mutation (stop if active or uncertain).
   - Right before any merge, start, label write, or follow-up resting on a
     [setting](repository-defaults.md#settings) alone, read user messages
     (including queued ones) since `messages_checked` in the lead, task-lead,
     and worker threads—and before every merge, also read the user's PR
     comments/reviews. Record any standing hold, stop, or limit; incomplete
     reads hold the action. (On a lost/restored ledger, ask once what holds
     stand before resting on any setting.)
   - For issues with a [triage choice](board.md#triage-issues) in
     `self_decisions`, recheck bot and task-lead threads for overrides before
     sending `go` or merging. Once an `override` is relayed to a live task
     lead, act only on a `paths` or `ready to merge` carrying that
     `, override <thread ID> message <messageId>` suffix (resend up to twice,
     then record `needs you`).
3. **Verify grants and decisions.** Record source `messageId`, time, scope, and
   decision (plus task and reviewed head for merges). Reread that message in
   the current lead thread (or a trusted coordinator thread on T3 Code per
   [coordinator answers](coordinator-answers.md)), verifying user sender
   metadata, scope, and no later revocation. Replacement leads ask again for
   merges; on user-directed replacement, record `{previous_lead_thread,
   new_lead_thread, authority: {thread, message, restart?}, carried_grants}` in
   `lead_history` under lock before sending `lead replaced` (only `restart`
   carries non-merge/non-setting standing grants, rechecked against their
   original source message).
4. **Persist open questions.** Record every user question as a `needs you`
   entry (`question`, `blocked action`, `question messageId`) and keep the
   action blocked until the reply is verified (in the bot thread for bot
   questions, or the bound task-lead thread for task-lead questions—verifying
   original user sender metadata per runtime Authority). Close a permission
   question if a committed setting now authorizes it and step 2's hold read is
   clean (never close hold, unknown-fact, or bot-rule-change questions). Verify
   label-started authority per [board authority](board.md#verify-label-authority)
   and message-started pointers per [chat authority](../../../lead-task/references/task-contract.md#verify-chat-authority).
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

## Row fields

Per row: task ID, request, source/tracker, expected/refined files, `path`,
authority pointer, launch key, verbatim task-lead (including replaced handles),
worker, and reviewer handles, task-lead model/effort + source, branch, base,
reviewed head and verdict, PR, state, merge answer, last activity, last wake,
stall count, next action, relayed override (`thread`, `message`, `lead`,
`resends`), cleanup record, and Retire backup metadata (`source thread`,
`checkout`, `HEAD`, `copied paths`, `patch paths`).

Top-level ledger fields: `holds`, `label_writes` (`intended` before call,
`reconciled` with event ID/time/window after readback), `created_issues`
(intent with marker/time before call, node ID after readback), `self_decisions`,
`messages_checked` (by thread), `lead_history`, `coordinators`, and
`rotation_proposed`.
