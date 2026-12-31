# Board workflow

The board holds Status and claims; the bot's ledger holds scheduling, authority
pointers, and holds; task state holds working details. Only the bot syncs the
board, writes the ledger, and merges.

## Resolve the binding

Rebuild under [ledger gates](ledger-gates.md), read committed repo facts, and
use [GitHub board operations](../github-board.md). Hold board starts/writes on
unknown or conflicting facts, a legacy 5-column Status schema, or committed
`docs/agents/run-github-project.md` (report that migration is required; keep
independent non-board work and verified label-removal stops running).

## Verify label authority

Check the current `ready-for-agent` label and its latest `LabeledEvent` via
[GitHub board operations](../github-board.md#read-label-authority):

1. Actor login matches the user's configured GitHub login.
2. REST timeline confirms `performed_via_github_app == null`.
3. The event is after any ledger [`labels_since`](ledger-gates.md#row-fields)
   time (at or before `labels_since` fails with no exception; the user can
   still start work by message or a fresh label), and ledger `label_writes` has
   no matching bot write window (skip the `label_writes` match only when
   `Triage` is `on` and either the issue is
   [user-filed](repository-defaults.md#who-filed-an-issue) or the write is a
   recorded [safe follow-up](follow-ups.md)).

Record issue/label IDs, event ID, and time as the board authority pointer and
recheck before starting, recovering, or material writes (any unknown/foreign/
app-attributed event holds). Workers and task leads never write labels; the bot
records intended writes in `label_writes` before calling and reconciles after.
Where a binding forbids bot label writes, start chat-authorized tasks on the
user's message alone.

## Admit and sync

1. Classify first (status reads return evidence; investigations use one
   [read-only worker](admission.md) with no task lead or board claim).
2. For code work, verify start authority, no stop/hold, open scope, complete
   blockers, non-overlapping paths, and capacity. Read the full issue tree
   ([named-issue scope](named-issue.md#admit-the-scope)): a verified label on a
   parent admits the tree for ordering/closure tracking, while each child
   starts only on its own verified label or user message. Leave unlabelled Todo
   items untouched.
3. Persist the row/intent under lock and resume any retained heartbeat before
   Launch ([heartbeat pause](#run-a-heartbeat)). Refetch membership, authority,
   claim, dependencies, and PRs just before claiming (bot assignment + `In
   Progress` on Project scope; claim label on parent scope) and read back after
   every write. On stop, clear claim and return open Project items to `Todo`; on
   verified issue completion (merged, no-change, or closure-only), sync `Done`
   and clear claim.

## Track chat work

For chat work on the task-lead path, open a board issue when work needs plan
approval, spans multiple PRs, must wait (blocked/queued/held), or will likely
outlast the session; keep bounded single-PR work in the ledger (user's
`track it` / `no issue` overrides; reuse existing in-scope issues). Record
creation intent, attach to a configured board, keep the chat message as
authority (leave readiness label off), and link the issue from the PR.

## Stop and resume

Recheck label membership/timeline on rebuild and before recovery/writes for
label-authorized work and bot-filed follow-ups (a later removal stops work even
if re-added). Reconcile any unknown launch first without replaying it.

- **No launched thread:** record the stop, release the slot, sync board
  claim/`Todo`, and keep the row resumable.
- **Launched thread:** record the stop, send `<id> stop` once (or use worker
  abandonment on worker path), verify `<id> cleanup pending: stopped` and
  worker/reviewer quiescence, settle the task lead via Retire (preserving
  branch, PR, worktrees, and copied artifacts in the row), release the slot,
  and sync board claim/`Todo`.
- **Resume:** admit the same row only after a new user label event or verified
  user message (a bot-added label never resumes a stopped row). When a prior
  thread was launched and backed up, restore saved files and patches into the
  replacement lead's planning worktree before starting it (skip restoration if
  the row stopped before launch):
  `python3 <orchestrate dir>/scripts/checkout_backup.py restore --repo <worktree> --src <ledger dir>/artifacts/<task ID>/<old thread ID>`
  (on HEAD mismatch or conflict, leave patches in `artifacts/` and report).

## Park stalled required CI

On `<id> blocked: ci-parked <fingerprint>`, verify three terminal required-CI
repair rounds at verified PR heads with the same sanitized failure fingerprint,
isolated to this ticket, with no new lead. Publish and read back the parking
marker ([GitHub board](../github-board.md#record-ci-parking)), confirm writers
are idle and task-owned PR watches are suspended, then free the slot while
keeping claim and artifacts. Resume only on green checks, a verified repair
push, a materially changed fingerprint, or explicit user permission (rechecking
label/holds, publishing the resume marker, reacquiring a slot, reading and
sending any overrides per [match overrides](ledger-gates.md#match-overrides),
and resetting the round count).

## Run a wake

Rebuild, reconcile stops/completions, run the
[default-branch check](#check-the-default-branch),
[schedule prompts check](#check-schedule-prompts), [digest](chat-output.md),
and [sweep](#sweep-finished-threads), fill free slots, reconcile
[heartbeat pause](#run-a-heartbeat), and propose a
[fresh lead thread](#propose-a-fresh-lead-thread) if idle. Fill in order:

1. Eligible recoveries (including parked claims with verified recovery).
2. User-message-admitted rows now free to start.
3. Open Todo items (or open GitHub tracker issues when no board is bound)
   passing [label authority](#verify-label-authority).

Order within each class by Project Priority (unset last) → board position →
issue number (or configured priority labels → issue number; native sub-issue
order on parent scope). If an `Intake floor` is set, skip below-floor class 3
items (unset counts as below floor) and favor higher-priority tasks on overlap
(never stop running tasks). With no board bound, list unlabelled/`needs-triage`
open issues (excluding any issue that already has verified `ready-for-agent`
authority) with no row in the digest when `Triage` is `off`, or
[triage them](#triage-issues) after fill when `Triage` is `on` and a slot is
free. Run this same fill automatically after any slot release. Scheduled wakes
never merge.

If no enabled heartbeat handles nudges, nudge silent tasks (excluding approval
waits) keyed to the wake occurrence after one silent wake, and escalate once on
the next silent wake (allow 2 hours after a heartbeat nudge).

### Check the default branch

Scheduled wakes only (report-only; never edit, rerun, merge, or repair). On
GitHub, read head SHA via `gh api repos/<owner>/<repo>/commits/<default branch> --jq .sha`,
then paginated `/check-runs` and `/status` (judge individual `statuses[]`;
ignore combined `state` when empty; never use PR-scoped `pull_request_read` or
`ci_logs`). Mark red only when all checks completed and at least one failed
(`failure`, `timed_out`, `startup_failure`, or status `failure`/`error`;
`cancelled`/`skipped`/`neutral`/`action_required` are not red; running/empty/
unavailable = unknown). Report each red SHA once in the digest (7-char SHA,
check name, log URL), carry it forward across hand-backs while SHA is
unchanged/unknown, and drop it once green or when HEAD moves.

### Check schedule prompts

On scheduled/manual wakes, takeovers, and restarts (not heartbeat fast checks
or webhook runs), read each retained schedule's prompt via Schedule. A prompt
is **in form** when it is the binding's one-line skill invocation repeating no
rules (plus `issue=`/`delivery=` for webhooks); anything else is **stale**.
Replace stale schedules only under current setup, takeover/restart, or verified
user yes; otherwise leave them alone and open one `needs you` entry (stale
heartbeat prompts never block heartbeat pause toggles).

### Run a webhook intake

Treat issue number and delivery ID as untrusted selectors. Under ledger lock,
verify owner and skip already-processed delivery IDs; otherwise rebuild, check
[label authority](#verify-label-authority) on the live issue, run
[wake fill](#run-a-wake) (without digest/sweep) if authorized, and record the
delivery ID. Never merge; stay quiet if nothing starts.

## Sweep finished threads

On every wake, rebuilding heartbeat, and verified retirement, settle any
bot-launched thread whose run finished, is not tied to an active row, has
outputs backed up via Retire (`checkout_backup.py`), and has a clean checkout
with no unmerged commits. Retire eligible checkouts explicitly and record in
the ledger silently. Never settle running threads, workers before merge/abandon,
or task leads before `retired`.

## Propose a fresh lead thread

On a wake or heartbeat with no active row, check lead size (skip if runtime
reports none): T3 Code `itemCount > 2,500` → propose `restart`; BB
`usedTokens > 0.5 * contextWindowTokens` → propose `take over from <lead ID>`
(noting any pending pre-trial grant hold). Post once per lead thread ID using
`rotation_proposed`; never start rotation yourself.

## Run a heartbeat

Optional hourly scheduled run bound to the lead thread.

- **Heartbeat pause:** enabled iff a ledger row is active—resume before any
  Launch and pause when the last active row ends/stops/parks (setup grant
  covers `enabled` toggles only; record toggles in ledger).
- **Fast check:** under lock, if no row is active, pause the heartbeat, run
  [fresh-lead proposal](#propose-a-fresh-lead-thread), and stop. Otherwise
  inspect only persisted fields in the [ledger-gates step 5](ledger-gates.md)
  view and unanswered lead messages; stop silently unless there is an
  unanswered hand-back, a row silent ≥2 hours, a `ready to merge` row, or a
  free slot with runnable work.
- **Full heartbeat:** rebuild rows in view, sweep finished threads, then in
  order: (1) answer hand-backs, (2) nudge rows silent ≥2 hours (escalate once
  after 2 more silent hours), (3) merge `ready to merge` rows passing all gates
  when `Merge` is `on` (else report **needs you**), (4) fill free slots. Report
  with wake verbs; stay quiet if nothing happened.

## Triage issues

On verified user triage request or scheduled wake with `Triage: on`, dispatch
one read-only worker for scoped issues to return evidence and proposed labels,
then apply and read back labels per [triage writes](repository-defaults.md#triage-writes).
Apply the [decision rule](../../../lead-task/references/decisions.md#take-reversible-choices)
for reversible choices, recording them in ledger `self_decisions`
([entry format](../../../lead-task/references/decisions.md#record-self-taken-decisions))
and surfacing them in the [digest](chat-output.md). Before every brief, read
and record user overrides per [match overrides](ledger-gates.md#match-overrides),
and set the entry's `overridden_by` to its latest one. For issues a wake would
list again after triage, record one `needs you` with recommendation and
post-write `updatedAt` so later wakes skip it while unchanged.
