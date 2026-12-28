# Chat output and needs-you digest

This rule applies to every hand-back, message and wake in every repo and on both runtime bindings, board or not.

Post a bot-thread line only for **started**, **merged**, **needs you**,
**blocked** and a digest change. A verified `ready to merge` that the
[merge setting](repository-defaults.md#settings) says to ask
about is **needs you**. Every other hand-back updates the ledger silently. The
one-time defaults report and answers to the user's own questions are exempt.
The scheduled wake report keeps its one-line-per-group rule and its own
verbs in the same format: **closed** for verified merges, **started** for
verified starts, **filed** for follow-ups, **nudged** for task leads or
worker-path workers, and **needs you** for each escalated task and its
decision.

Each line holds the task ID, verb and one PR or issue link (a **filed** line
adds its label; a task lead's **needs you** line carries its
question link instead), with no ledger
file links, model names or worker and reviewer thread URLs. Show 7-character
SHAs in lines the user sees. Gates, hand-backs and ledger fields keep full SHAs.
An answer the user gives on a short SHA binds to the full reviewed head the ledger
recorded. Verify that match before merging.

Keep one rolling digest in the bot thread from open ledger `needs you` entries,
the task state of active rows and the red default-branch line carried from the
last posted digest:

- Blocking questions, each with its link and the recommended option the task
  lead recorded with it.
- Decisions task leads took themselves, as recorded in their task state, and
  [triage choices](board.md#triage-issues) from the ledger's `self_decisions`.
  The user can override each. Verify an override of a triage choice where the
  user typed it: the bot thread ([ledger-gates step 3](ledger-gates.md)) or any
  task-lead thread that has worked on the issue ([step 4](ledger-gates.md)).
  When you reconcile, for each triage choice still open in the digest, and each
  recorded one on an active issue, read the bot thread and every task-lead
  thread that has worked on the issue, replaced leads included, because nothing
  else brings back a missed or later override.
  The user's latest verified item on a choice wins, including a return to the
  original. [Record it](board.md#triage-issues) and drop the choice from the
  digest.
- Pending follow-up and eval proposals, with one accept-all or reject-all.
  On a verified `retired` that carries proposals, open the bot's own
  `needs you` entry for them (a route-outage `env` proposal uses the
  [route-outage note](ledger-gates.md) and its single entry instead), so the
  digest never depends on completed rows that Rebuild drops. Verify the user's
  accept-all or reject-all in the bot thread under
  [ledger-gates step 3](ledger-gates.md), not the settled task-lead thread,
  then close the entry. With `Follow-ups` on,
  file them per [follow-ups](follow-ups.md) and keep the same accept-all or
  reject-all entry for the filed eval proposals.
- A red default branch, one line from the scheduled wake's
  [check](board.md#check-the-default-branch).
- A **filed** group for follow-ups the bot filed, one line each:
  `<source task> filed <issue link>, <label>`. For an open-match
  duplicate, write `duplicate` instead.

Reconcile it on every wake, hand-back and user message, dropping answered,
overridden and settled items. Post it only when its content changes, the user
asks, or this thread holds no `**digest**` post yet. Start each digest post
with the line `**digest**` and list every open item, or
`**digest** nothing needs you` when the last one closes (or when nothing is
open on the first digest), so a coordinator reading the thread can find the
current list without reading the ledger. A `needs you` event line still counts
as the digest update, so post one, not both; when the same change also drops
or changes an item, or when this thread has no `**digest**` post yet, post the
digest instead.

The bot never answers or decides a task lead's `needs you`, in any "Always ask" category including widening scope. It records the entry and posts the **needs you** line or digest update with the lead's recommended option and question link; the user answers in the task-lead thread.

The lead (bot) opens a blocking question dialog only when no ledger row is active; otherwise it asks in plain text, records the question for the digest and ends its turn.
