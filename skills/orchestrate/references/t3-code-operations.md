# T3 Code operations

## Launch

Use `t3_thread_launch` for a user-authorized, independently visible task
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
Give every worker that a task lead launches the runtime's completion signal,
so the lead wakes when the worker's run ends or fails. That
signal is `notifyOnCompletion: true` on the worker's `t3_thread_launch`; it is
best-effort and fires once, when the first run ends, not for later runs.
When a usage limit fails a worker's or reviewer's launch or first run, follow
[Reroute a usage limit](../../lead-task/references/task-contract.md#reroute-a-usage-limit).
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

## Message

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

## Review

Follow the [review workflow](../../lead-task/references/review.md). Use
`t3_thread_send` for owner-started review requests and responses. Before
choosing a reviewer on either path below, call `orchestrator_capabilities`
without `search`, then choose per
[cross-provider model choice](../../delegation/references/subagent-selection.md#cross-provider-model-choice):
prefer a provider other than the worker's. If that launch is refused or fails,
fall back to the worker's provider per that step and record the reason. A task
lead can launch a visible top-level reviewer using `t3_thread_launch`, titled per [Launch](#launch), with
the chosen `modelSelection`, `workspaceStrategy.type: worktree`, `baseRef` set to the exact reviewed SHA
and `startFromOrigin: false`. Verify the SHA is available in the launch
repository or hold review. Give the reviewer its own provisioned checkout
for read-only checks. With T3 delegation,
use a fresh `delegate_task` for
each review round, launched with the runtime mode required by [Launch](#launch). Pass the worker's
candidate worktree path for read-only checks. Retain the returned task and
thread handles, follow the result's continuation and read the review
record with `t3_thread_read`. Set `notifyOnCompletion: true` on every reviewer
launched with `t3_thread_launch`, and call `t3_thread_wait` on a `delegate_task`
reviewer's run. When a run ends with no owner notification, read the verdict
with `t3_thread_read` from the reviewer's thread rather than waiting. When a
reviewer's notification arrives, read its record once for the verdict, after
its run has ended (`t3_thread_wait` or an idle thread), and do not poll it
again; the notification alone is not the verdict.

## Watch

The worker follows [Shepherd’s native PR watch procedure](../../shepherd/references/provider-commands.md#other-hosts-with-native-pr-watches)
for CI and feedback. When a PR opens, its owner attaches
`watch_pull_request` with `until: merged` and ends the turn, and the bot
never asks the user to ping it. If watching is unavailable for active
work, the next owner wake reads the PR and routes feedback to the existing
worker. Before parking, the task lead uses `unwatch_pull_request` for each
exact task-owned thread and PR that could restart a writer. Verify
`watching: false` for each and record which watches were active. The bot
reads the host for recovery signals while parked. Restore those watches
only after verified readmission. Leave merging to the bot.

## Merge

Apply the bot's merge gate, including the
[closing-set gate](workflow/named-issue.md#verify-closing-references-and-merge)
for a named issue. For an eligible GitHub PR, call `pull_request_merge`
with the repository, number, `expectedHeadSha`, `auto: false` and
`stack: false` when it can honor the verified merge policy. Otherwise use
the selected host binding only if it enforces the reviewed head condition
and the policy. Hold when either cannot be enforced. Read back the merged
state. A queued merge stays pending.

## Schedule

The bot inspects `list_scheduled_tasks` on authorized setup, then uses `schedule_task`
for each missing configured wake time with `bindToCurrentThread: true` and
`freshSession: true`. Match existing schedules bound to this thread to the configured wakes by wake time and timezone, verify the wake
set, effective timezone and next runs against the configured or user-approved
schedule, and retain every wake ID. On the same authorization, delete each wake bound to this thread whose time or timezone falls outside the configured set with
`delete_scheduled_task`, leaving the heartbeat and webhook schedules alone,
then verify with `list_scheduled_tasks` that, besides the heartbeat and webhook schedules, exactly the configured wake set remains enabled; on a mismatch, stop and report. On the same authorization, create the optional
[heartbeat](workflow/board.md#run-a-heartbeat) the same way, bound to this lead: `schedule: {type: "interval", everyMs: 3600000}`,
`bindToCurrentThread: true`, `freshSession: true`; retain its ID. Pause the
retained heartbeat with `schedule_task` `{scheduledTaskId, enabled: false}`
and resume it with `enabled: true`, per the
[heartbeat pause](workflow/board.md#run-a-heartbeat), and check `enabled` in
the response.

**Webhook intake.** With a GitHub issue tracker and the user's authorization,
first read `list_scheduled_tasks` and `gh api repos/<owner>/<repo>/hooks`.
Leave hooks the ledger does not retain alone. Setup always creates a
replacement, because only creation returns a schedule's URL. After step 4
succeeds, delete every other webhook schedule bound to this thread.

1. Generate a secret into a mode-0600 file outside the repository (or use
   `request_secret`); delete the file after step 3. Never write the secret to
   the ledger, chat or a commit.
2. Create one webhook schedule with `bindToCurrentThread: true` (an unbound
   one makes its own thread and worktree), `freshSession: true` and
   `schedule: {type: "webhook", filters: [{path: "headers.x-github-event", op: "equals", value: "issues"}, {path: "body.action", op: "equals", value: "labeled"}, {path: "body.label.name", op: "equals", value: "<ready-for-agent label>"}], dedupe: {replayKey: "{{headers.x-github-delivery}}"}, signature: {header: "X-Hub-Signature-256", encoding: "hex", prefix: "sha256=", secret}}`.
   Its prompt invokes the skill and adds only `issue={{body.issue.number}}
   delivery={{headers.x-github-delivery}}`, which T3 wraps as untrusted data.
3. Point the hook at the returned `webhookUrl` with the secret. **Repoint** a
   ledger-retained hook that still exists with
   `gh api repos/<owner>/<repo>/hooks/<id>/config -X PATCH` (`url`, `secret`)
   and `gh api repos/<owner>/<repo>/hooks/<id>/pings -X POST`; otherwise
   create one with `gh api repos/<owner>/<repo>/hooks -X POST`
   (`events: ["issues"]`, `content_type: json`). `repo` scope suffices.
4. Read back one hook at that URL and a 2xx `ping` in
   `gh api repos/<owner>/<repo>/hooks/<id>/deliveries` (if a repoint's ping is
   refused for scope, confirm the next delivery instead), and retain the
   schedule and hook IDs. The relay answers 202 to filtered events, so confirm
   runs in this thread, not the delivery log.

With webhook intake in place, propose one daily wake for the digest and missed
events.

Every schedule's prompt is one line that invokes the skill and repeats none of its rules (for example `Scheduled orchestrate run for $chrisbanes-skills:orchestrate`, plus only the documented `issue=`/`delivery=` selectors for a webhook), so each run follows the current skill. A schedule created by setup, restart or take-over always gets this one-line prompt, never an old schedule's prompt text. To read a schedule's prompt, call `list_scheduled_tasks` with its `scheduledTaskId`: the unfiltered list omits `prompt`, so never pass a prompt check from an unfiltered listing. On a setup run the user authorized now, or after the user's verified yes to replacing a stale schedule, replace a matching wake or heartbeat whose prompt is not in that form by creating it again with that prompt, deleting the old one with `delete_scheduled_task` and retaining the new ID, replace a stale webhook schedule through **Webhook intake** steps 1 to 4 (repointing the retained hook before deleting the old webhook schedule), and leave a matching schedule already in that form alone; on any other run, follow [Check schedule prompts](workflow/board.md#check-schedule-prompts). Combine the
schedule ID and scheduled
instant (a webhook run's delivery ID) for an occurrence
key stable across retries. Include it in a nudge to the task lead or
worker-path worker. Read that recipient's thread for the key before
advancing the counter. If the occurrence or delivery cannot
be identified, defer the nudge and escalation. If scheduling or timezone verification is unavailable, report the
gap and use manual reconciliation. On lead replacement, follow the
[take-over procedure](workflow/takeover.md). Take-over steps 2 and 4 leave out interval and webhook schedules (those with no configured wake times). The take-over report tells the user an old heartbeat or webhook schedule and its repository hook may still exist, asks them to delete them and asks whether to set up new ones; schedule nothing yourself. A `restart` is the exception: take-over steps 2 and 4 include the heartbeat and the webhook. The webhook moves through **Webhook intake** steps 1 to 4 with a new secret, repointing the retained hook, then the old webhook schedule is deleted. The heartbeat moves with the wakes, recreated here with `schedule_task` using the one-line prompt above, then apply the [heartbeat pause](workflow/board.md#run-a-heartbeat) so with no active row it reads back disabled, and delete the old one with `delete_scheduled_task`, leaving exactly one, bound to the new thread. If exclusive access cannot be guaranteed,
disable scheduled mutation and reconcile under one confirmed lead.
Apply [wake ordering](workflow/board.md#run-a-wake) before Launch and post
the [scheduled wake report](../SKILL.md) in the bound lead thread. On GitHub read the default-branch head's checks with `gh` per [the check](workflow/board.md#check-the-default-branch); other hosts follow that section. `pull_request_read` and `ci_logs` are PR-scoped and cannot read it.

## Retire

On verified merge, the owner calls `unwatch_pull_request` for the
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
Settle completed threads with `t3_thread_organize` and confirm readback.
Settle behaviour depends on the user's T3 configuration: assume settling may
remove the thread's checkout and untracked files. Never change that
configuration or skip settling to protect a worktree. Before every settle
(worker, reviewer, investigator, task lead or orchestrator lead), the settling
owner copies the checkout's untracked or ignored plan and scratch files
(planning drafts such as `.scratch/to-plan/`, which Git ignores, investigation
reports, prototypes) to `<ledger directory>/artifacts/<task ID>/<thread ID>/`
(`<ledger directory>/artifacts/<thread ID>/` for an orchestrator lead, which
has no task ID), keeping checkout-relative paths inside it and outside every
checkout, so copies from the worker, reviewers and lead cannot overwrite each
other. It also saves uncommitted tracked changes there as a `git diff HEAD
--binary` patch and the index as a `git diff --cached --binary` patch,
skipping an empty patch. It records in the row (bot), the restart's
`lead_history` entry (bot, settling an old orchestrator lead) or task state
(task lead) the source thread, its checkout path and HEAD SHA, the copied
paths and any patch paths. A checkout with no untracked or ignored work and
no uncommitted tracked changes needs no copy.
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

## Coordinate

Used only by the [coordinator](workflow/coordinator.md).

- **Project and thread lookup.** Use `t3_project_list` and `t3_project_read` to
  match repository names to T3 projects. Use `t3_thread_list` (archived
  excluded, following `nextCursor` across all pages) with `projectId` and
  `titleContains: "Orchestrator"` to find repository leads, and with
  `allProjects: true` and `titleContains: "Coordinator"` to find candidate
  coordinators.
- **Read leads.** Use `t3_thread_read` with pagination (`limit`,
  `beforePosition` set to the previous result's `earlierPosition`, and
  `itemId` with `textOffset` for truncated items) and inspect
  `pendingRequestCount`.
- **Route requests.** Use `t3_thread_send` with `mode: "queue"`.
- **Hourly refresh schedule.** Find schedules with `list_scheduled_tasks`,
  matching by `boundThreadId` and `title: "Orchestrate coordinator refresh"`;
  disabled tasks carry `enabled: false`. Create with `schedule_task` using
  `title: "Orchestrate coordinator refresh"`,
  `schedule: {type: "interval", everyMs: 3600000}`,
  `bindToCurrentThread: true`, `freshSession: true`, and the one-line prompt
  `Scheduled orchestrate coordinator refresh for $chrisbanes-skills:orchestrate`.
  Pause or resume with `schedule_task` `{scheduledTaskId, enabled}` and verify
  `enabled` in the response. Delete with `delete_scheduled_task`.
- **Rename.** Use `t3_thread_update` to set `🗂️ Coordinator` on start and
  `⏹️ Coordinator` on stop.
