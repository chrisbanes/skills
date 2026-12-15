# BB binding

Use the installed `bb` CLI, or `$BB_CLI` inside a BB thread, with `--json` on
every command whose result the lead records. Check `bb guide <chapter>`
before relying on a flag below; hold the affected step if the guide
disagrees.

In Launch, Message, Review, Watch and Retire, "the lead" means the parent of
the thread being handled: the task lead for a worker or reviewer on the
task-lead path, otherwise the bot. A task lead therefore spawns its worker
and reviewers with `--parent-thread <task-lead thread ID>`. Merge and
Schedule stay with the bot.

1. **Rebuild.** Run `bb status` and `bb project list --json`. Verify the
   current project, machine and repository before any write. Resolve
   [repository facts](../SKILL.md#repository-defaults) from the trusted default
   branch and the skill defaults. Apply
   [ledger-gates step 5](workflow/ledger-gates.md) to persisted ledger fields
   first and make per-row reads (`bb thread show`, `bb thread log`) only for
   rows that stay in view; shared inventory listings still run.
   Rebuild with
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
   with `--project <id>`,
   `--title "<role emoji> <task ID> <launch key> | <summary>"` (role emoji and
   summary as in the [T3 Code Launch step](t3-code.md)),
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
   or deletes its children and retires their checkouts. Before archiving or
   deleting a lead, move each unfinished or abandoned child to the
   replacement lead with `bb thread update <id> --parent-thread <lead>`, or
   hold. Record the thread ID from spawn. Once provisioning finishes, record
   `environment.id` and `environment.path` from `bb thread show`. BB names
   the branch itself from the title and thread ID.
   Spawn takes no idempotency key (`bb` 0.52.0, [get-bb/bb#9449](https://github.com/get-bb/bb/issues/9449)), so persist a
   stable launch key first, the bot in the ledger and a task lead in its task
   state file, and put it in the title and the brief's first line.
   On a lost reply, list the lead's children with
   `bb thread list --parent-thread <lead> --include-archived --include-hidden --json`
   on every page and run `bb thread search "<launch key>" --json`, which is
   complete only when both groups report `totalCapped: false`. Count a
   `pending` or provisioning thread as a launch. Adopt one match whose title
   and first prompt carry the key, then check its environment. Spawn again
   only after both reads are complete and empty; escalate any other result.
   Before editing, the worker reports `$BB_ENVIRONMENT_ID`, its path, branch
   and HEAD SHA in its own thread. It [verifies the exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   against the brief, sends the task ID and those facts to the lead with
   `bb thread tell <lead> --message-file - --mode queue`, and waits. The lead
   verifies the sender and row. It reads the worker's effective model from
   `executionOptions.model` in `bb thread show --json`. It checks the path with
   `bb environment show <environment-id>` and the branch and SHA with Git at
   that path. On a match the lead resumes the worker with `bb thread tell`;
   otherwise hold edits.
   For a task lead, the bot spawns under its own thread with the same flags
   and `--base-branch origin/<default>` for a read-only planning worktree.
   Its prompt is a check-in, not the brief: report the facts above and wait.
   After recording the thread ID and verifying the checkout and base as
   above, the bot starts the task lead by sending the
   [lead-task brief](../../lead-task/SKILL.md#brief-and-hand-backs) with
   `bb thread tell`. Name `$lead-task` in a Codex brief. If that reply is
   lost, read the task lead's log for the brief before resending.
3. **Message.** Use `bb thread log <id>` (`--format json --after-seq <seq>`
   for increments) for activity, handbacks, the user's grant and the
   reviewer's verdict.
   For every send in this binding, apply
   [message delivery](workflow/message-delivery.md) with
   `bb thread tell <id> --message-file - --mode queue`.
   Apply the [chat output rule](workflow/chat-output.md) to every hand-back and message.
   Answer every `<id> paths:` hand-back the same way: `go`, a hold with its
   reason, or a question, then `go` when a hold clears.
   The worker sends local and PR handbacks to the lead the
   same way, with the task ID. In `bb thread log <lead> --format json`, a
   handback's `client/turn/requested` event has `initiator: "agent"` and the
   worker's `senderThreadId`; verify it against the row. Accept a grant only
   from an event with `initiator: "user"`, a null `senderThreadId` and no
   `originPluginId`. A task lead sends hand-backs to the bot the same way, and
   the bot verifies `senderThreadId` against the row's task-lead handle. A
   chat authority pointer's `messageId` is the grant event's `seq`. Read
   every page of `bb thread log <bot> --format json --after-seq <seq - 1>`:
   apply the grant fields above to the first event and check the rest for
   revocation. Until a recorded [pre-trial](pre-trial-checks.md) grant check
   passes on the installed bb version, a bot hosted in BB treats every user
   grant read from BB, chat replies included, as unverifiable, because bb
   0.52.0 logs an agent's `bb thread tell` with `BB_THREAD_ID` unset with these
   same fields: it holds merges and every other grant-gated action, reports
   the hold, and the user acts outside BB or runs the bot from T3 Code. A task lead under a bot in another runtime
   takes its authority from that bot's brief. On lead replacement, run
   `bb thread update <id> --parent-thread <new lead>` for every active task
   lead, and for every active worker and reviewer on the worker path; a task
   lead keeps its own children. `restart` is T3 Code only; BB keeps `take over from` unchanged.
   A lost or duplicated message resumes the existing row from evidence. Missing activity evidence is unknown, never proof of silence.
   Send investigation HEAD-mismatch handbacks via the same `bb thread tell`.
   Read investigation answers and evidence from the worker's output. The worker
   asks for decisions in its own thread.
4. **Review.** Follow the [review workflow](../../lead-task/references/review.md). Spawn a
   separate reviewer thread, titled per step 2 with summary
   `Review r<n> @ <7-char SHA>`, with the worker's parent, notification and
   visibility flags and `--new-environment worktree --base-branch <reviewed SHA>`
   to keep its worktree separate from the worker's checkout. Provision a new
   reviewer and worktree at the repaired SHA for each recheck. Tell the
   reviewer to run checks in its own provisioned worktree. Use
   `bb thread tell` for relay messages and the reviewer's handback with task
   ID, verdict and SHA to the worker or lead who started it. Whoever starts
   the reviewer records its thread ID and ends their turn. Read the review
   record with `bb thread output <id>`.
5. **Watch.** BB has no native PR watch, so the worker follows
   [Shepherd's](../../shepherd/SKILL.md) polling procedure and leaves merging
   to the bot. Its timer is a queued message to itself,
   `bb thread tell "$BB_THREAD_ID" --send-at <interval> --mode queue`, naming
   the task ID and PR, after which it ends the turn. BB records a self-sent
   message as `initiator: "user"` ([get-bb/bb#8992](https://github.com/get-bb/bb/issues/8992)),
   so only workers set timers, and a timer never answers a decision.
   Before the lead stops, parks or retires a worker, it reads
   `bb thread queue list <id> --json` and removes each pending timer with
   `bb thread queue delete <id> <message-id>`, then rereads the queue to
   confirm none remain.
6. **Merge.** Never use `bb pull-request` to gate or merge: its commands
   carry no head SHA, `merge` has no head-SHA precondition, and `show`
   returns the last-seen PR while the machine is offline
   ([get-bb/bb#9450](https://github.com/get-bb/bb/issues/9450)). After verifying the user's grant and current gates, the lead
   merges directly per [Shepherd's provider commands](../../shepherd/references/provider-commands.md)
   with `--match-head-commit <SHA>`, without `--auto`, and reads back the
   merged state. A queued merge stays pending. Hold if `gh` is unavailable.
7. **Schedule.** On authorized setup, inspect
   `bb automation list --target-thread <lead thread ID> --json`. Match each
   to this lead by cron day and time set and timezone. Create each missing configured
   wake with `bb automation create --project <id>`, a stable `--name`,
   `--cron "<m> <h> * * <days>"`, the configured or user-approved `--timezone`,
   the lead's provider, model and `--permission-mode`, a wake `--prompt` and
   `--target-thread <lead thread ID>`. If the automations plugin is off,
   report the gap and use manual reconciliation. The run re-prompts the lead thread with a turn headed
   `[bb automation due:<automation ID>]`. It reuses the lead's context, so the
   lead rebuilds before trusting anything it remembers. Verify `enabled`,
   `trigger.timezone` and `nextRunAt` with `bb automation show`, and record
   every wake ID. On the same authorization, create the optional
   [heartbeat](workflow/board.md#run-a-heartbeat) the same way, matched to this
   lead, with `--cron "0 * * * *"` and the same timezone; retain its ID. It runs hourly, ends posting nothing when no ledger row is active, answers unanswered hand-backs, nudges rows idle 2 hours, fills free slots, reads only rows in the ledger-gates step 5 view, and merges only under a verified standing merge grant (details in board.md).
   Every wake and heartbeat `--prompt` is one line that invokes the skill and repeats none of its rules, so each run follows the current skill; replace a matching automation whose prompt is not in that form by recreating it with that prompt, pausing the old one and retaining the new ID (or edit its prompt in place if the CLI offers that), and leave a matching automation already in that form alone.
   Every `bb automation` command needs `--project <id>`. Use the
   automation ID and the run's `scheduledFor` from
   `bb automation runs <id> --project <id> --json` as the occurrence key.
   Include it in a nudge, and read the worker thread for that key before
   advancing the counter. If the occurrence or delivery cannot be
   identified, defer the nudge and escalation. On lead replacement,
   `bb automation pause` every automation for this lead, including the heartbeat, before creating replacements. To re-enable a paused automation, run
   `bb automation resume <id> --project <id>` and verify `enabled`. If
   exclusive access cannot be guaranteed, pause scheduled mutation and
   reconcile under one confirmed lead. Apply
   [wake ordering](workflow/board.md#run-a-wake) before Launch and post the
   [scheduled wake report](../SKILL.md) in the lead thread.
8. **Retire.** Before archiving or stopping any worker, remove its timers
   per Watch. On verified merge, take the worker and every reviewer round
   from their recorded handles and environment IDs, looking up any missing
   ID with `bb thread show` before archiving. Archived-thread readability is
   unverified, so the owner archives a reviewer round early only once a
   later round replaced it and its verdict is recorded; archive the rest at
   retire. Archive each with
   `bb thread archive <id>` and confirm `thread.archivedAt`. The checkout
   retires five minutes after the last archive; unarchiving before then
   cancels teardown. After a mistaken archive, run `bb thread unarchive <id>`
   within that window. After teardown, unarchive and run
   `bb thread restore-environment <id>`, which re-creates the worktree on
   its branch but loses uncommitted changes. Verify
   `destroyed` with `bb environment show <id>`, and check the path, Git
   worktree registration and branch separately. Record a retained path or
   needs-recovery state as pending cleanup. On abandonment, never archive
   the worker, because archiving retires its checkout. Run `bb thread stop`
   to release its runtime, which keeps the branch and worktree. Confirm the stop in `bb thread show <id> --json`.
   Delete a task thread only when authorized, and first run
   `bb thread export <id> -o <file outside checkouts>` so
   `bb thread import <file>` can restore it.
   After a completed investigation, archive the investigator and verify thread
   and checkout disposition as above only when its scratch checkout is eligible.
   Otherwise use `bb thread stop` to preserve the checkout and record pending cleanup.
   After a task lead's verified `<id> retired` (its single post-merge
   message, which carries the issue outcome), the bot lists
   `bb thread list --parent-thread <task lead> --include-archived --include-hidden --json`
   and requires every child archived with its checkout `destroyed`, because
   archiving the task lead also archives its children. It then archives the
   task lead and verifies its planning checkout as above. After a verified
   `<id> cleanup pending: stopped`, the bot runs `bb thread stop <task lead>`
   and records the retained thread and pending settlement. Archiving it then
   would archive the retained worker and retire its checkout.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these commands, and record outcomes for the installed `bb --version`.
For the grant check, try `bb thread tell` from a worker with `BB_THREAD_ID`
unset. On bb 0.52.0 the check
failed: the tell was logged as `initiator: "user"` with a null
`senderThreadId`; see step 3.
