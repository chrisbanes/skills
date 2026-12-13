# Orca binding

The lead runs as an Orca agent that coordinates one orchestration Run. Read
`orca skills get orca-cli` and `orca skills get orchestration --full` from
the installed binary first; hold any step the guide contradicts. Use
`--json` and pass `--environment local` on Run, Task and worker commands.
Write briefs and bodies to files. Orca wakes the lead with mail, so never
poll or run `check` in scripts.

Agents that Orca launches can stop at a first-run screen, such as Claude
Code's bypass-permissions warning or Codex's hooks review. The start then
reports `blockedReason` and mails the lead an escalation. Ask the user to
answer that screen in the named terminal. Never answer it for them. Orca's
permission setting decides each agent's launch flags. Read them from a
worker's terminal before the first dispatch; if they bypass permission
prompts, verify branch protection on the default branch. A worker held at a
permission prompt also needs the user; refuse one only with
`orca orchestration deny`.

1. **Rebuild.** Resolve [repository facts](../SKILL.md#repository-defaults) from
   the trusted default branch and the skill defaults. Read the bound Run with
   `orca orchestration run-current`.
   On verified first use, run `run-create --objective "<repository> lead"`
   and record its ID in the ledger. A replacement lead takes the recorded
   Run over with `run-use --id <runId>` and moves each active worker's and
   reviewer's worktree under its own with
   `orca worktree set --worktree <id> --parent-worktree active`. Apply
   [ledger-gates step 5](workflow/ledger-gates.md) to persisted ledger fields
   first and make per-row reads (`worker-show`, `worker-read`) only for rows
   that stay in view; shared inventory listings still run. Read
   `worker-list --run <runId> --include-remote`, `task-list`, and
   `worker-show` and `worker-read` with `--dispatch <id>`. Read
   `inbox --terminal run:<runId> --limit 50` for mail already handled, and
   `orca worktree list --repo id:<repoId> --json`. Read PR facts from the
   code host with [Shepherd's provider commands](../../shepherd/references/provider-commands.md),
   because Orca shows PR status only in its UI. `worker-list` is paginated
   and its remote coverage varies. If a list or read is incomplete, hold the
   affected row and report what is missing. `unverifiable` liveness is
   unknown, never proof of exit.
2. **Launch.** From the lead's own Orca session, which `new-child` takes as
   the parent, start each worker with
   `orca orchestration worker-start --run <runId> --task-title "<task ID> <summary>"`
   plus `--spec-file <brief> --worktree new-child --name <task-slug>`,
   the selected `--agent`, `--model` and `--effort`, and `--keep-open`. For code
   work, pass `--base-branch origin/<default>` or use the local default with no
   remote. For investigations, pass `--base-branch <recorded SHA>` from
   [admission](workflow/admission.md), using the local default's recorded SHA
   when there is no remote and no revision was requested. For fork PRs, follow
   the [pre-provisioning fetch](workflow/admission.md#admit-work). Hold launch
   if the commit is absent from Orca's launch repository. The worker's worktree
   is grouped under the lead's, and its branch takes the worktree name.
   Record the dispatch, task, terminal and workspace IDs verbatim.
   Never rerun a failed, blocked or `outcome_unknown` start;
   follow the recovery commands it prints. A blocked start is live, so wait
   for the user or `worker-stop` it before retrying with `--retry-of`. On a
   lost reply, search `worker-list` and `task-list` for the task ID. With a
   reported request ID, `request-show --request <id>` says whether it took
   effect, and `--retry-request <id>` replays it without a second start.
   Adopt one verified match and escalate uncertain absence or multiple matches.
   Before editing, the worker [verifies the exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   and runs `orca orchestration ask` with the task ID, path, branch and SHA,
   which ends its turn. The lead verifies the sender's terminal against the
   row and checks the path with Git. On a match it answers with
   `orca orchestration reply --id <message ID>`; otherwise it holds edits.
3. **Message.** A worker hands back with `worker_done` and the handback line,
   which settles its Task and wakes the lead. Verify the sender terminal
   against the row and read details with `worker-read`. Read investigation
   answers and evidence from the `worker_done` handback. For an investigation
   HEAD mismatch, send the blocker handback with `orca orchestration ask` and
   keep the Task held.
   For every send in this binding, apply
   [message delivery](workflow/message-delivery.md) and queue even in steer
   cases because `--delivery immediate` refuses busy workers. Reserve
   `--interrupt` for `<id> stop` and safety holds (`orca orchestration ask`
   and `reply` have no delivery flag and are outside this rule).
   For a stop sent with `--interrupt`, check the receipt and run
   `worker-stop --dispatch <id>` if the message arrived as normal mail.
   Orca rows use the worker path, so no `<id> paths:` hand-back arrives;
   answer a worker's `ask` once with `orca orchestration reply --id <message
   ID>`: `go`, a hold with its reason, or a question.
   Continue or nudge the worker with
   `orca orchestration send --delivery queue --to dispatch:<dispatch ID>`,
   putting the task ID and any occurrence key in the subject. A live worker
   receives it as mail. A finished worker gets a follow-up Task in its
   terminal; record the new task and dispatch IDs. `unverifiable` liveness
   does not authorize sending, and never message an agent with
   `orca terminal send`. A lost or duplicated message resumes the existing row from evidence. Missing activity evidence
   is unknown, never proof of silence. End the lead turn after dispatch.
4. **Review.** Follow the [review workflow](../../lead-task/references/review.md). Start the
   reviewer with a different `--agent` or `--model`, `--worktree new-child`
   and `--base-branch <reviewed SHA>`. Provision a new reviewer and worktree at
   the repaired SHA for each recheck. Tell the reviewer to run checks in its
   own provisioned worktree. Use `orca orchestration ask` for relay requests
   and `orca orchestration reply --id <message ID>` for responses. Receive
   the verdict in `worker_done` and read its record with `worker-read`.
5. **Watch.** Orca offers workers no PR watch, so the worker follows
   [Shepherd's](../../shepherd/SKILL.md) polling procedure and leaves merging
   to the lead.
6. **Merge.** Orca has no CLI merge, and its UI merge control takes no
   reviewed head. After verifying the user's grant and current gates, the
   lead merges directly per [Shepherd's provider commands](../../shepherd/references/provider-commands.md)
   with `--match-head-commit <SHA>`, without `--auto`, and reads back the
   merged state. Hold if `gh` is unavailable.
7. **Schedule.** Scheduled runs start their own agent session, which may
   only inspect, so use them as timers. On authorized setup, inspect
   `orca automations list --json`. Create each missing wake with
   `orca automations create --name <stable name> --trigger weekdays --time <HH:MM>`,
   plus `--timezone <IANA zone> --provider <agent>` and
   `--workspace id:<lead worktree ID> --fresh-session`. Use the configured
   or user-approved times and timezone. Its `--prompt` only runs
   `orca orchestration send --delivery queue --to run:<runId> --subject "wake <stable name>"`.
   Verify `enabled`, `timezone` and `nextRunAt` with `orca automations show`,
   because a disabled automation still reports `nextRunAt`. Record both wake IDs
   and the heartbeat's. Create the optional
   [heartbeat](workflow/board.md#run-a-heartbeat) the same way only if
   `orca automations create --help` offers an hourly interval for every day;
   otherwise report the gap and use the weekday wakes. It runs hourly, ends after one line when no ledger row is active, answers unanswered hand-backs, nudges rows idle 2 hours, fills free slots, reads only rows in the ledger-gates step 5 view, and merges only under a verified standing merge grant (details in board.md). Then
   `orca automations run <id>` once for each wake and confirm the wake mail in
   `inbox --terminal run:<runId>`. A run's status is not evidence: Orca can
   record `dispatch_failed` for a run whose agent waited at a first-run
   screen and sent the mail later. Until a wake arrives, use manual
   reconciliation. Handle each occurrence key once, because one occurrence
   can wake the lead more than once.
   On each wake, take the automation ID and the run's `scheduledFor` from
   `orca automations runs --id <id> --json` as the occurrence key. Include
   it in a nudge, and read the worker's output for it before advancing the
   counter. If the occurrence or delivery cannot be identified, defer the
   nudge and escalation. On lead replacement,
   `orca automations edit <id> --disabled` for every automation for this lead,
   including the heartbeat, and verify `enabled` before
   creating replacements. Post the [scheduled wake report](../SKILL.md) in
   the lead thread.
8. **Retire.** On verified merge, run `orca orchestration worker-release`
   for the worker's and reviewer's latest dispatches. This closes their
   terminals and keeps transcripts. Then run
   `orca worktree rm --worktree id:<repoId>::<path> --delete-branch --json`
   without `--force` for both worktrees. Orca deletes only a branch it can
   prove merged and keeps the rest. Verify the path, Git worktree
   registration and branch separately, and record anything retained as
   pending cleanup. Removing the lead's own worktree leaves its children's
   worktrees and branches in place. On abandonment, run `worker-stop` with
   `--dispatch <id>` and keep the worktree and branch. On `stop_unknown`,
   inspect `worker-show` and hold.
   After a completed investigation, release the investigator's dispatch, then
   remove only its eligible scratch worktree using the same command and readback.
   Keep a shared checkout in place. Record pending cleanup for an ineligible
   scratch checkout or if release or removal fails.

Before real tasks, run the [disposable pre-trial checks](pre-trial-checks.md)
with these commands, and record outcomes for the installed `orca --version`.
