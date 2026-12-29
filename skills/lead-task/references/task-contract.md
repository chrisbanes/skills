# Task-lead brief and hand-backs

## Brief fields

Require these fields before proceeding:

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
- Any triage choice for the issue from the ledger's `self_decisions`, with its
  verified override's thread and message ID if it has one.
- Scope of permitted writes. Merging, auto-merge, ledger writes and changes
  to other tasks' threads or to issue labels are outside this assignment.
- The [outgoing hand-back formats](#send-hand-backs).

## PR body

When writing or rewriting a delivery PR body (including on a later update while
shepherding feedback), use the `mattpocock-skills:pr` skill when it is
available; otherwise write or update the body as before so an absent skill
never holds delivery. Keep all required PR-body content (such as closing lines,
issue links and other existing requirements) in either case.

Carry this rule itself in the worker's brief — not only a link — because a
worker sees only its brief. If an in-flight worker's brief lacks the rule, state
the rule itself in the next publication or feedback-update instruction.

## Send hand-backs

Send through Message in the runtime binding to the bot, with the task ID first.
Before relaying a claim about the base (for example, "already existed on
main"), verify it against the verified base SHA. Each hand-back is one line
with no evidence sections: put evidence in the
task state file, which the bot reads and verifies at the host, runtime and
reviewer thread. Hand-back fields carry full SHAs. After each launch, add
the worker or reviewer handle, verbatim, to the next `paths`, `ready to
merge`, `needs you` or `blocked` line. A `paths` line carries a handle only
if a launch came before it. Never send a standalone handles message.

- `<id> paths: <refined files>` after planning. Wait for `go`. Skip it and
  `go` when every refined path is among the paths the bot recorded at
  admission (the brief's coarse expected files). Proceed, and end your next
  `needs you`, `blocked` or `ready to merge` line with `, paths: <files>`,
  before any `, added test paths:` suffix. An
  admitted entry that describes a scope rather than naming a path or glob, or
  any path outside the admitted set, still needs `paths` and `go`.
- `<id> needs you: <question link>` or `<id> blocked: <reason>`. Record your
  recommended option with the question in task state. The bot relays it to its
  digest and never answers it; the user answers in the task-lead thread.
- `<id> blocked: ci-parked <fingerprint>` for verified terminal board CI.
- `<id> env: <route>; evidence <path:line at SHA, thread or finding id>` as soon
  as you see a route outage, including when you just relaunch on another route
  (neither `blocked` nor `needs you`). The bot records it under
  [ledger-gates step 6](../../orchestrate/references/workflow/ledger-gates.md).
- `<id> ready to merge at <SHA>, PR <URL>, reviewer <handle>`.
- After an [`override` message](#receive-bot-messages), every `paths` and
  `ready to merge` ends with `, override <thread ID> message <messageId>`,
  after any other suffix.
- Any `paths`, `needs you`, `blocked` or `ready to merge` line may end with
  `, added test paths: <paths>` for [lead-approved test-only paths](decisions.md#approve-test-only-paths).
- `<id> retired: issue <issue URL>, outcome <state>, next <action>,
  proposals <follow-up or eval proposals, or none>` once at the end, for
  merged, no-change or closure-only issue work and for chat work without an
  issue (omit the issue). Finish your own retirement first (unwatch, settle
  the worker and reviewers, retire checkouts), then send this one `retired`
  only when acceptance, closure and retirement are verified. Send
  `<id> cleanup pending: <what>` instead, when
  cleanup fails or is blocked, closure is pending or on a stop, using
  `<id> cleanup pending: closure <reason>` for pending closure and
  `<id> cleanup pending: stopped` with retained handles and paths. Keep the
  checked base, any delivered head, scoped closure evidence, proposals and
  the exact pending reason in task state.

Write each proposal as `<kind>: <one line>; evidence <path:line at SHA or
finding id>; acceptance <checkable line>`, kind `defect`, `gap`, `eval` or
`env`. Separate proposals with `; <kind>:` and omit nits. Under the default
follow-up floor, propose `defect` only for verified items at the floor and
`gap` only when `Follow-up floor: gaps` is set. Task leads never file
issues or apply labels; the bot files per
[follow-ups](../../orchestrate/references/workflow/follow-ups.md).

## Reroute a usage limit

A usage limit (quota or rate) that fails a worker's or reviewer's launch or
first run, even partway through, is a route outage: waiting for the reset only
stalls the task. In every such case, first send the
[`<id> env:` line](#send-hand-backs), before relaunching or holding, so the bot
can route other tasks off the limited route. Then relaunch at once, under a new
launch key, on the next usable route chosen through
[delegation](../../delegation/SKILL.md), treating the failed route or account as
unusable for that replacement. Record any failed handle, so Retire still settles
it, and the fallback reason in task state.

Never switch away from a provider or model the user requires, since only the
user can lift that requirement. When no usable route remains, or none, including
another account, meets the requirement, hold and launch nothing further. Besides
`env`, a held worker sends `<id> blocked: <reason>`. A held reviewer or
tie-break sends [`<id> needs you:`](#send-hand-backs) under the existing
[review](review.md) holds, because that puts the decision before the user.

Other failures, such as a tool error, a crash that is not a usage limit, failed
authentication or a bad model ID, are not this outage and keep their existing
handling, because another route does not fix them.

## Receive bot messages

Verify the sender is the bound bot, verified per
[Adopt a replacement bot](#adopt-a-replacement-bot), before acting on bot
messages:

- `<id> go` after the overlap recheck.
- `<id> merged at <SHA>` after merge.
- `<id> stop` to [stop writers and preserve their work](#hand-back-a-stop).
- `<id> nudge <occurrence key>` to rebuild. Use the key to reconcile repeats.
- `<id> lead replaced: <new bot thread>` to recheck the ledger per
  [Adopt a replacement bot](#adopt-a-replacement-bot).
- `<id> override: <thread ID> message <messageId>` for the user's override of a
  triage choice. The named thread must pass the thread check of
  [verify chat authority](#verify-chat-authority), or be a task-lead thread that
  the ledger, read-only, records as having worked on your issue, because the
  user may have typed it to a lead you replaced. Reread that exact item there
  and apply that section's user-item and later-revocation checks. Apply it only if it
  concerns a triage choice in your brief and is later than every verified user
  item on that choice in your brief, task state and thread, so an old or
  replayed relay cannot undo a newer one.
  A failed check changes no choice or work and is not
  `blocked: authority pointer`, because your task authority still stands.
  Whatever the checks decide, this message is then processed. Record its
  `<thread ID> message <messageId>` in task state, and end every later `paths`
  and `ready to merge` with `, override <thread ID> message <messageId>` from
  the newest bot `override` message you have processed, because the bot acts on
  no other. This message cancels a pending request that lacks that ending, a
  `paths` with no `go` yet (even one the bot is holding) or a `ready to merge`
  not yet merged: send it again once your paths or work reflect the user's
  latest choice, even unchanged. An item you cannot read is not processed: hold
  both hand-backs, retry, then send `blocked`.

## Verify board authority

Match the assigned task, scope and bound bot (per
[Adopt a replacement bot](#adopt-a-replacement-bot)) to the bound ledger row
and run the
[board label authority check](../../orchestrate/references/workflow/board.md#verify-label-authority)
yourself on the exact issue, label, event ID and time, reading the ledger and
the `Triage` setting read-only.

Recheck on rebuild and before starting, recovering or releasing a writer.
On an unverifiable pointer or verified removal at intake with a verified
bound bot, start nothing, send `<id> blocked: authority pointer` to that bot
and wait. While the bound bot is unverified, hold per
[Adopt a replacement bot](#adopt-a-replacement-bot) instead. With writers
already active, hold affected work on unknown evidence and follow the stop
procedure on verified removal. A verified stop still requires readback of
quiescence.

## Adopt a replacement bot

The bound bot starts as the brief's bot handle and is verified while it
equals the ledger's `lead_thread`. On every rebuild and whenever any
`<id> lead replaced` arrives, reread the ledger. If its `lead_thread` equals
the bound bot, keep it. Otherwise adopt `lead_thread` only when
`lead_history` [chains unbroken](#verify-chat-authority) from the bound bot to
it and every hop on that chain has verified authority:

- Read the entry's `authority.message` as directed by Authority in the runtime index.
- Require `authority.thread` to equal the entry's `new_lead_thread`, or, for a
  `restart` hop (`authority.restart` true), its `previous_lead_thread`.
- Require an original user item whose text directs that thread to take over
  or carry on as the repository bot (for a `restart` hop, whose text is
  `restart`). On T3 Code, require `createdBy: "user"`
  and no `senderThreadId`. On BB, require the user-event fields in [BB Authority](../../orchestrate/references/bb.md#authority).
- For a `restart` hop, also require an item in `new_lead_thread` whose
  `senderThreadId` is `previous_lead_thread` and that cites `authority.message`,
  and that no earlier entry used that message.
- Require that no later user item in that thread explicitly withdraws the
  takeover. Other later traffic in a busy bot thread is not revocation.

A hop with no authority record, or one that fails these checks, does not
link. On adoption, record the old and new handles, the hop entries and the
verified authority message IDs in task state. Then accept bot messages only
from the adopted bot and send every hand-back there.

A `lead replaced` message only prompts this recheck. Its content and sender
never adopt a bot, extend the chain or block. Record and ignore one that
names a thread earlier in the chain, names a thread outside it, or comes from
any other sender.

When the chain does not link, hold. The bound bot is unverified, so no
hand-back has a verified recipient:

- Launch nothing, release no push hold and send no hand-back, including
  `blocked`.
- Keep the existing worker and reviewer running under their current briefs.
- Act on no `go`, `merged` or `nudge`. Recheck the hold first when one
  arrives.
- Honor `<id> stop` from the bound bot or from `lead_thread` and follow
  [Hand back a stop](#hand-back-a-stop). Send `cleanup pending: stopped`
  only to a verified bound bot; otherwise record it in task state.
- Record the hold in task state, state it in your own thread for the user and
  recheck on every wake and every `lead replaced`.

A hold is not a failed check under `SKILL.md` step 1.

## Verify chat authority

The pointer's thread verifies when it equals the ledger's `lead_thread`, or
when the ledger's `lead_history` chains unbroken from it to `lead_thread`.
This holds whether you observed the replacement, the replacement bot launched
you or you survived it.

A chain is unbroken when it can be walked in append order. Start at the last
entry whose `previous_lead_thread` is the start thread. Each later entry
continues from the previous entry's `new_lead_thread`, and the last entry's
`new_lead_thread` is `lead_thread`. An unrecorded replacement, a gap, a start
thread that is never a `previous_lead_thread` or a final thread other than
`lead_thread` fails. A `lead replaced` message never extends the chain.

A task lead also verifies each hop's authority and requires its bound bot to
be `lead_thread`, both per [Adopt a replacement bot](#adopt-a-replacement-bot).

Follow Authority in the runtime index to read the exact `messageId` in the
pointer's thread. On T3 Code, require an original local item with
`createdBy: "user"` and no `senderThreadId`. On BB, require the user-event
fields in [BB Authority](../../orchestrate/references/bb.md#authority). Read the full item, confirm the user
authorized this task and check later messages in that thread for revocation.

On a failed check with a verified bound bot, launch nothing, send
`<id> blocked: authority pointer` to that bot and wait. While the bound bot
is unverified, hold per [Adopt a replacement bot](#adopt-a-replacement-bot)
instead. Recheck on rebuild.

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
the binding copies its untracked or ignored work first; its planning worktree
may not remain. The bot then releases the slot after verifying writers have
stopped.

## Task state

Record the plan path, design decisions with source message IDs in your
thread, worker and reviewer model routing (provider, model, effort and the
`delegation` row or justified exception), worker check-in verification,
review rounds with handles, [self-taken
decisions](decisions.md#record-self-taken-decisions), reviewer
checkout paths (or `shared` for the worker's checkout), SHAs, verdicts,
findings, disputes and rejected approaches, local checks, PR feedback and
repairs, internal holds and retirement steps. Keep copied host, tracker and runtime facts as lookup keys. The bot may read this file for lookup.
