# T3 Code binding

The worker's owner is the task lead on the task-lead path and the bot on the
worker path and for investigations.

1. **Rebuild.** The bot verifies the current project, linked environment and repository
   before any write. Resolve [repository facts](../SKILL.md#repository-defaults)
   from the trusted default branch and the skill defaults.
   Apply [ledger-gates step 5](workflow/ledger-gates.md) to persisted ledger
   fields first and make per-row reads (`t3_thread_read`, `pull_request_read`)
   only for rows that stay in view; shared inventory listings still run.
   Rebuild with paginated `t3_thread_list` (include settled threads and
   subagents when recovering handles), `t3_thread_read`, `pull_request_list`
   and `pull_request_read` for unfinished rows, pending cleanup or conflicting
   evidence. If a list or required read is incomplete, hold the
   affected row and report what is missing. A task title alone is ambiguous.
2. **Launch.** Use `t3_thread_launch` for a user-authorized, independently visible task
   thread. Pass the project ID, the title
   `<role emoji> <task ID> | <summary>` (🧭 task lead, 🔨 worker, 🔍 reviewer
   with summary `Review r<n> @ <7-char SHA>`, 🔬 investigation or triage; the
   summary is at most about 40 characters, written for a human reader and not
   copied from the issue title; a task's lead and worker share it; set once at
   launch, never renamed; a reviewer started with `delegate_task` gets the
   same kind of title through its `title` field; these task-thread emojis are
   separate from the `🤖`/`⏹️` names in [takeover](workflow/takeover.md)), the
   stable task ID in the brief, the selected
   `modelSelection`, the persisted `clientRequestId` and
   `workspaceStrategy` of type `worktree` with the verified remote default
   branch and `startFromOrigin: true`. With no remote use the local default
   and `startFromOrigin: false`. For investigations, use the ref recorded at
   [admission](workflow/admission.md) as `baseRef`. With no remote, use the
   verified local default if no revision was requested. Pass
   `startFromOrigin: false` for any verified ref available only locally,
   including fetched PR head refs, and for repositories without a remote.
   Pass a stand-alone message for a worker or investigator.
   Launch every task lead, worker and reviewer, by `t3_thread_launch` or
   `delegate_task` and including a replacement task lead, in the bot thread's
   runtime mode, because T3 blocks `t3_thread_send` from a child in another
   mode to the bot thread. Carry that mode in the task-lead brief. A
   replacement bot thread must match each unfinished child's mode, or stop at the
   [take-over preflight](workflow/takeover.md). A [`restart`](workflow/takeover.md#restart-t3-code)
   launches it that way, then renames, pins, unpins and archives or settles
   threads with `t3_thread_update` and `t3_thread_organize`.
   For the task lead, use a read-only planning worktree at the verified
   default branch. For a named issue, provision it and its worker at the
   separately verified delivery target from the brief, verifying the exact
   target SHA before starting either. Use the verified remote target branch
   with `startFromOrigin: true`, or a verified local SHA with
   `startFromOrigin: false` if needed. Mismatches hold launch or edits.
   Persist the row's path, authority pointer and launch key
   first. Omit the message and attachments to provision the thread idle.
   Record the returned link and ID, verify its checkout and base, then use
   Message to start it with the [lead-task brief](../../lead-task/SKILL.md#brief-and-hand-backs).
   Name `$lead-task` in a Codex brief. Use a stable `clientRequestId` for the
   start message. If its reply is lost, reconcile the recorded thread and
   message before retrying with the same key.
   Record the returned link and ID for worker and investigator launches.
   After launching a task's lead, worker, reviewer or investigator thread, put it in the task's group with `t3_thread_group` (one group per task ID, named `<task ID> | <summary>` with no emoji; `ungroup` it first if T3 auto-grouped it with its launcher), record the group ID (the bot in the ledger row, a task lead in its task state file; a lead never writes the ledger) and reuse that group on relaunch or takeover; keep the bot thread out of task groups, and treat a group as display-only, never evidence, as with titles.
   Before editing, have the worker report its path from `t3_worktree_status`
   in its own thread and [verify the task branch and exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   against the brief. Before editing, send the task ID, path, branch and SHA
   to the recorded owner via `t3_thread_send`, then wait. This wakes the owner
   to verify the sender and row, read the worker's effective model, and check
   the branch and SHA via targeted `t3_worktree_list` and Git at that path.
   On a match, the owner resumes that worker via `t3_thread_send`; otherwise
   hold edits. Reconcile a lost confirmation in the same task threads. If isolated
   top-level launch is unavailable, hold dispatch. Never silently substitute
   a background child. On a lost response, search thread, branch and worktree
   inventories for the recorded intent. Adopt one verified match. Replay the
   same key only after establishing absence and safe deduplication. Escalate
   uncertain absence or multiple matches.
3. **Message.** Use `t3_thread_read` with pagination for activity, handbacks, the original
   user grant, authority pointer, task-lead question answers and reviewer verdict.
   For a task-lead answer, read the row's bound task-lead thread. For a bot grant, read
   the current bound bot thread, except a grant a `restart` carries: read it at its
   `source.thread` ([ledger-gates step 3](workflow/ledger-gates.md)). For a named-issue outcome, verify the sender
   against the admitted task lead and refresh the exact tracker and host facts.
   For a [board authority pointer](workflow/board.md#verify-label-authority), the bot
   and task lead refetch the exact issue and event and verify current authority.
   For a chat authority pointer, read the bot thread
   named in the pointer. Match the recorded `messageId` to an original local
   item from that thread with `createdBy: "user"` and no `senderThreadId`.
   Read the full item if truncated. Check text, scope and later revocation.
   For every send in this binding, including the task-lead brief, nudges and
   continuations, apply [message delivery](workflow/message-delivery.md) with
   `t3_thread_send` and explicit `mode`: `"restart"` for a stop or safety
   hold, `"steer"` for a steer, otherwise `"queue"`, never `"auto"`.
   Apply the [chat output rule](workflow/chat-output.md) to every hand-back and message.
   Answer every `<id> paths:` hand-back with `t3_thread_send`: `go`, a hold
   with its reason, or a question, then `go` when a hold clears.
   Give the worker the owner handle. Send local and PR handbacks to that owner
   via `t3_thread_send` with task ID. Verify each against
   the worker thread and checkout or PR. A lost or duplicated notification
   resumes the existing row from evidence. If messaging is unavailable, surface the thread link to
   the user. Missing activity evidence is unknown, never proof of silence.
   For an investigation, send the task ID and answer or HEAD-mismatch blocker
   handback to the bot with `t3_thread_send`. The bot reads the handback and
   evidence in the worker thread.
   The worker asks for its decisions in its own thread. The task lead asks
   its questions in the task-lead thread. End the owner turn after dispatch.
   Reserve its waiting state for its own user questions.
4. **Review.** Follow the [review workflow](../../lead-task/references/review.md). Use
   `t3_thread_send` for owner-started review requests and responses. A task
   lead can launch a visible top-level reviewer using `t3_thread_launch`
   (titled per step 2) with
   `workspaceStrategy.type: worktree`, `baseRef` set to the exact reviewed SHA
   and `startFromOrigin: false`. Verify the SHA is available in the launch
   repository or hold review. Give the reviewer its own provisioned checkout
   for read-only checks. With T3 delegation,
   discover `orchestrator_capabilities` and use a fresh `delegate_task` for
   each review round, launched per step 2's runtime mode. Pass the worker's
   candidate worktree path for read-only checks. Retain the returned task and
   thread handles, follow the result's continuation and read the review
   record with `t3_thread_read`.
5. **Watch.** The worker follows [Shepherd’s native PR watch procedure](../../shepherd/references/provider-commands.md#other-hosts-with-native-pr-watches)
   for CI and feedback. When a PR opens, its owner attaches
   `watch_pull_request` with `until: merged` and ends the turn, and the bot
   never asks the user to ping it. If watching is unavailable for active
   work, the next owner wake reads the PR and routes feedback to the existing
   worker. Before parking, the task lead uses `unwatch_pull_request` for each
   exact task-owned thread and PR that could restart a writer. Verify
   `watching: false` for each and record which watches were active. The bot
   reads the host for recovery signals while parked. Restore those watches
   only after verified readmission. Leave merging to the bot.
6. **Merge.** Verify the user's grant and current gates, including the
   [closing-set gate](workflow/named-issue.md#verify-closing-references-and-merge)
   for a named issue. For an eligible GitHub PR, call `pull_request_merge`
   with the repository, number, `expectedHeadSha`, `auto: false` and
   `stack: false` when it can honor the verified merge policy. Otherwise use
   the selected host binding only if it enforces the reviewed head condition
   and the policy. Hold when either cannot be enforced. Read back the merged
   state. A queued merge stays pending.
7. **Schedule.** The bot inspects `list_scheduled_tasks` on authorized setup, then uses `schedule_task`
   for each missing configured wake time with `bindToCurrentThread: true` and
   `freshSession: true`. Match existing schedules to this lead, verify the wake
   set, effective timezone and next runs against the configured or user-approved
   schedule, and retain every wake ID. On the same authorization, create the optional
   [heartbeat](workflow/board.md#run-a-heartbeat) the same way, matched to this
   lead: `schedule: {type: "interval", everyMs: 3600000}`,
   `bindToCurrentThread: true`, `freshSession: true`; retain its ID. It runs hourly, ends posting nothing when no ledger row is active (bar the one-time fresh-lead proposal), answers unanswered hand-backs, nudges rows idle 2 hours, fills free slots, reads only rows in the ledger-gates step 5 view, and merges only under a verified standing merge grant (details in board.md). Every schedule's prompt is one line that invokes the skill and repeats none of its rules (for example `Scheduled orchestrate run for $chrisbanes-skills:orchestrate`), so each run follows the current skill; replace a matching schedule whose prompt is not in that form by creating it again with that prompt, deleting the old one with `delete_scheduled_task` and retaining the new ID, and leave a matching schedule already in that form alone. Combine the
   schedule ID and scheduled
   instant for an occurrence
   key stable across retries. Include it in a nudge to the task lead or
   worker-path worker. Read that recipient's thread for the key before
   advancing the counter. If the occurrence or delivery cannot
   be identified, defer the nudge and escalation. If scheduling or timezone verification is unavailable, report the
   gap and use manual reconciliation. On lead replacement, follow the
   [take-over procedure](workflow/takeover.md). Take-over steps 2 and 4 leave out interval schedules (those with no configured wake times). The take-over report tells the user an old heartbeat may still exist on the old thread, asks them to delete it and asks whether to schedule a new one; schedule nothing yourself. A `restart` is the exception: take-over steps 2 and 4 include the heartbeat, and it moves with the wakes, recreated here with `schedule_task` as above and the old one deleted with `delete_scheduled_task`, leaving exactly one, bound to the new thread. If exclusive access cannot be guaranteed,
   disable scheduled mutation and reconcile under one confirmed lead.
   Apply [wake ordering](workflow/board.md#run-a-wake) before Launch and post
   the [scheduled wake report](../SKILL.md) in the bound lead thread.
8. **Retire.** On verified merge, the owner calls `unwatch_pull_request` for the
   exact worker thread and PR and verifies watching is off, including when the worker missed the
   terminal event. On the task-lead path, inventory the worker and every
   reviewer round by their recorded handles. Capture each separate reviewer
   worktree's path before settlement so it can be retired and verified.
   Account for a shared worker checkout once. Apply the
   [reviewer-checkout rule](../../lead-task/references/review.md#retire-reviewer-checkouts).
   A reviewer round is settled once its verdict is recorded: copy its outputs,
   retire its checkout, then settle and read back, with the same steps below;
   a round whose thread shares another live thread's checkout (recorded
   `shared`, or its worktree path is that checkout) settles at retire instead.
   The settled thread stays readable, so the merge gate still reads `ship`
   there. At retire, settle any round still open, then verify all are settled.
   Settle completed threads
   with `t3_thread_organize` and confirm readback. Settle behaviour depends on
   the user's T3 configuration: assume settling may remove the thread's
   checkout and untracked files. Never change that configuration or skip
   settling to protect a worktree. Before every settle (worker, reviewer,
   investigator or task lead), the settling owner copies the checkout's
   untracked or ignored plan and scratch files (planning drafts such as
   `.scratch/to-plan/`, which Git ignores, investigation reports, prototypes) to
   `<ledger directory>/artifacts/<task ID>/<thread ID>/`, keeping checkout-
   relative paths inside it and outside every checkout, so copies from the
   worker, reviewers and lead cannot overwrite each other. It also saves
   uncommitted tracked changes there as a `git diff HEAD --binary` patch. It
   records in the row (bot) or task state (task lead) the source thread, its
   checkout path and HEAD SHA, the copied paths and any patch path. A checkout
   with no untracked or ignored work and no uncommitted tracked changes needs
   no copy.
   Release managed worktrees through their owner's supported lifecycle and
   verify the recorded path and Git worktree registration separately. The T3
   worktree list can omit detached checkouts. Record a host-cleanup handoff
   as retained pending removal while the path or registration exists.
   If settlement or retirement is unavailable, record the retained handle
   or path and pending cleanup. On abandonment keep the branch; settling
   may remove the checkout, so copy its work first as above.
   For verified named-issue no-change with terminal tracker readback,
   retire only clean eligible checkouts at the accepted baseline with no
   unpublished work. Skip PR unwatch when inapplicable and preserve the
   branch. A closure-only outcome has no worker or reviewer to settle.
   After a task lead reports `retired`, the bot uses the same settlement and
   worktree readback for the task-lead thread and its planning checkout.
   After a verified `<id> cleanup pending: stopped`, the bot uses
   `t3_thread_organize` with `action: settle` and verifies the lead is settled,
   then records whether its planning worktree remains. If settlement cannot be
   verified, record the retained thread and pending settlement.
   Before either settle, wait for the lead's run to finish, as its hand-back
   arrives before its turn ends: use `t3_thread_wait` or a `t3_thread_read`
   status readback. If settlement answers "still running", retry once after the
   run ends. Never interrupt the lead to settle it. For a lead, the order is:
   wait for its run to end, copy, then settle.
   After a completed investigation, use the same thread settlement and readback
   for the investigator and retire only its eligible scratch checkout. Skip PR
   unwatch. Copy its reports, prototypes and uncommitted tracked changes
   before settling, as above, then read back and record whether the checkout
   remains.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these tools, and record outcomes for the installed T3 Code version.
