# BB binding

Use the installed `bb` CLI, or `$BB_CLI` inside a BB thread, with `--json` on
every command whose result the lead records. Check `bb guide <chapter>`
before relying on a flag below; hold the affected step if the guide
disagrees.

1. **Rebuild.** Run `bb status` and `bb project list --json`. Verify the
   current project, machine and repository before any write. Resolve
   [repository facts](../SKILL.md#repository-defaults) from the trusted default
   branch and the skill defaults. Rebuild with
   every page of `bb thread list --project <id> --include-archived --include-hidden --json`.
   Follow each `--offset` until a page comes back short. Then run
   `bb thread show <id> --json` and `bb thread log <id> --all` for unfinished
   rows, pending cleanup or conflicting evidence, and every page of
   `bb environment list --project <id> --json`; add `--status destroyed` to
   see retired checkouts. Read PR facts from the code host with
   [Shepherd's provider commands](../../shepherd/references/provider-commands.md).
   `bb pull-request show <environment-id>` can report a stale pull request
   while the machine is offline, so never use it for a gate. If a page or
   required read is incomplete, hold the affected row and report what is
   missing.
2. **Launch.** Write the brief to a file. Use `bb thread spawn` for the worker
   with `--project <id>`, `--title "<task ID> <summary>"`,
   `--prompt-file <brief>`, the selected `--provider` and `--model` and
   `--new-environment worktree`. For code work, pass `--base-branch origin/<default>`
   so provisioning fails instead of starting from a stale copy. With no remote,
   pass the local default branch. For investigations, pass `--base-branch <recorded SHA>`
   from [admission](workflow/admission.md), using the local default's recorded SHA
   when there is no remote and no revision was requested. For fork PRs, follow
   the [pre-provisioning fetch](workflow/admission.md#admit-work). Hold launch
   if the commit is absent from BB's launch repository.
   Add `--parent-thread <lead thread ID>`,
   `--parent-notifications stuck` and `--visibility visible`. `stuck` wakes
   the lead only for worker failures, interruptions and blockers. Never pass
   `--lifecycle-owner-thread`. Archiving or deleting a parent also archives
   or deletes its children and retires their checkouts, so never archive or
   delete a lead with unfinished or abandoned children. Record the thread ID
   from spawn. Once provisioning finishes, record `environment.id` and
   `environment.path` from `bb thread show`. BB names the branch itself from
   the title and thread ID. Spawn takes no idempotency key. On a lost reply,
   list the lead's children with
   `bb thread list --parent-thread <lead> --include-archived --json`. Match
   the task ID in the title and check the environment list. Adopt one
   verified match. Spawn again only after establishing absence, and escalate
   uncertain absence or multiple matches.
   Before editing, the worker reports `$BB_ENVIRONMENT_ID`, its path, branch
   and HEAD SHA in its own thread. It [verifies the exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   against the brief, sends the task ID and those facts to the lead with
   `bb thread tell <lead> --message-file - --mode queue`, and waits. The lead
   verifies the sender and row. It reads the worker's effective model from
   `executionOptions.model` in `bb thread show --json`. It checks the path with
   `bb environment show <environment-id>` and the branch and SHA with Git at
   that path. On a match the lead resumes the worker with `bb thread tell`;
   otherwise hold edits.
3. **Message.** Use `bb thread log <id>` (`--format json --after-seq <seq>`
   for increments) for activity, handbacks, the user's grant and the
   reviewer's verdict. Use `bb thread tell <id> --message-file - --mode queue`
   for a worker nudge or continuation. A `queued` delivery is accepted, so
   never resend it. The worker sends local and PR handbacks to the lead the
   same way, with the task ID. In `bb thread log <lead> --format json`, a
   handback's `client/turn/requested` event has `initiator: "agent"` and the
   worker's `senderThreadId`; verify it against the row. Accept a grant only
   from an event with `initiator: "user"`, a null `senderThreadId` and no
   `originPluginId`. On lead replacement, run
   `bb thread update <id> --parent-thread <new lead>` for every active worker
   and reviewer. A lost or duplicated message resumes the existing row from
   evidence. Missing activity evidence is unknown, never proof of silence.
   Send investigation HEAD-mismatch handbacks via the same `bb thread tell`.
   Read investigation answers and evidence from the worker's output. The worker
   asks for decisions in its own thread.
4. **Review.** Follow the [planned review route](workflow/review.md#plan-the-review).
   The worker starts the reviewer unless the plan requires a
   [lead relay](workflow/review.md#relay-through-the-lead). Use `bb thread tell`
   for relay requests, verdicts and findings. Spawn the reviewer as a separate
   thread on a different model, with the worker's parent, notification and
   visibility flags and `--new-environment worktree --base-branch <reviewed SHA>`.
   Give it the [read-only review brief](workflow/review.md#run-the-review) with
   the candidate worktree path. Have it send the task ID, verdict and SHA to
   the lead with `bb thread tell`. Record its thread ID and end the lead turn.
   On the reviewer's message, verify the sender and read the verdict from its
   own `bb thread output <id>`. For a recheck on the worker-started route, send
   the incremental diff with `bb thread tell` to that reviewer if available.
   Otherwise start a fresh reviewer with the earlier findings and original inputs.
   If the needed model, evidence or reviewer thread is unavailable, hold push
   and merge.
5. **Watch.** BB has no native PR watch, so the worker follows
   [Shepherd's](../../shepherd/SKILL.md) polling procedure and leaves merging
   to the lead.
6. **Merge.** `bb pull-request merge` has no head-SHA precondition, so never
   use it. After verifying the user's grant and current gates, the lead
   merges directly per [Shepherd's provider commands](../../shepherd/references/provider-commands.md)
   with `--match-head-commit <SHA>`, without `--auto`, and reads back the
   merged state. Hold if `gh` is unavailable.
7. **Schedule.** On authorized setup, inspect
   `bb automation list --project <id> --json`. Create each missing weekday
   wake with `bb automation create --project <id>`, a stable `--name`,
   `--cron "<m> <h> * * 1-5"`, the configured or user-approved `--timezone`,
   the lead's provider, model and `--permission-mode`, a wake `--prompt` and
   `--target-thread <lead thread ID>`. If the automations plugin is off,
   report the gap and use manual reconciliation. The run re-prompts the lead thread with a turn headed
   `[bb automation due:<automation ID>]`. It reuses the lead's context, so the
   lead rebuilds before trusting anything it remembers. Verify `enabled`,
   `trigger.timezone` and `nextRunAt` with `bb automation show`, and record
   both IDs. Every `bb automation` command needs `--project <id>`. Use the
   automation ID and the run's `scheduledFor` from
   `bb automation runs <id> --project <id> --json` as the occurrence key.
   Include it in a nudge, and read the worker thread for that key before
   advancing the counter. If the occurrence or delivery cannot be
   identified, defer the nudge and escalation. On lead replacement,
   `bb automation pause` both automations before creating replacements. If
   exclusive access cannot be guaranteed, pause scheduled mutation and
   reconcile under one confirmed lead. Post the
   [scheduled wake report](../SKILL.md) in the lead thread.
8. **Retire.** On verified merge, archive the worker and reviewer with
   `bb thread archive <id>` and confirm `thread.archivedAt`. The checkout
   retires five minutes after the last archive; unarchiving before then
   cancels teardown. Verify
   `destroyed` with `bb environment show <id>`, and check the path, Git
   worktree registration and branch separately. Record a retained path or
   needs-recovery state as pending cleanup. On abandonment, never archive
   the worker, because archiving retires its checkout. Run `bb thread stop`
   to release its runtime, which keeps the branch and worktree.
   After a completed investigation, archive the investigator and verify thread
   and checkout disposition as above only when its scratch checkout is eligible.
   Otherwise use `bb thread stop` to preserve the checkout and record pending cleanup.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these commands, and record outcomes for the installed `bb --version`.
For the grant check, try `bb thread tell` from a worker with `BB_THREAD_ID`
unset.
