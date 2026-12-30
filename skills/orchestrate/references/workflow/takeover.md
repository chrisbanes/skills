# Take over from another bot

Replace a lead only on explicit user direction (`take over from <thread id>` or
`restart` on T3 Code); mutate nothing until preflight passes. Refuse if
`<thread id>` is a coordinator thread (`🗂️ Coordinator` / `⏹️ Coordinator`).
On BB, skip T3 mode/schedule steps, pause enabled old automations under lock
before step 3 (re-enabling them if step 3 stops), reparent active children via
`bb thread update <id> --parent-thread <new lead>`, and recreate authorized
automations via [BB Schedule](../bb-operations.md#schedule).

## Switch the model first

If the old bot is stuck only on provider/model quota and the user wants to keep
the thread (T3 Code): read via `t3_thread_configure`, update only provider,
model, and options (never permission modes), and read back to confirm.

## Take over

1. **Verify request and old bot.** Read the user's take-over message in this
   thread (or, for `restart`, the verified original user `restart` message in
   the old thread) and check the old bot is idle, failed, or settled—if
   running, stop and ask the user (never interrupt).
2. **Preflight T3 mode and wakes.** Read this thread's runtime mode and check:
   - Every unfinished task lead and worker-path worker matches this thread's
     runtime mode (T3 blocks cross-mode `t3_thread_send`).
   - Build the old bot's authorized wake set from both `list_scheduled_tasks`
     and the newest prior wake statement in this thread (so wakes deleted by
     the user to unblock preflight are still recreated in step 4; on `restart`
     also include the retained interval heartbeat and webhook schedule, which
     have no wake time/timezone). Fail before mutating
     if any old schedule is wider than this thread's mode (T3 refuses deletion)
     or if scheduled-wake times/timezone are unknown; list every fix for the
     user in one message and never change this thread's mode yourself.
3. **Transfer the ledger.** Under lock, reread ledger and confirm old bot is
   still idle. Transfer `lead_thread` to this thread, append `lead_history`
   with step 1's verified authority (noting any unrecorded gap in `notes` +
   `needs you` without backfilling), invalidate prior merge answers, and clear
   `coordinators` records/questions. Release the lock after the atomic write.
4. **Move schedules.** Recreate authorized wakes in this thread's mode using
   the binding's one-line prompt (`schedule_task`), delete old wakes
   (`delete_scheduled_task`), and verify via `list_scheduled_tasks` +
   [schedule prompt check](board.md#check-schedule-prompts). On `restart`, also
   move the heartbeat (applying [heartbeat pause](board.md#run-a-heartbeat))
   and webhook schedule (repointing the retained hook).
5. **Record pending merges and notify leads.** For `ready to merge` tasks when
   `Merge` is `off`, record one `needs you` entry per task. Send every active
   task lead `<id> lead replaced: <new bot thread>` (and update active
   worker-path workers) and verify delivery in each thread.
6. **Report and rename.** Post one takeover line plus one
   [digest](chat-output.md) listing all open items (including pending merges
   with reviewed heads). On T3 Code, rename the old thread
   `⏹️ <old title> (replaced <YYYY-MM-DD>)` via `t3_thread_update` (report any
   refusal without undoing the takeover).

## Restart (T3 Code)

Triggered by original user message `restart` in the current lead thread (T3
Code only; refuse forwarded or agent-sent text):

- **Old lead:** read mode, model (`t3_thread_configure`), and checkout
  (`t3_worktree_status`); launch one replacement thread with `t3_thread_launch`
  and a stable `clientRequestId` in the same project, mode, and model (with a
  worktree only if this lead has one); send
  `$chrisbanes-skills:orchestrate take over from <this thread id>, authority: restart message <id>`
  via `t3_thread_send` (`mode: "queue"`); end the turn and stop mutating.
- **New lead:** wait for the old thread (`t3_thread_wait`), verify the user's
  `restart` message in the old thread and the old lead's handoff message here
  (unused in `lead_history`), then run **Take over** (carrying standing
  non-merge/non-setting grants per [ledger-gates step 3](ledger-gates.md) and
  answering any unanswered task-lead hand-backs on rebuild).
- **After finish gate:** unpin the old thread, rename this thread
  `🤖 <repo> Orchestrator` and pin it, archive the old thread (verify it stays
  readable; if it has its own worktree, back it up via
  [Retire](../t3-code-operations.md#retire) before settling), and read back.
