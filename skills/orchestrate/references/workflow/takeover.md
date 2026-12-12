# Take over from another bot (T3 Code)

Replace a lead only on the user's direction, and change nothing until every
check that can fail has passed. Triggered by `take over from <thread id>`,
carried as skill arguments. The model switch, mode preflight and wake move use
T3 tools. On BB or Orca, apply take-over steps 1, 3 and 5 to 7, reading the old
thread through that binding's Message or Rebuild step, and run that binding's
pause and reparent steps before step 3.

## Switch the model first

Prefer keeping the old bot thread when it is stuck only on its provider or
model (quota, outage) and the user wants to keep the thread.

1. Read the old thread's provider, model and modes with `t3_thread_configure`.
2. Set only provider, model and options. Leave permission modes unchanged. The
   thread rebuilds from the ledger on its next wake. Nothing else moves.
3. Take over only when the old bot is stuck on something else, or when the
   user asks for a new thread. Never create a new thread unasked.

This switch is verified by reading only. It has not been exercised, so confirm
the new provider and model by reading the thread again and report any mismatch.

## Take over

1. **Verify the old bot.** Read it with `t3_thread_read`. It must be idle,
   failed or settled. If it is running, stop, say so and ask the user. Never
   interrupt it.
2. **Preflight the mode.** Read this thread's runtime mode and compare it
   with both groups. Any failure stops before any mutation, names the exact
   fix, leaves the ledger, schedules and leads untouched, and is reported once.
   - Running task leads and workers: T3 blocks `t3_thread_send` between
     threads in different modes, so any mismatch, broader or narrower, fails.
     The fix is to set this thread to their mode.
   - The old bot's scheduled wakes (`list_scheduled_tasks`): fail only if
     this thread is narrower, because T3 refuses that thread's deletion of a
     wider schedule. The fix is to switch this thread's mode or delete the
     named schedules. Do not attempt the refused deletion.
3. **Transfer the ledger.** Take the ledger lock and reread the ledger. Under
   lock, transfer ownership to this thread, append `lead_history` and invalidate
   prior merge grants per [ledger-gates step 3](ledger-gates.md). Release the
   lock after that atomic write, so a stop or wait in steps 4 to 6 never defers
   other wakes. Verify the owner under lock before each later mutation.
4. **Move the wakes.** Create this thread's scheduled wakes in its own mode with
   `schedule_task`, then delete the old ones with `delete_scheduled_task`. Verify
   with `list_scheduled_tasks` that exactly one set remains, bound to this
   thread. On a mismatch, stop and report. Do not delete the new set.
5. **Re-ask merge grants.** Record one `needs you` entry per pending task with
   its reviewed head ([ledger-gates step 4](ledger-gates.md)). Step 7's single
   prompt lists them all. Grants stay invalid until verified in this thread.
6. **Notify the leads.** Send every task lead `<id> lead replaced: <new bot
   thread>` and read each recipient thread to confirm delivery. On the worker
   path, also update each active worker with the new lead handle. Resend only
   after confirming the first send was lost.
7. **Report.** Post one line for the takeover, then a single "needs you"
   [digest](board.md#chat-output-and-needs-you-digest) if anything is pending.
   The digest carries the merge-grant prompt: every pending task and its
   reviewed head in one message, with no separate grant message.

Finish only when steps 1 to 7 are done and verified: one owner in the ledger,
exactly one wake set, and delivery confirmed to every task lead. A step that
fails names the next action and waits for the user.
