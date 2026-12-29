# Take over from another bot (T3 Code)

Replace a lead only on the user's direction, and change nothing until every
check that can fail has passed. Triggered by `take over from <thread id>`,
carried as skill arguments. If `<thread id>` is a coordinator thread (titled exactly `🗂️ Coordinator` or
`⏹️ Coordinator`), refuse and move no ledger, because coordinators own no
ledger and are replaced by stopping the old thread and starting a new one (a
stopped repository lead thread keeps its existing handling here). The model switch, mode preflight and wake move use
T3 tools. On BB, skip steps 2 and 4 and read threads using [BB Rebuild](../bb.md#rebuild) and [Authority](../bb.md#authority). Nothing changes on any binding before step
3. If the old bot has enabled automations, post their IDs in this thread, then pause them under step 3's lock, right before
the transfer write, through [BB Schedule](../bb-operations.md#schedule) (`bb automation pause`). If step 3 then stops, re-enable only those
through the same Schedule step (`bb automation resume`), verify `enabled`, say so and post that the rollback finished. A later attempt that finds that post with no
transfer or finished rollback and then stops re-enables, under the lock, only those IDs still paused, then applies the [heartbeat pause](board.md#run-a-heartbeat). After the
transfer, reparent under owner verification: BB runs `bb thread update <id>
--parent-thread <new lead>` per [BB Message](../bb-operations.md#message) (task leads, plus workers
and reviewers on the worker path).
Create replacement automations through the same Schedule procedure, using the
binding's one-line prompt ([Check schedule prompts](board.md#check-schedule-prompts)),
only when the old bot had an authorized wake set or a retained heartbeat ID,
enabled or paused; a replacement heartbeat then follows the
[heartbeat pause](board.md#run-a-heartbeat) so with no active row it reads back
disabled.

## Switch the model first

Use this only when the old bot is stuck only on its provider or model (quota,
outage) and the user wants to keep the thread. Otherwise take over, and create
a new thread only when the user asks for one.

1. Read the old thread's provider, model and modes with `t3_thread_configure`.
2. Set only provider, model and options. Leave permission modes unchanged. The
   thread rebuilds from the ledger on its next wake. Nothing else moves.

This switch is verified by reading only. It has not been exercised, so confirm
the new provider and model by reading the thread again and report any mismatch.

## Take over

1. **Verify the request and the old bot.** Verify the user's take-over message
   in this thread: on T3 read it with `t3_thread_read`, on BB through
   [BB Authority](../bb.md#authority). The sender is the user and the text authorizes
   the replacement. Then read the old bot the same way. It must be idle, failed
   or settled. If it is running, stop, say so and ask the user. Never
   interrupt it.
2. **Preflight the mode.** Read this thread's runtime mode and compare it
   with both groups. Any failure stops before any mutation, leaves the ledger,
   schedules and leads untouched, and is reported once, in one message naming
   every fix that applies, for the user to make.
   - Every unfinished task lead, and every worker on the worker path,
     recorded in the ledger, whether running or idle: T3 blocks
     `t3_thread_send` between threads in different modes, so any mismatch,
     broader or narrower, fails.
   - The old bot's wakes: the old bot's authorized set is the newest statement
     of it in this thread for this old bot, plus any schedules it still lists
     (`list_scheduled_tasks`). A statement is a step 2 stop that states the set
     (a list, or "empty") or the user's reply giving the wake times and
     timezone, or "none"; a stop that says "unknown" is not one. Read back with
     `t3_thread_read` to the newest statement or the thread's start. With no
     statement and nothing listed, the set is empty. If the history cannot be
     read, or the newest statement lacks a schedule's times or timezone, the
     set is unknown and the preflight fails. Record the set, with each
     schedule's ID where there is one, configured wake times and timezone, for step 4.
     On a restart only, the old bot's hourly heartbeat and webhook schedule are
     part of the set, recorded by schedule ID (with the interval, or the
     retained hook ID); they have no configured wake times, so both
     unknown-times checks (here and in step 4) exempt them.
     Fail on mode only for schedules the old bot still lists, and only if this
     thread is narrower, because T3 refuses that thread's deletion of a wider
     schedule. Do not attempt the refused deletion.

   The fixes: if the unfinished task leads or workers differ in mode from this
   thread, the user switches this thread's mode to theirs. If the old wakes it
   still lists would still be wider than this thread's mode after that, or
   there are no unfinished task leads or workers and they are wider, the user
   deletes those schedules. If the set is unknown, the user states the old
   bot's wake times and timezone, or "none". Every stop message names the old
   bot, restates the set as recorded (the list, "empty" or "unknown"), marks
   the schedules the user must delete, and, if the set is non-empty, says the
   takeover will recreate it in this thread's mode. Never change this thread's
   mode yourself.
3. **Transfer the ledger.** Take the ledger lock, reread the ledger and read
   the old bot again, because its wakes are still live. If it is running,
   release the lock and stop. Otherwise, if `lead_history` is non-empty and
   its last `new_lead_thread` is not the outgoing `lead_thread`, an earlier
   replacement was never recorded: record that gap, naming both threads, as a
   ledger `notes` entry and a repository-scope `needs you` entry
   ([ledger-gates step 4](ledger-gates.md)). Never backfill it. Then transfer
   ownership to this thread, append `lead_history` with step 1's verified
   authority, invalidate prior answers that allow a merge, and delete all
   `coordinators` records and close their confirmation questions (the new lead
   asks again per [coordinator answers rule 3](coordinator-answers.md)), per
   [ledger-gates step 3](ledger-gates.md). Release the lock
   after that atomic write, so a stop or wait in steps 4 to 6 never defers
   other wakes. Before each later mutation, re-take the lock and verify the
   owner.
4. **Move the wakes.** Use the set recorded in step 2: the wakes the old bot
   had authorized (SKILL.md step 8), including any the user deleted as a step 2
   fix, not the schedules that exist now. On a restart, the set includes the
   old bot's heartbeat and webhook schedule, exempt from the unknown-times stop as step 2 says. If that set, or any schedule's
   configured wake times or timezone, is unknown, stop and ask the user; never fall
   back to manual reconciliation. If the set is empty, create none, stay on
   manual reconciliation and go to step 5. Otherwise create this thread's
   scheduled wakes in its own mode with `schedule_task` using the binding's
   one-line prompt (never an old schedule's prompt text), recreating any the
   user deleted, then delete any old ones that remain with
   `delete_scheduled_task`. After moving or recreating a heartbeat, apply the
   [heartbeat pause](board.md#run-a-heartbeat) so with no active row it reads
   back disabled.
   Verify with `list_scheduled_tasks` that exactly one configured wake set
   remains, bound to this thread, and after a restart exactly one heartbeat
   (reading back disabled when no row is active) and one webhook schedule, with
   its hook repointed, if the old bot had them, and verify the prompt form of
   every schedule this take-over or restart created or moved per
   [Check schedule prompts](board.md#check-schedule-prompts). On a mismatch,
   stop and report. Do not delete the new set. For any other retained schedule
   whose prompt is stale, record `needs you` per
   [Check schedule prompts](board.md#check-schedule-prompts) and continue.
5. **Record pending merges.** Do this only for tasks ready to merge that the
   [merge setting](repository-defaults.md#settings) says to ask
   about. Record one `needs you` entry per task with
   its reviewed head ([ledger-gates step 4](ledger-gates.md)) and post nothing
   here; step 7's digest asks for them once.
6. **Notify the leads.** Confirm step 3's `lead_history` entry is durable
   before sending; it is the task leads' evidence, and the message only
   prompts each lead to recheck the ledger. Send every task lead
   `<id> lead replaced: <new bot thread>` and read each recipient thread to
   confirm delivery. On the worker
   path, also update each active worker with the new lead handle. Resend only
   after confirming the first send was lost.
7. **Report.** Post one line for the takeover, then a single
   [digest](chat-output.md) that serves as the single merge question, listing
   every open item including each pending merge from step 5 with its reviewed
   head (or `**digest** nothing needs you` if nothing is open), so the same
   merges are not asked twice. Include any unrecorded earlier replacement from
   step 3, and say that task leads launched before it will hold until the user
   decides.

Finish only when every applicable step is done and verified: one owner in the
ledger, exactly one enabled configured wake set if wakes are authorized and none
otherwise (after a restart, also one heartbeat, reading back disabled when no
row is active, and one webhook schedule with its single repository hook if the
old bot had them), every schedule this take-over or restart created or moved
verified in form per [Check schedule prompts](board.md#check-schedule-prompts)
(with any other stale retained schedule recorded as `needs you`), and
delivery confirmed to every task lead. A step that fails names
the next action and waits for the user.

On T3 Code, after the finish gate passes, rename the old thread
`⏹️ <old title> (replaced <YYYY-MM-DD>)` with `t3_thread_update`, so a
coordinator can tell it was replaced. If the rename is refused or fails,
report it, name the manual rename the user should make, and do not undo the
take-over.

## Restart (T3 Code)

The user's `restart` in the current lead thread replaces this lead with a new
one. T3 Code only: BB keeps `take over from`.

**Old lead.**

1. Verify the `restart` with `t3_thread_read` in this thread: an original item
   with `createdBy: "user"`, no `senderThreadId` and the text `restart`. Refuse
   a forwarded, quoted or agent-sent one, say so and change nothing.
2. Read this thread's runtime mode and model (`t3_thread_configure`) and
   checkout (`t3_worktree_status`). Launch one thread with `t3_thread_launch`
   and a stable `clientRequestId` in the same project, mode and model, with a
   worktree only if this lead has one. If the mode can't be set or inherited,
   hold, launch nothing and tell the user.
3. Send it `$chrisbanes-skills:orchestrate take over from <this thread id>,
   authority: restart message <id>` with `t3_thread_send`, mode `queue`. After
   a lost reply reconcile by the key; never launch a second thread.
4. End the turn. From the send on, only inspect: never act on a hand-back.

**New lead.** Verify the `restart` item in the old thread as step 1's take-over
message, the same way, after `t3_thread_wait` on the old thread until its run ends. Also require, in this
thread, an item whose `senderThreadId` is the old thread and that cites that message's
ID (the old lead's send), and that no earlier `lead_history` entry used the `restart`
message. Then run the Take over steps. Step 2's mode check passes
by construction. Step 3's `lead_history` entry uses the restart record and carries the standing
grants per [ledger-gates step 3](ledger-gates.md). Rebuild reads
each active task lead's thread for hand-backs the old lead left unanswered and
answers them.

**After the finish gate** passes, and only then:

1. After Take over's rename of the old thread, unpin it with
   `t3_thread_organize`.
2. Rename this thread `🤖 <repo> Orchestrator` and pin it.
3. Archive the old thread last, then read it with `t3_thread_read`. If it
   can't be read, unarchive it; if it has its own worktree, copy its work per
   [Retire](../t3-code-operations.md#retire), otherwise record `no own
   checkout` in the restart's `lead_history` entry; then settle it, so
   carried grants stay verifiable. Read the result back.
