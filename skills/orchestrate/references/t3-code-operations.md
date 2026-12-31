# T3 Code operations

## Launch

Use `t3_thread_launch` for visible task threads:
- **Title:** `<role emoji> <task ID> | <summary>` (🧭 task lead, 🔨 worker, 🔍
  reviewer with summary `Review r<n> @ <7-char SHA>`, 🔬 investigation/triage;
  human summary ≤~40 chars, shared by lead and worker, never renamed; same
  format in `delegate_task.title`).
- **Workspace & mode:** `workspaceStrategy.type: worktree` with verified remote
  default branch and `startFromOrigin: true` for default-branch code work (or
  the recorded ref/SHA with `startFromOrigin: false` for investigations, local
  refs, fetched fork PR heads, or repos without a remote). Launch every task lead, worker, and reviewer in the **bot thread's
  runtime mode** (T3 blocks cross-mode `t3_thread_send`; carry that mode in the
  task-lead brief). Pass `modelSelection`, stable `clientRequestId`, and
  `notifyOnCompletion: true` on workers launched by a task lead. Apply
  [usage-limit reroute](../../lead-task/references/task-contract.md#reroute-a-usage-limit)
  on quota/rate failures.
- **Task lead provisioning:** persist row path, authority pointer, and launch
  key first; launch idle (no message) at the verified target/default branch
  SHA; record link/ID; verify checkout and base; start via Message with the
  [lead-task brief](../../lead-task/SKILL.md#brief-and-hand-backs) (naming
  `$lead-task` in Codex briefs) using a stable `clientRequestId`.
- **Grouping:** group each task's threads via `t3_thread_group` into one group
  named `<task ID> | <summary>` with no emoji (`ungroup` first if T3
  auto-grouped with launcher; keep bot thread out; display-only).
- **Worker check-in:** before editing, worker reports `t3_worktree_status` path,
  branch, and [exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
  to owner via `t3_thread_send` and waits; owner verifies sender, effective
  model, `t3_worktree_list`, and Git SHA before resuming edits. On lost launch
  reply, search thread/worktree inventories before replaying the same key.

## Message

Apply [message delivery](workflow/message-delivery.md) with `t3_thread_send`
and explicit `mode`: `"restart"` for stop/safety hold, `"steer"` for steer,
`"queue"` otherwise (never `"auto"`). Apply [chat output](workflow/chat-output.md).
Answer every `<id> paths:` once (`<id> go: <refined files>`, the override list
on a [mismatch](workflow/ledger-gates.md#match-overrides), hold with reason, or
question), and send the `go` once an overlap hold clears. Workers
and leads send hand-backs with task ID via `t3_thread_send` and ask user
questions in their own thread; end the owner turn after dispatch.

## Review

Follow [review checks](../../lead-task/references/review.md). Call
`orchestrator_capabilities` without `search` and pick a reviewer per
[cross-provider model choice](../../delegation/references/subagent-selection.md#cross-provider-model-choice)
(prefer another provider; fall back to worker's provider on refusal/failure
and record why).
- **Visible reviewer (`t3_thread_launch`):** titled per [Launch](#launch),
  `workspaceStrategy.type: worktree`, `baseRef: <reviewed SHA>`,
  `startFromOrigin: false`, `notifyOnCompletion: true`, own read-only checkout.
- **Delegated reviewer (`delegate_task`):** fresh per round in the bot's
  runtime mode, read-only access to the worker's checkout; wait via
  `t3_thread_wait`.
Read the verdict once from the reviewer's thread via `t3_thread_read` after
its run finishes (even if no notification arrived; notification alone is not
the verdict; never re-poll).

## Watch

Workers use [Shepherd's native PR watch](../../shepherd/references/provider-commands.md#other-hosts-with-native-pr-watches)
(`watch_pull_request` with `until: merged`) and end the turn. Before parking,
call `unwatch_pull_request` for every task-owned thread/PR, verify
`watching: false`, and restore only after readmission.

## Merge

Apply the bot's merge and
[closing-set](workflow/named-issue.md#verify-closing-references-and-merge) gates.
For eligible GitHub PRs, call `pull_request_merge` with repo, number,
`expectedHeadSha`, `auto: false`, and `stack: false` (or the host binding if it
enforces head SHA and policy; hold otherwise). Read back merged state.

## Schedule

- **Wakes & heartbeat:** on authorized setup, inspect `list_scheduled_tasks`
  and create missing wakes via `schedule_task` (`bindToCurrentThread: true`,
  `freshSession: true`, configured time/timezone), deleting out-of-set wakes
  bound to this thread. Create the optional hourly
  [heartbeat](workflow/board.md#run-a-heartbeat) (`{type: "interval", everyMs: 3600000}`);
  pause/resume via `schedule_task` `{scheduledTaskId, enabled}` and verify.
- **Webhook intake (GitHub):** generate a secret outside the repo (mode 0600,
  deleted after setup; never in ledger/chat/commits); create one webhook
  schedule (`bindToCurrentThread: true`, `freshSession: true`, `issues` /
  `labeled` / `<ready-for-agent>` filter, `X-Hub-Signature-256`, dedupe on
  `headers.x-github-delivery`, prompt invoking skill with `issue={{body.issue.number}} delivery={{headers.x-github-delivery}}`);
  point or repoint one GitHub repo hook (`gh api repos/<owner>/<repo>/hooks`)
  to `webhookUrl` with secret; verify ping/2xx delivery and delete old webhook
  schedules bound to this thread.
- **One-line prompts:** every schedule prompt is one line invoking the skill
  with no restated rules (e.g., `Scheduled orchestrate run for $chrisbanes-skills:orchestrate`).
  Call `list_scheduled_tasks` with `scheduledTaskId` to read `prompt` (unfiltered
  lists omit it). Replace stale prompts only on authorized setup, takeover/
  restart, or verified user yes; else follow
  [Check schedule prompts](workflow/board.md#check-schedule-prompts).
- On takeover (except `restart`, which moves heartbeat + webhook too), leave
  interval/webhook schedules for the user to delete/recreate. Check default
  branch via `gh` per [the check](workflow/board.md#check-the-default-branch).

## Retire

1. Unwatch PRs (`unwatch_pull_request`, verify `watching: false`) on verified
   merge. Wait for a finishing lead's turn to end (`t3_thread_wait` /
   `t3_thread_read`—never interrupt to settle).
2. **Back up before every settle** (settling may delete the worktree): check
   for any needed ignored reports, plans, or prototypes outside `.scratch/` and
   pass each via `--path <rel>` to
   `python3 <orchestrate dir>/scripts/checkout_backup.py backup --repo <checkout> --dest <ledger dir>/artifacts/<task ID>/<thread ID> [--path <rel> ...]`
   (omit `<task ID>/` for an orchestrator lead) and record checkout, HEAD,
   copied paths, and patch paths in the row/task state.
3. Settle reviewer rounds once their verdict is recorded (unless `shared` with
   the worker checkout, settled at task retire), worker/investigator threads,
   and task-lead threads via `t3_thread_organize` (`action: settle`) and verify
   readback. Apply
   [reviewer-checkout rule](../../lead-task/references/review.md#retire-reviewer-checkouts)
   and verify worktree removal + Git worktree registration separately (record
   pending cleanup if anything remains). On abandonment keep the branch and
   back up before settling.

## Coordinate

Used only by [coordinator](workflow/coordinator.md):
- Lookup: `t3_project_list`, `t3_project_read`, paginated `t3_thread_list`
  (`titleContains: "Orchestrator"` per project; `allProjects: true`,
  `titleContains: "Coordinator"` for coordinators).
- Read leads: paginated `t3_thread_read` (`beforePosition`, `itemId`/`textOffset`,
  `pendingRequestCount`).
- Send: `t3_thread_send` with `mode: "queue"`.
- Schedule: `list_scheduled_tasks` / `schedule_task` / `delete_scheduled_task`
  with `title: "Orchestrate coordinator refresh"`, `everyMs: 3600000`,
  `bindToCurrentThread: true`, `freshSession: true`, prompt
  `Scheduled orchestrate coordinator refresh for $chrisbanes-skills:orchestrate`.
- Rename: `t3_thread_update` (`🗂️ Coordinator` / `⏹️ Coordinator`).
