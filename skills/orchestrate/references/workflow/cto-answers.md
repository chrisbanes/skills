# Trust and answers from the CTO thread

A repository lead on T3 Code follows this when it gets a CTO pointer or uses an
answer from one. The [CTO thread](cto.md) only points; the user's own message
decides, so read it yourself. Holds, stops, and lifts follow the
[stop check](ledger-gates.md#stop-check), whose yes, no, and unknown results
apply to every check here. With no trust file and no `cto.threads` in this
ledger, refuse answer pointers; setup and opting out still apply.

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

**Broken or missing file.** Trust is unknown while the file is malformed. Ask
the user in this thread to restore it, or to name any other CTO threads and let
you replace it. To replace it, or when it is missing although this ledger
records CTO threads, take the lock and reread it. If it is valid now, use it.
Otherwise write a new file before releasing the lock, keeping a malformed one
under another name. List every thread known from this ledger, the old file,
and the user, each with a null `setupMessageId` and its known `replaced` value.
They are read for holds but not trusted until the user sends the setup message
again.

**Opting out.** `stop CTO` typed in any lead thread this repository has had sets
`cto.opted_out`, whether or not a CTO thread exists. Only a later `resume CTO`,
typed in the current lead's thread as the whole message and sent while idle,
clears it. After a lost or restored ledger it is unknown until rebuilt from all
those threads.

## Verify an answer

A pointer is `{CTO thread, messageId, item number}`. Ignore one that is in
`cto.spent`, repeats an accepted answer, or names no user-typed message that
answers that item, and change nothing for it. Accept an item only when it
answers one of this lead's own `needs you` questions that is open, or whose
accepted answer is not used yet. Refuse task-thread questions, overrides,
follow-up and eval replies, new work, and standing grants, linking the thread
where the user can type them. First bring the stop check's reading up to date,
then check:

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
   if undone later. `stop CTO` and a different answer withdraw any answer; a
   hold, stop, or limit withdraws only an answer that permits a merge or a start
   it covers.

Act on the results, where one no outweighs any unknown:

- **All yes:** in one write, record the message and item in `cto.spent` and
  close the question with that message as its source. Then act through every
  normal gate, the stop check included.
- **A no:** in one write, record them spent and ask the question again. Say why
  in this thread and to the CTO thread, which lists it under a new number. If
  the message that withdrew the answer itself answers the question, use that one
  instead; a yes must pass these checks itself. Refusing one answer leaves
  another accepted one alone.
- **Unknown:** keep the pointer with the question and wait.

Right before acting on an answer accepted earlier, such as a merge that waited
for CI, repeat checks 1, 2, 4, and 5, keeping a recorded idle result.
