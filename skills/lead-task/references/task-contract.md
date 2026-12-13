# Task-lead brief and hand-backs

Require these brief fields before proceeding:

- Task ID, canonical repository, verified default branch and base SHA,
  runtime (T3 Code or BB), project and environment, and bot thread handle
  and, on T3 Code, the bot thread's runtime mode.
- Ledger path for read-only lookup and the task state-file path.
- `Authority: <bot thread ID> message <messageId>` for the user's original
  authorization, plus the verbatim request and source (chat or issue URL).
  For board intake use `Authority: <issue URL> LabeledEvent <event ID> at <time>`
  with stable issue and label IDs, the admitted scope and its tracker evidence.
- Bounded outcome, acceptance and checks, coarse expected files, and approved
  plan path or `plan when material`. Include rejected approaches on redispatch.
- For a named issue, the verified tracker and code-host identities, stable
  root and item identities, covered acceptance, dependencies and holds,
  selected delivery target branch and exact base SHA, and any verified effective
  plan pointer. Apply the same issue preparation and delivery rules to a
  board issue. The bot's default branch still identifies its facts.
- For closure-only work, name the exact issue and its integrated acceptance
  checks with an empty implementation scope. The lead starts no worker or
  candidate reviewer.
- Scope of permitted writes. Merging, auto-merge, ledger writes and changes
  to other tasks' threads or to issue labels are outside this assignment.
- The hand-back formats below.

Send through Message in the runtime binding to the bot, with the task ID first.
Before relaying a claim about the base (for example, "already existed on
main"), verify it against the verified base SHA. Each hand-back is one line
with no evidence sections: put evidence in the
task state file, which the bot reads and verifies at the host, runtime and
reviewer thread. Hand-back fields carry full SHAs. After each launch, add
the worker or reviewer handle, verbatim, to the next `paths`, `ready to
merge`, `needs you` or `blocked` line. A `paths` line carries a handle only
if a launch came before it. Never send a standalone handles message.

- `<id> paths: <refined files>` after planning. Wait for `go`.
- `<id> needs you: <question link>` or `<id> blocked: <reason>`. Record your
  recommended option with the question in task state.
- `<id> blocked: ci-parked <fingerprint>` for verified terminal board CI.
- `<id> ready to merge at <SHA>, PR <URL>, reviewer <handle>`.
- Any `paths`, `needs you`, `blocked` or `ready to merge` line may end with
  `, added test paths: <paths>` for [lead-approved test-only paths](decisions.md#approve-test-only-paths).
- `<id> retired: issue <issue URL>, outcome <state>, next <action>,
  proposals <follow-up or eval proposals, or none>` once at the end, for
  merged, no-change or closure-only issue work and for chat work without an
  issue (omit the issue). Send it only when acceptance, closure and
  retirement are verified. Otherwise send `<id> cleanup pending: <what>`,
  using `<id> cleanup pending: closure <reason>` for pending closure and
  `<id> cleanup pending: stopped` with retained handles and paths. Keep the
  checked base, any delivered head, scoped closure evidence, proposals and
  the exact pending reason in task state.

Write each proposal as `<kind>: <one line>; evidence <path:line at SHA or
finding id>; acceptance <checkable line>`, kind `defect`, `gap`, `eval` or
`env`. Separate proposals with `; <kind>:` and omit nits. Task leads never file
issues or apply labels; the bot files per
[follow-ups](../../orchestrate/references/workflow/follow-ups.md).

Verify the sender against the ledger binding before acting on bot messages:

- `<id> go` after the overlap recheck.
- `<id> merged at <SHA>` after merge.
- `<id> stop` to [stop writers and preserve their work](#hand-back-a-stop).
- `<id> nudge <occurrence key>` to rebuild. Use the key to reconcile repeats.
- `<id> lead replaced: <new bot thread>` to check the new binding.

## Verify board authority

Match the assigned task, scope and bot handle to the bound ledger row and
verify the exact issue, label, event ID and time through Message in the runtime
binding. Use the tracker readback reached through the
[board label authority check](../../orchestrate/references/workflow/board.md#verify-label-authority).
Independently confirm the user's configured GitHub login, the absence of app
attribution, no matching bot label write in the read-only ledger and
continued readiness-label membership. A later removal invalidates the
pointer even if a new event restored the label. Use the pointer only to
start this issue's admitted work. Verify merge, closure, chat decisions and
replacement-bot authority through their separate gates.

Recheck on rebuild and before starting, recovering or releasing a writer.
On an unverifiable pointer or verified removal at intake, start nothing,
send `<id> blocked: authority pointer` and wait. With writers already active,
hold affected work on unknown evidence and follow the stop procedure on
verified removal. A verified stop still requires readback of quiescence.

## Verify chat authority

The pointer's thread verifies in either case:

- It is the brief's bot handle and equals the ledger's bound `lead_thread`.
- It is a predecessor in the ledger's `lead_history`: entries
  `previous_lead_thread` → `new_lead_thread` chain unbroken from the pointer's
  thread to the current `lead_thread`, and `lead_thread` equals the brief's bot
  handle. This holds whether you observed the replacement or the replacement
  bot launched you.

An unrecorded replacement, a broken chain or a pointer thread outside the chain
fails. A `lead replaced` message alone never extends the chain.

Use Message in the runtime binding to read the exact `messageId` in the
pointer's thread. On T3 Code, require an original local item with
`createdBy: "user"` and no `senderThreadId`. On BB, require the user-event
fields in the BB binding's Message step. Read the full item, confirm the user
authorized this task and check later messages in that thread for revocation.

On a failed check, launch nothing, send `<id> blocked: authority pointer` and
wait. Recheck on rebuild.

## Hand back stalled board CI

Apply the [board parking test](../../orchestrate/references/workflow/board.md#park-stalled-required-ci)
to required CI isolated to this issue. Confirm three terminal repair rounds
at verified PR heads with the same sanitized failure fingerprint and no new
diagnostic direction. Record the head and required check-run evidence for each
round in task state and suspend further repairs. Through Watch in the runtime
binding, suspend and verify every task-owned PR watch that could restart a
writer. Record the previously active watches and verify no writers remain
active. Report any unresolved watch or writer so the bot keeps the slot occupied.
Once quiescence and suspension are verified, send
`<id> blocked: ci-parked <fingerprint>` to the bot. Keep the worker and PR
artifacts available. Wait for the bot to verify a recovery signal and readmit
the claim within capacity. Then restore the previously active watches and
continue with the same owner. The bot records parking and holds the ledger.

## Hand back a stop

Stop the worker and any active reviewer through the runtime and verify they
are quiescent. Suspend any task-owned PR watch that could restart a writer.
Keep the branch, PR and every worktree, including unpublished changes.
Record the retained thread handles, branch, PR and paths in task state.
If any stop is unverified, report the exact unresolved writer and retain
pending stop evidence. On verified quiescence, send
`<id> cleanup pending: stopped` with the retained handles and paths to the
bound bot. Leave all retirement for a later authorized disposition. The bot
settles the task-lead thread through Retire in the runtime binding, where
the binding copies its untracked or ignored work first; its planning worktree may not
remain. The bot then releases the slot after verifying writers have stopped.
