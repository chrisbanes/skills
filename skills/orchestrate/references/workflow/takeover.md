# Take over from another bot (T3 Code)

Replace a lead only on the user's direction, and change nothing until every
check that can fail has passed. Triggered by `take over from <thread id>`,
carried as skill arguments. The model switch, mode preflight and wake move use
T3 tools. On BB or Orca, skip steps 2 and 4 and read the old thread through
that binding's Message or Rebuild step. Run that binding's pause step after
step 1 and before step 3, its reparent step after step 3 under owner
verification, and create replacement automations through its Schedule step.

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

1. **Verify the old bot.** Read it with `t3_thread_read`. It must be idle,
   failed or settled. If it is running, stop, say so and ask the user. Never
   interrupt it.
2. **Preflight the mode.** Read this thread's runtime mode and compare it
   with both groups. Any failure stops before any mutation, names one fix,
   leaves the ledger, schedules and leads untouched, and is reported once.
   - Running task leads and workers: T3 blocks `t3_thread_send` between
     threads in different modes, so any mismatch, broader or narrower, fails.
   - The old bot's scheduled wakes (`list_scheduled_tasks`): fail only if
     this thread is narrower, because T3 refuses that thread's deletion of a
     wider schedule. Do not attempt the refused deletion.

   The fix is to set this thread to the running children's mode. If the old
   wakes are still wider than that mode, ask the user to delete the named
   schedules instead of widening this thread.
3. **Transfer the ledger.** Verify the user's take-over message in this thread
   through the binding's Message step: the sender is the user and the text
   authorizes the replacement. Take the ledger lock, reread the ledger and
   read the old bot again, because its wakes are still live. If it is running,
   release the lock and stop. Otherwise transfer ownership to this thread,
   append `lead_history` with that authority and invalidate prior merge grants
   per [ledger-gates step 3](ledger-gates.md). Release the lock after that
   atomic write, so a stop or wait in steps 4 to 6 never defers other wakes.
   Before each later ledger write, re-take the lock and verify the owner.
4. **Move the wakes.** Create this thread's scheduled wakes in its own mode with
   `schedule_task`, then delete the old ones with `delete_scheduled_task`. Verify
   with `list_scheduled_tasks` that exactly one set remains, bound to this
   thread. On a mismatch, stop and report. Do not delete the new set.
5. **Re-ask merge grants.** Record one `needs you` entry per pending task with
   its reviewed head ([ledger-gates step 4](ledger-gates.md)), then post one
   message listing every pending task and its reviewed head. That message counts
   as the needs-you update. Grants stay invalid until verified in this thread.
6. **Notify the leads.** Send every task lead `<id> lead replaced: <new bot
   thread>` and read each recipient thread to confirm delivery. On the worker
   path, also update each active worker with the new lead handle. Resend only
   after confirming the first send was lost.
7. **Report.** Post one line for the takeover, then a single "needs you"
   [digest](board.md#chat-output-and-needs-you-digest) of other pending items,
   if any. Do not repeat the merge grants from step 5.

Finish only when steps 1 to 7 are done and verified: one owner in the ledger,
exactly one enabled wake set, and delivery confirmed to every task lead. A step
that fails names the next action and waits for the user.
