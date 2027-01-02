# Task-lead brief and hand-backs

## Brief fields

Require these fields before starting:

- Task ID, canonical repo, verified default branch/base SHA, runtime (T3 Code
  or BB), project/environment, bot thread handle (and bot runtime mode on T3
  Code), read-only ledger path, and task state-file path.
- `Authority: <thread ID> message <messageId>` (the bot thread or a CTO thread)
  + verbatim request/source (chat/named-issue), or `Authority: <issue URL>
  LabeledEvent <event ID> at <time>` + issue/label IDs and admitted scope (board
  intake).
- Bounded outcome, acceptance/checks, coarse expected files, plan path or
  `plan when material`, any triage choice from ledger `self_decisions`, every
  user override recorded on the row (`<thread ID> message <messageId>`), any
  forwarded CTO answer not yet used or refused, and rejected approaches on
  redispatch.
- For named issues: tracker/host identities, dependencies/holds, target branch
  and exact base SHA, and any approved plan pointer. For closure-only work:
  exact issue and integrated checks with empty implementation scope (no worker
  or candidate reviewer).
- Permitted writes (merging, auto-merge, ledger writes, label writes, and edits
  to other tasks' threads stay outside this assignment) and the
  [outgoing hand-back formats](#send-hand-backs).

## PR body

When writing or updating a delivery PR body (including during feedback), use
`mattpocock-skills:pr` when installed; otherwise write/update directly so an
absent skill never holds delivery. Preserve required closing lines and issue
links. Carry this rule **inline** in the worker's brief (not only as a link)
since workers see only their brief.

## Send hand-backs

Send one-line hand-backs to the bot via Message in the runtime binding, task ID
first, with full SHAs (put evidence in task state, never inline). Verify any
claim about `main`/base against the verified base SHA before relaying it.
Include any newly launched worker/reviewer handle verbatim on the next `paths`,
`ready to merge`, `needs you`, or `blocked` line (never a standalone handles
message):

- `<id> paths: <refined files>` after planning, then wait for `<id> go: <files>`. Skip
  `paths`/`go` when every refined path falls inside the brief's concrete
  admitted paths/globs, and append `, paths: <files>` to your next gate line
  (before `, added test paths:`). An unnamed scope description or any path
  outside the admitted set still requires `paths` and `go`.
- `<id> needs you: <question link>` or `<id> blocked: <reason>` (record your
  recommended option in task state; the user answers in the task-lead thread or,
  on T3 Code, through a [`cto answer`](#receive-bot-messages)). Ask the question
  first, as one [`**needs you**` line](../../orchestrate/references/workflow/chat-output.md).
- `<id> blocked: ci-parked <fingerprint>` for verified terminal board CI.
- `<id> env: <route>; evidence <path:line at SHA, thread or finding id>`
  immediately on any route outage, even when relaunching elsewhere.
- `<id> ready to merge at <SHA>, PR <URL>, reviewer <handle>`.
- Suffix when applicable: `, added test paths: <paths>` for
  [lead-approved test-only paths](decisions.md#approve-test-only-paths).
- Last on every `paths`, `ready to merge`, and `retired` with no merged PR: one
  `, override <thread ID> message <messageId>` for each user override the work
  reflects, whether it came from the brief, a bot `override`, or the user in
  this thread. Name earlier overrides that a later one replaced too, because the
  bot [acts only on the full set](../../orchestrate/references/workflow/ledger-gates.md#match-overrides).
  With no overrides, add nothing.
- `<id> retired: issue <issue URL>, outcome <state>, next <action>, proposals <list or none>`
  once at the end (omit `issue` for chat-only work) after acceptance, closure,
  and all worker/reviewer retirements are verified. Otherwise send
  `<id> cleanup pending: <what>` (`closure <reason>` or `stopped` with retained
  handles/paths).

Format each non-nit proposal as `<kind>: <one line>; evidence <path:line at SHA or finding id>; acceptance <checkable line>` (`defect`, `gap`, `eval`, or `env`), separated by `; <kind>:`. Follow the configured follow-up floor (`gap` only when `Follow-up floor: gaps` is set). Treat a flaky test (fails intermittently; network, download, runner, and rate-limit failures stay `env`) as `defect`, so the floor never drops it, and name the test with the SHA it failed at in `evidence`. Task leads never file issues or apply labels.

## Reroute a usage limit

When a usage limit (quota or rate) fails a worker or reviewer launch or first
run, send `<id> env:` immediately, then relaunch under a new launch key on the
next usable route via [delegation](../../delegation/SKILL.md) (record the
failed handle so Retire settles it). Never switch away from a user-required
provider/model; if no permitted route remains, hold and send `blocked` (worker)
or `needs you` (reviewer/tie-break). Non-quota failures (tool errors, crashes,
auth/bad model) keep normal handling.

## Receive bot messages

Confirm the sender is the bound bot (the ledger's current `lead_thread`; adopt
a user-directed replacement bot recorded in the ledger) before acting on:

- `<id> go: <files>`: proceed only when `<files>` equal your pending `paths`;
  otherwise ignore it and keep waiting, since it approves other work.
- `<id> merged at <SHA>`, `<id> stop` ([stop hand-back](#hand-back-a-stop)).
- `<id> nudge <occurrence key>` (rebuild and reconcile) and
  `<id> lead replaced: <new bot thread>` (reread ledger `lead_thread`): then
  re-send any pending hand-back to the current bot, which may never have seen it.
- `<id> cto answer: {CTO thread, messageId, item number}` (T3 Code): it only
  says where to look. Verify the user's message yourself per
  [task-thread answers](../../orchestrate/references/workflow/cto-answers.md#task-thread-answers)
  before using it.
- `<id> cto refused: question <messageId>, <reason>`: if that question is open
  and not asked again since, ask it again as a new message in this thread and
  send `needs you`.
- `<id> override: <thread ID> message <messageId>[, …]`: read each listed user
  message in its thread (verified user item, not revoked; the newest one on a
  choice wins). Accept one from a CTO thread only if the ledger's `cto.threads`
  lists that thread and `cto.spent` lists that message as an accepted override
  for this task or its issue; a later `stop CTO` or new CTO thread does not undo
  it.
  - **Any not yet applied:** update task state and change the work first, because
    a named override tells the bot the work already reflects it. Drop the pending
    hand-back, replan if the files change, and send a fresh one.
  - **All applied:** re-send the pending hand-back with the full suffix.

A pending hand-back is a `paths` without its `go`, an unmerged `ready to merge`,
or a `retired` the bot has not accepted. An override that refuses a `retired`
returns you to planning.

## Verify board authority

Match the brief and bound bot to the ledger row and run the
[board label authority check](../../orchestrate/references/workflow/board.md#verify-label-authority)
on the issue, label, event ID, and time (recheck on rebuild and before starting
or releasing writers). On failed/missing authority at intake, launch nothing,
send `<id> blocked: authority pointer`, and wait; on verified removal while
active, follow [Hand back a stop](#hand-back-a-stop).

## Verify chat authority

Read the pointer's `messageId` in the thread named by the authority pointer (the
original bot thread even after takeover) via Authority in the runtime index:
require an original user message (a user-typed message per [T3 Code
Authority](../../orchestrate/references/t3-code.md#authority); user-event fields
in [BB Authority](../../orchestrate/references/bb.md#authority) on BB)
authorizing this task, with no later revocation. For a message in a CTO thread,
also require the ledger's `cto.spent` to list it as accepted. At the first
intake under that pointer, also run its checks in [CTO
answers](../../orchestrate/references/workflow/cto-answers.md#verify-an-answer)
on what came before the brief, reading a numbered reply with the CTO item it
answers; after that, recheck only the message and the user's later stops.
Recheck on rebuild; on failure, launch nothing, send `<id> blocked: authority
pointer`, and wait.

## Hand back stalled board CI

After three terminal repair rounds on required board CI with the same sanitized
failure fingerprint and no new lead
([parking gate](../../orchestrate/references/workflow/board.md#park-stalled-required-ci)),
record the evidence in task state, suspend task-owned PR watches, confirm no
writers remain active, and send `<id> blocked: ci-parked <fingerprint>`. Keep
artifacts intact and resume the same owner after the bot readmits the task.

## Hand back a stop

Stop the worker and any active reviewer, suspend task-owned PR watches, and
verify quiescence. Keep the branch, PR, and worktrees intact, record retained
handles/paths in task state, and send `<id> cleanup pending: stopped` (or
report any unverified writer). Leave retirement to the bot's later disposition.

## Task state

Record plan path, design decisions (with message IDs), open questions (thread,
message ID, and line), `cto_answers` (`{thread, message, item}` with `used` or
`refused`; a replacement lead keeps them), applied user overrides (thread and
message ID), worker/reviewer model routing (provider, model, effort,
`delegation` row/exception), worker check-in, review rounds/handles/checkouts
(`shared` if reusing worker checkout), SHAs, verdicts/dispositions, [self-taken
decisions](decisions.md#record-self-taken-decisions), local checks, PR
feedback/repairs, holds, and retirement steps.
