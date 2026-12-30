# BB operations

## Launch

Write the brief to a file and spawn with `bb thread spawn`:
- **Flags:** `--project <id>`, `--title "<role emoji> <task ID> <launch key> | <summary>"`
  (emoji/summary per [T3 Code Launch](t3-code-operations.md#launch)),
  `--prompt-file <brief>`, `--provider`, `--model`, `--reasoning-level`,
  `--machine <machine ID>`, `--new-environment worktree`,
  `--parent-thread <lead ID>`, `--visibility visible`.
  Use `--base-branch origin/<default>` for code work (local default with no
  remote; `<recorded SHA>` for investigations; pre-fetched PR ref for forks).
  Never pass `--lifecycle-owner-thread`.
- **Completion notifications:** pass `--parent-notifications auto` for workers
  launched by a task lead (and reviewers started by their parent); pass `stuck`
  for all other spawns. Apply
  [usage-limit reroute](../../lead-task/references/task-contract.md#reroute-a-usage-limit)
  on quota/rate failures.
- **Effort verification:** before each spawn, run
  `bb provider models <provider> --machine <machine ID> --project <id> --selected-model <model> --json`
  and pass the same `--machine`; record the applied effort in ledger/task state
  (the level if in `supportedReasoningEfforts`, `provider default` if absent,
  `unverified` if unlisted/failed).
- **Idempotency:** BB lacks an idempotency key, so persist `<launch key>` first
  and put it in title and brief line 1. On a lost reply, paginate
  `bb thread list --parent-thread <lead> --include-archived --include-hidden --json`
  and `bb thread search "<launch key>" --json` (requiring `totalCapped: false`);
  adopt any matching existing thread instead of spawning again.
- **Check-in & task leads:** workers report `$BB_ENVIRONMENT_ID`, path, branch,
  and [exact base SHA](../../implement-with-subagents/references/checkout-lifecycle.md#create)
  via `bb thread tell <lead> --message-file - --mode queue` and wait; lead
  verifies `executionOptions.model` (`bb thread show --json`),
  `bb environment show`, and Git SHA before resuming. Spawn task leads with a
  check-in prompt at `origin/<default>`, verify checkout/base, then send the
  [lead-task brief](../../lead-task/SKILL.md#brief-and-hand-backs) via
  `bb thread tell` (`$lead-task` in Codex briefs).

## Message

Apply [message delivery](workflow/message-delivery.md) with
`bb thread tell <id> --message-file - --mode queue` and
[chat output](workflow/chat-output.md). On lead replacement, reparent active
task leads (and active worker-path workers/reviewers) via
`bb thread update <id> --parent-thread <new lead>` (`restart` is T3 Code only).

## Review

Follow [review checks](../../lead-task/references/review.md). Spawn a fresh
reviewer thread titled per [Launch](#launch) with summary
`Review r<n> @ <7-char SHA>`, `--new-environment worktree --base-branch <reviewed SHA>`,
`--parent-notifications auto` when started by its parent (else `stuck`), and
its own `--provider`/`--model`/`--reasoning-level`. Read the verdict once via
`bb thread output <id>` after the reviewer's thread is idle (notification alone
is not the verdict; never re-poll).

## Watch

Workers poll via [Shepherd](../../shepherd/SKILL.md) using queued self-timers:
`bb thread tell "$BB_THREAD_ID" --send-at <interval> --mode queue` (only
workers set timers; timers never answer decisions). Before stopping, parking,
or retiring a worker, list `bb thread queue list <id> --json`, delete pending
timers with `bb thread queue delete <id> <message-id>`, and reread to confirm.

## Merge

Never gate or merge with `bb pull-request` (no head-SHA check; stale offline).
After merge gates pass, merge via
[Shepherd's provider commands](../../shepherd/references/provider-commands.md)
with `--match-head-commit <SHA>` (no `--auto`) and read back merged state.

## Schedule

Every `bb automation` command requires `--project <id>`. On authorized setup,
list `bb automation list --target-thread <lead ID> --json`, create missing
configured wakes (`bb automation create --cron "<m> <h> * * <days>" --timezone <tz> --target-thread <lead ID>`),
pause out-of-set wakes (`bb automation pause`), and create/toggle the optional
hourly [heartbeat](workflow/board.md#run-a-heartbeat) (`--cron "0 * * * *"`;
`bb automation pause`/`resume`, verify via `bb automation show`). Use one-line
skill-invocation prompts (never restated rules; follow
[Check schedule prompts](workflow/board.md#check-schedule-prompts)). Use
`automation ID + scheduledFor` (`bb automation runs`) as the nudge occurrence
key. On lead replacement, pause old automations before creating replacements.

## Retire

Remove worker timers per [Watch](#watch) first. On verified merge, archive
worker and reviewer threads with `bb thread archive <id>` (archive earlier
reviewer rounds only once replaced; archive the rest at retire), verify
`thread.archivedAt`, and check `bb environment show <id>` (`destroyed` after
5-minute teardown; `unarchive` + `restore-environment` recovers if mistaken).
On abandonment or `<id> cleanup pending: stopped`, back up checkout artifacts
first via `checkout_backup.py backup` (per
[T3 Code Retire](t3-code-operations.md#retire)), then run `bb thread stop <id>`
(never `archive`, which deletes the checkout and children). Before archiving a
task lead after `<id> retired`, verify every child in
`bb thread list --parent-thread <task lead> --include-archived --include-hidden --json`
is archived and `destroyed`.
Export (`bb thread export`) before any authorized delete.
