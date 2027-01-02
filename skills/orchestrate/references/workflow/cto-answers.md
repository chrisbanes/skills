# Trust and answers from the CTO thread

A repository lead on T3 Code follows this when it gets a CTO pointer or uses a
message from that thread. A task lead follows it for a
[task-thread answer](#task-thread-answers), or when its authority is a message
there; it only reads the trust file and the ledger, so it skips the setup check
and moves no read position. The [CTO thread](cto.md) only points; the user's own message
decides, so read it yourself. Holds, stops, and lifts follow the
[stop check](ledger-gates.md#stop-check), whose yes, no, and unknown results
apply to every check here. With no trust file and no `cto.threads` in this
ledger, refuse every pointer that asks for work to go ahead; setup and opting out still apply.

## Trust

`~/.local/state/orchestrate/cto.json` is a JSON array of `{environmentId,
threadId, setupMessageId, requestedAt, replaced}`, one entry per thread, shared
by every repository lead on this machine. Only a repository lead writes it,
under a stable sibling lock with atomic replacement. Use only this T3
environment's entries, and copy them to this ledger's `cto.threads`. The current
CTO thread is the entry with a `setupMessageId` and `replaced: false`, unless
the user typed `stop CTO` there after that message.

**Setup check.** On a setup pointer, and before first relying on a thread and
setup message this ledger has not recorded, require all of these. Ignore a
pointer to a setup message older than the one recorded for that thread.

1. The message is the user's [typed message](../t3-code.md#authority) in that
   thread and its whole text is `trust this thread as CTO`.
2. It was [sent while idle](../t3-code.md#authority). Once T3 no longer returns
   its run, the file entry for that exact thread and message stands in.
3. The thread has no `parentThreadId`, `relationshipToParent`, `delegatedFrom`,
   or `movedTo`; read from its start, it holds no inherited item and no user
   message with a null `runId`; and it is not a lead, task-lead, worker, or
   reviewer thread.
4. Neither the file nor this ledger marks the thread `replaced`, and no other
   thread's recorded setup is newer.

Then take the file's lock, reread the file, and repeat check 4 and the test for
an older setup message on that copy, because another lead may have saved a newer
setup since. If both pass, save that thread's entry before releasing the lock,
unless the file already says so: update the one it has, and mark every other
thread `replaced`. A replaced thread is never trusted again. If anything fails,
save nothing. A newer setup stands; for any other failure, ask through the CTO
thread for the setup message again.

**Broken, missing, or incomplete file.** Trust is unknown while the file is
malformed. Ask the user in this thread to restore it, or to name any other CTO
threads and let you replace it. Write the file when they let you replace it,
when it is missing although this ledger records CTO threads, and whenever a
valid file lacks a thread that this ledger records or the user named to you, or
does not mark one `replaced` that you know was. Take the lock and reread the
file first, because another lead may have restored it. Then, in one write before
releasing the lock:

- Add each thread known from this ledger, the old file, and the user that the
  file lacks, with a null `setupMessageId` and its known `replaced` value.
- Set `replaced: true` on any entry one of those sources knows was replaced.
  Leave every other entry, newer ones included, as it is.

Keep a malformed file under another name. Threads added this way are read for
holds but not trusted until the user sends the setup message again.

**Opting out.** `stop CTO` typed in any lead thread this repository has had sets
`cto.opted_out`, whether or not a CTO thread exists. Only a later `resume CTO`,
typed in the current lead's thread as the whole message and sent while idle,
clears it. After a lost or restored ledger it is unknown until rebuilt from all
those threads.

## Verify an answer

A pointer is `{CTO thread, messageId, item number}` for a listed item, or
`{CTO thread, messageId, repository}` for a message that names this repository.
Ignore one that is in `cto.spent`, repeats an accepted answer, or names no
user-typed message that does this, and change nothing for it.

No message in a CTO thread gives a standing permission, changes a setting, a
model, or a permission mode, starts a takeover or restart, or answers a T3
prompt. This binds the repository lead and the task lead, whatever the CTO
thread lists: record the message refused, leave any question open, and link the
thread where the user can type it. A message that restricts work, such as `turn
Merge off in app`, still counts as a limit in the stop check. Handle every other
part of a message by its own kind:

- **An answer to a listed item:** accept it only for an open `needs you` question
  of this lead, one whose accepted answer is not used yet, or a
  [task-thread question](#task-thread-answers).
  [Proposal replies](#proposal-replies) add a check.
- **[New work](#new-work), an [override](#overrides), or a
  [drop](#proposal-replies):** no question is open, so that section's checks
  replace 3 and 4 below.
- **A restriction or lift:** use the [stop check](ledger-gates.md#stop-check).

First bring the stop check's reading up to date, then check:

1. **Trust.** The thread is the current CTO thread, its setup message is still
   there, and this repository is not opted out. While the thread is archived or
   its entry has a null `setupMessageId`, the result is unknown.
2. **Message.** The exact `messageId` is a user-typed message in that thread,
   read in full and newer than the setup. A merge approval or a bare `yes` was
   sent while idle.
3. **Binding.** Take the newest CTO post before the reply that shows that item
   number. It came after this lead's current asking of the question, and the
   item names a post by this lead, no older than that asking, which contains the
   line. A bare `yes` needs the CTO post directly above it to be a list with
   exactly one item and no held or unreadable repository. The reply states a
   clear answer to that item; a question, `yes to all`, or `yes` to an either-or
   question does not.
4. **Match.** The item's line equals the question it answers word for word. For
   a merge, the reviewed head is still the PR's head.
5. **Not withdrawn.** Judge by message order, not by what stands now: read every
   user message since the reply where the stop check looks, including ones
   already recorded. The first that withdraws the answer ends it for good, even
   if undone later. `stop CTO` withdraws any answer, and a different answer or
   correction withdraws only the earlier answer to the same decision: the same
   proposal, choice, or piece of work, or the question itself when it asks one
   thing; a hold, stop, or limit withdraws only an answer that permits a merge
   or a start it covers. A stop on a task also withdraws an unused answer to
   that task's question.

Act on the results, where one no outweighs any unknown:

- **All yes:** in one write, record the message and item in `cto.spent` as
  accepted and close the question with that message as its source. Then act
  through every normal gate, the stop check included.
- **A no:** in one write, record them spent as refused and ask the question
  again, unless its task is stopped, a newer asking of it is open, or the
  message that withdrew the answer itself answers it. In that last case use the
  withdrawing message as the answer; a yes must pass these checks itself. With
  no question open, ask a new one if something is left to decide, such as
  whether to start an issue that changed. Say why in this thread and to the CTO
  thread, which lists the question under a new number. Refusing one answer
  leaves another accepted one alone.
- **Unknown:** keep the pointer, with its question if it has one, and wait.

## Recheck a recorded message

Right before acting on a message accepted earlier, such as a merge that waited
for CI or a start that waited for a slot, repeat checks 1, 2, 4, and 5, keeping
a recorded idle result or `requestedAt`. A task lead whose authority is a
message in a CTO thread runs all five at its first intake, and the message, read
with the CTO item it answers and the question of the lead that asked it, must
ask for this task.

Never require what recording or acting on the message changed: that it is not in
`cto.spent`, its question is open, its proposal is undecided, or its task is
stopped. The accepted `cto.spent` entry must cover the work instead, its
`proposals` included.

## Task-thread answers

The repository lead and the task lead each check the user's message. Nothing one
lead tells the other is the user's approval. For checks 3 and 4, both read the
task lead's own question message in its thread: a `**needs you**` line by this
row's task lead, a replaced one included, still open and not asked again since.
The CTO post came after that message and names its thread and `messageId`, and the
item's line equals its line word for word.

- **Repository lead, all yes:** record the message and item spent as accepted,
  with `forwarded: <task ID>` and any idle result. Then send the current task lead
  `<id> cto answer: {CTO thread, messageId, item number}` and leave the question
  out of the digest. Close it when the task state records that pointer used. Until
  it records the pointer used or refused, a brief to a replacement task lead
  carries it, and you repeat a send that may not have arrived.
- **Repository lead, a no:** record it refused and tell the CTO thread why. If
  the question is to be asked again, send the task lead `<id> cto refused:
  question <messageId>, <reason>`.
- **Task lead:** ignore a pointer already in its state's `cto_answers`. Require
  this ledger to list it as accepted and forwarded to this task, then run all
  five checks, using the ledger's idle result if T3 no longer returns the run.
  **All yes:** in one write, record it used, with the decision, and close the
  question; then act. **A no:** record it refused. If the question is to be
  asked again, ask it in your own thread and send `<id> needs you: <question
  link>, cto refused: <reason>`. **Unknown:** wait.

## New work

A message such as `in app, fix the sync crash`, `in app, do #45`, or `in app,
resume T3` starts work here.

- **Binding:** it names this repository and clearly tells you to do a piece of
  work or resume a stopped task. A question about whether to do something does
  not.
- **Match:** any issue it names, or that a task it resumes delivers, is open,
  and its title and body have not changed since the message (its run's
  `requestedAt`). On GitHub, read the issue's `state`, its `lastEditedAt` (body
  edits), and the `createdAt` of its latest `RENAMED_TITLE_EVENT` timeline item
  with `gh api graphql`; a null or absent one means no such edit. Elsewhere use
  the tracker's edit history; without one the result is unknown.

On all yes, record it spent (item `start`, with that `requestedAt` for later
rechecks) in the same write as its rows, whose authority pointer is that CTO
thread and message. Then follow [admission](admission.md), or
[resume](board.md#stop-and-resume) for a stopped task, waiting for a slot,
overlap, or hold as for any other work. Briefing the first task lead or worker
on it uses the message for that row: from then on `stop CTO`, a new CTO thread,
or an issue edit does not revoke it, and the user's stop on that task does.

## Overrides

A message such as `in app, use option B for T3` changes a choice an agent took
itself. These checks also apply when [matching
overrides](ledger-gates.md#match-overrides) finds the message without a pointer,
but ignore one found that way in a replaced or stopped CTO thread, or while this
repository is opted out.

- **Binding:** it names this repository and fits exactly one recorded choice, a
  triage choice or a task's.
- **Match:** that choice was recorded before the message and not retaken since,
  and the message clearly picks an option for it.

On all yes, record it spent (item `override <task or issue ID>`) in the same write
that adds it to the row's `overrides`, or to its choice's `overridden_by` while
there is no row. That uses it: nothing withdraws it later except another override
of the same choice, and a row created later takes it over without repeating these
checks.

## Proposal replies

A `needs you` line can offer several [follow-up or eval
proposals](follow-ups.md), each with its ID. A reply such as `4 accept f1,
reject f2` or `4 accept all` must pass the five checks, and:

- It decides only the proposals it names that the quoted line shows; `accept all`
  and `reject all` mean the undecided ones in the quoted line, never one added
  later.
- Each is still undecided and unchanged, and an issue already filed for it is
  open with its title and body unchanged since the CTO post, read as for [new
  work](#new-work). Refuse only the ones that fail.

Record the decided proposals in the `cto.spent` entry. Keep the question open
with the same line until every proposal in it is decided, except that when one
changed or was refused, you ask a new question listing those still undecided. An
accepted eval starts with this message as its authority pointer, as new work
does.

`in <repo>, drop #N` stops that issue's work at once, as any stop does. Closing the
issue also needs checks 1, 2, and 5, and a listed follow-up this bot filed that
passes the **Match** for new work. Record it spent as item `drop #N`.
