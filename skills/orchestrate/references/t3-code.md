# T3 Code binding

1. **Rebuild.** Verify the current project, linked environment and repository
   before any write. Resolve [repository facts](../SKILL.md#repository-defaults)
   from the trusted default branch and the skill defaults.
   Rebuild with paginated `t3_thread_list` (include settled threads and
   subagents when recovering handles), `t3_thread_read`, `pull_request_list`
   and `pull_request_read` for unfinished rows, pending cleanup or conflicting
   evidence. If a list or required read is incomplete, hold the
   affected row and report what is missing. A task title alone is ambiguous.
2. **Launch.** Use `t3_thread_launch` for a user-authorized, independently visible task
   thread. Pass a stand-alone message, the project ID, the title
   `<task ID> <summary>`, the stable task ID in the brief, the selected
   `modelSelection`, the persisted `clientRequestId` and
   `workspaceStrategy` of type `worktree` with the verified remote default
   branch and `startFromOrigin: true`. With no remote use the local default
   and `startFromOrigin: false`. For investigations, use the ref recorded at
   [admission](workflow/admission.md) as `baseRef`. With no remote, use the
   verified local default if no revision was requested. Pass
   `startFromOrigin: false` for any verified ref available only locally,
   including fetched PR head refs, and for repositories without a remote.
   Record the returned thread link and ID.
   Before editing, have the worker report its path from `t3_worktree_status`
   in its own thread and [verify the task branch and exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   against the brief. Before editing, send the task ID, path, branch and SHA
   to the recorded lead via `t3_thread_send`, then wait. This wakes the lead
   to verify the sender and row, read the worker's effective model, and check
   the branch and SHA via targeted `t3_worktree_list` and Git at that path.
   On a match, the lead resumes that worker via `t3_thread_send`; otherwise
   hold edits. Reconcile a lost confirmation in the same task threads. If isolated
   top-level launch is unavailable, hold dispatch. Never silently substitute
   a background child. On a lost response, search thread, branch and worktree
   inventories for the recorded intent. Adopt one verified match. Replay the
   same key only after establishing absence and safe deduplication. Escalate
   uncertain absence or multiple matches.
3. **Message.** Use `t3_thread_read` with pagination for activity, handbacks, the original
   user grant and reviewer verdict. Match the recorded `messageId` to an
   original local item from this lead thread with `createdBy: "user"` and no
   `senderThreadId`. Read the full item if truncated. Use `t3_thread_send` for a worker nudge
   or continuation. Give the worker the lead handle; send both local and PR
   handbacks to that lead via `t3_thread_send` with task ID. Verify each against
   the worker thread and checkout or PR. A lost or duplicated notification
   resumes the existing row from evidence. If messaging is unavailable, surface the thread link to
   the user. Missing activity evidence is unknown, never proof of silence.
   For an investigation, send the task ID and answer or HEAD-mismatch blocker
   handback to the lead with `t3_thread_send`. The lead reads the handback and
   evidence in the worker thread.
   The worker asks for decisions in its own thread. End the lead turn after
   dispatch; reserve its waiting state for the lead's own user questions.
4. **Review.** Follow the [planned review route](workflow/review.md#plan-the-review).
   The worker starts the reviewer unless the plan requires a lead relay.
   For a [relay](workflow/review.md#relay-through-the-lead), use
   `t3_thread_send` for the worker's review requests and the lead's verdicts
   and findings. With T3 delegation, the launcher discovers
   `orchestrator_capabilities` and uses `delegate_task` with the
   [read-only review brief](workflow/review.md#run-the-review). Record the
   returned task and thread handles and follow the result's continuation.
   For a fresh recheck, include prior findings and both the original and
   incremental diff. Read the reviewer's actual verdict. If the needed model,
   evidence or reviewer thread is unavailable, hold push and merge.
5. **Watch.** The worker follows [Shepherd’s native PR watch procedure](../../shepherd/references/provider-commands.md#other-hosts-with-native-pr-watches)
   for CI and feedback. Use `watch_pull_request` with `until: merged` and end
   the turn. If watching is unavailable, the next lead wake reads the PR and
   routes feedback to the existing worker. Leave merging to the lead.
6. **Merge.** After the lead verifies the user's grant and current gates, it calls
   `pull_request_merge` with the repository, number, `expectedHeadSha`,
   `auto: false` and `stack: false`. Read back the merged state. A queued
   merge stays pending. If the SHA precondition is unavailable, use an
   authorized host binding that implements it or hold.
7. **Schedule.** On authorized setup, inspect `list_scheduled_tasks`, then use `schedule_task`
   for each missing weekday fixed time with `bindToCurrentThread: true` and
   `freshSession: true`. Match existing schedules to this lead, verify weekday
   set, effective timezone and next runs against the configured or user-approved
   schedule, and retain both IDs. Combine the schedule ID and scheduled
   instant for an occurrence
   key stable across retries. Include it in a nudge; read the worker thread for
   that key before advancing the counter. If the occurrence or delivery cannot
   be identified, defer the nudge and escalation. If scheduling or timezone verification is unavailable, report the
   gap and use manual reconciliation. Pause the two schedules on lead
   replacement before binding replacements. If exclusive access cannot be guaranteed,
   disable scheduled mutation and reconcile under one confirmed lead.
   Post the [scheduled wake report](../SKILL.md) in the bound lead thread.
8. **Retire.** On verified merge, call `unwatch_pull_request` for the exact worker thread
   and PR and verify watching is off, including when the worker missed the
   terminal event. Settle completed threads with `t3_thread_organize` and confirm readback.
   Release managed worktrees through their owner's supported lifecycle and
   verify the recorded path and Git worktree registration separately. The T3
   worktree list can omit detached checkouts. Record a host-cleanup handoff
   as retained pending removal while the path or registration exists.
   If settlement or retirement is unavailable, record the retained handle
   or path and pending cleanup. On abandonment preserve the checkout and
   branch. Avoid archiving if it would remove that checkout.
   After a completed investigation, use the same thread settlement and readback
   for the investigator and retire only its eligible scratch checkout. Skip PR
   unwatch and preserve any shared checkout. If settlement would remove an
   ineligible checkout, retain the thread and record pending cleanup.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these tools, and record outcomes for the installed T3 Code version.
