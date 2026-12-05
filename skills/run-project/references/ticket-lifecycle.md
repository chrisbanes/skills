# Ticket lifecycle

## Route agents by task

Apply the shared
[selection and handoff reference](../../subagent-delegation/references/subagent-selection.md)
when available. The Project-specific routing and authority rules below remain
binding. If the trusted configuration has Agent Setup, follow
[agent routing](agent-routing.md) for eligible runtime profiles; keep the
selected lead model unchanged.

Route by behavioral capability, not local profile/model names. Use a read-only
discovery helper for files/seams/tests/ownership, evidence helper for bounded
mechanical analysis, default owner for normal planning, implementation, and
repairs, and a fresh read-only reviewer for independent acceptance. Use an
exceptional investigator only for concrete unresolved architecture,
security, rendering, performance, or data-integrity evidence that the default
owner cannot safely resolve. Record task, actual runtime choice, and exceptional
justification in the existing ownership record. Generic runtimes encode role
and boundaries in prompt; unavailable optional controls use runtime default.
Handle owner launch failures through [agent routing](agent-routing.md#owner-start-failure).

Default owners handle every planner and normal ticket. Helpers are bounded
read-only and never substitute for an owner. Do not call broad scope, API,
multiple modules, destructive work, or a large plan exceptional evidence. An
exceptional question may use a spare-capacity read-only investigator; product,
public-contract, architecture, or safety decisions stop at their durable
boundary. Helpers get one question, immutable SHA, repository/worktree, ticket
contract, and exact evidence. They never edit, claim, push, comment, resolve,
merge, or mutate Project state; the owner reconciles their evidence.

## Worktrees

Apply the [checkout lifecycle](../../implement-with-subagents/references/checkout-lifecycle.md) to every worktree this
skill creates. Give each claimed ticket its own worktree; never pool or hand a
ticket worktree to another ticket.

1. Create it only when the claim enters a slot and no verified worktree exists
   for its branch: create the `cb/issue-<number>-<short-slug>` branch at the
   verified base under the lifecycle's create rule, or attach the exact
   verified PR head when resuming an existing PR.
2. Record branch, base SHA and checkout ID (the runtime's checkout identity, or
   null for a plain Git worktree) in the run record and in every marker that
   names the branch. Never publish a local path.
3. On restart, read `git worktree list --porcelain` once per recovery pass,
   locate each claim's worktree by its branch, and verify its HEAD against the
   claim's PR head or recorded base. A worktree whose branch has no live claim
   or verified marker is foreign: report it and never adopt, reuse or remove it.
4. Retire it with the lifecycle's per-checkout
   [retire steps](../../implement-with-subagents/references/checkout-lifecycle.md#retire) only once its work is
   delivered; until then keep it, including in remote wait, parking, pause or a label stop.
   Label-stopped worktrees and branches are always retained until human restoration;
   PR closure alone never authorizes their retirement:
   - merged: HEAD is contained in the reconciled merged PR;
   - not merged (PR closed unmerged or verified abandonment): the PR's remote head ref still exists and equals local HEAD. A
     deleted remote branch keeps the worktree and reports it.
   - verified no-change: require the exact run-created checkout and branch,
     a quiescent owner and processes, and fresh proof that its clean HEAD is
     the verified integrated base SHA used for full acceptance. Require exact
     tracker closure and applicable Done automation readback, and reconcile
     any retained PR or uncertain host write. This outcome needs no merge or
     remote head. A different HEAD or missing proof means retain and report.
     Apply the shared retire steps and record removal or host-handoff readback.
     If transport, ownership or readback is unknown, retain what remains,
     report cleanup-incomplete and reconcile before any retry.
5. After a merge, also delete the skill-created local ticket branch, including
   after a host-cleanup handoff, which detaches the worktree first. After an
   unmerged or no-change retirement, keep the local branch ref.
6. Whenever a `next` or `drain` run finishes, waits for humans or stops,
   retain every label-stopped planning or ticket worktree, including clean ones;
   retire only the reusable [planning worktree](todo-lane.md) and delivered research
   worktree, then [account](../../implement-with-subagents/references/checkout-lifecycle.md#account) for every worktree
   the run created, retaining with its claim and reason where applicable. A cleanup-incomplete run never reports success.

## Implement in ticket context

For each occupied slot, refresh verified base and create or locate the ticket's
own worktree under [Worktrees](#worktrees), on its new branch unless
instructions say otherwise or at the exact verified PR head. Stop on
divergence, access ambiguity, or changed head. Start one fresh ticket-specific
context per slot, pair it until free, and resume it for every pass. Pass
repository/worktree/ branch/base, ticket and approved plan, authority leases,
durable repair usage, HEAD/check/review/PR events, and worker contract. Supply
the board's [review contracts](review-contracts.md) as inputs to the declared
review task. Carry
the invocation's implementation pins and routing opt-in, preflight evidence
and any selected route separately from the ticket context's own settings.
Verify the worker returns a clean focused final HEAD with coherent commits, current
verification and planned review evidence, and no unrelated change, or a complete replan
packet with no later mutation.

Persist plan-mismatch repair consumption by ticket, plan permalink, and payload
digest. Count only a wrong factual seam or repository assumption in the approved
plan, as classified by the [replan contract](todo-lane.md#replan-packet-contract).
Initialize only for a verified new plan, never for a fast-path revision; reserve
each such diagnosis or repair before it starts, preserve usage across
replacement, restart, and reacquisition, and block plan-mismatch repair if
prior usage is uncertain. Worker: obey trusted
instructions and own
worktree/branch/PR only; never controller mutations; treat plan as approved
outcome, make evidence-backed in-scope adjustments under the
[replan packet contract](todo-lane.md#replan-packet-contract), and return a
packet only when that contract requires it. For a supported routine integration
amendment, use the controller's
[effective-contract gate](todo-lane.md#consume-a-verified-integration-amendment)
and retain this delivery owner and slot without a Todo reset. Pass the
verified source/plan/amendment lineage, retained starting candidate and affected
evidence to the delivery owner; implementation and evidence renewal stay there.
For every ordinary implementation
ticket, follow the bundled delivery procedure with this verified packet under its
[Project handoff procedure](../../deliver-issue/references/project-handoff.md).
Before dispatch or resume, bind the marker's active revision and evidence
folder and retain a controller-owned preservation baseline under
[revision evidence isolation](../../deliver-issue/references/evidence-and-review.md#isolate-plan-revision-evidence).
Require the folder and written paths in every returned handoff; independently
compare the evidence tree outside that folder with the retained baseline before
acceptance. Changed or unknown preservation blocks that handoff and further
evidence writes pending reconciliation; passing checks do not waive it.
When the accepted source requires asynchronous or persistent live
qualification, include the finite qualification contract, offline harness
result, exact execution and recovery checkpoint, remaining approved allowance,
and any unresolved outcome in that packet; follow the [shared qualification failure
procedure](../../deliver-issue/references/qualification-failure.md). Preserve
unknown execution state and stop only affected dependent dispatch while
independent tickets continue.
Keep the persistent ticket context as delivery lead and integration owner.
The ticket lead follows `deliver-issue`’s handoff to `implement-with-subagents`;
pass its [checkpoint feedback and validation rules](../../deliver-issue/references/evidence-and-review.md)
through implementation and repair handoffs. Preserve its same-owner repair rule
and fit all descendants within the controller's actual spare capacity. Return observed implementation, repair,
review, and CI phase boundaries, plus capacity or resource waits, with the
existing handoff evidence so the controller can persist
[timings](drain-scheduler.md#phase-timing-and-stalls) across compaction. Retain
interval identities on resume rather than restarting elapsed counters. Missing
required capability blocks only that ticket.
Wayfinder, triage, and epic lanes keep their own procedures.

In implementation briefs, require a search across every test suite for affected
assertions when changing shared presentation such as labels, copy or action
names; the plan's suite list does not bound that search. For every delegated
brief, make result delivery explicit: in Claude Code, include the
[nested-agent launch rule](../../subagent-delegation/references/subagent-selection.md#claude-code) whenever further
delegation is allowed and the owner needs its results before returning. Tell
the owner to open its PR after pre-push qualification from the ticket worktree with the ticket branch named
as explicit head under the code host's open step
([GitHub](../../deliver-issue/references/github-delivery.md#delivery-operations)). End
every brief with: "do not report while a command you started is still running; after returning your report, stop; do not wait on background work".
Relay a misrouted completion to its owner
with the exact reviewed head and coverage; it still needs owner reconciliation.
If a pushed owner repeats its report without new work, stop its active turn
through the runtime's cancellation mechanism, preserve its handle/checkpoint,
and resume only for an actionable event.

### Repair progress gate

Apply [shared ticket failure handling](../../deliver-issue/references/delivery-lifecycle.md#resolve-a-ticket-failure)
to ordinary repairs. Select the evidence helper from the configured `read-only-evidence`
profiles, or by runtime capability when Agent Setup is absent. Report a
missing eligible helper as the blocker. Preserve the claim and worktree
when the ticket stalls. In `drain`, required CI uses its
[three-round parking gate](drain-scheduler.md#terminal-required-ci-parking).
In `next`, count a required-CI repair round only after the owner makes a
bounded fix or evidence-supported rerun and the required check again reaches
terminal failure at a verified PR head. Keep that count in durable ticket
evidence across interruption and resumption. After three rounds with the same
sanitized failure and no new diagnostic direction, stop `next` with the exact
check and log evidence. Preserve the claim, owner, worktree, branch, PR, and
`In progress` status; do not park or release the slot. Resume after revalidating
the claim when a fresh read shows the failed required check terminal-green for
the exact current PR head, then recheck all other applicable review and merge
gates. Otherwise resume only with a new diagnostic direction or explicit
authority for one focused investigation. A new run ID alone does not reset the
count; never repeat an unchanged rerun to reset it.

## Reconcile verified no-change

When the owner returns verified `no-change`, the controller checks acceptance
evidence against the current integrated base and applies
[verified no-change closure](../../deliver-issue/references/provider-bindings.md#verified-no-change-closure).
Keep the claim and artifacts while tracker closure is pending or unknown.
After authoritative closure readback, use
[Done and checkout accounting](#reconcile-done-and-account-for-the-checkout)
and the no-change retirement rule under [Worktrees](#worktrees).
Keep this route outside push, PR, shepherd and merge operations.

## Pre-push, shepherd, and merge

Before pushing any nonempty candidate, apply the shared
[planned review gate](../../deliver-issue/references/delivery-lifecycle.md#verify-the-planned-review).
If the approved plan has no review task, keep the candidate unpublished and
return a contract-preserving replan packet to the controller for an authorized
plan amendment adding the task. For missing or stale task results, return
only outstanding coverage through the same delivery handoff. Fix every
applicable finding or give an evidence-based disposition under the review
contracts. For a changed head, rerun affected checks and give the same
planned reviewer the diff since its last reviewed head and evidence about
interactions with the previously reviewed effective diff. Apply
`deliver-issue`'s
[evidence invalidation rule](../../deliver-issue/references/evidence-and-review.md#implementation-and-validation)
to each affected check and review contract, including its broadening conditions.
Before every push, verify
that the combined evidence covers the exact final HEAD and that no actionable
finding remains; never treat unchanged prior checks as proof for changed code.
Apply [PR review timing](../../shepherd/references/pr-review-timing.md) after local qualification: start
applicable external review while CI runs, preferring demonstrably supported draft review
and otherwise permitting earlier PR readiness under existing ticket-agent PR
authority. Preserve stricter explicit repository requirements. CI-supplied
full-suite evidence must pass on the final head before delivery `ready` or
merge; PR readiness alone never qualifies controller acceptance.
When a repository's full-check command exceeds its runner deadline under load,
accept a complete sharded full-suite run as local evidence only with a manifest
proving every test file ran exactly once at the same candidate, plus all static checks and build steps,
equivalent configuration and preserved suite-wide setup/teardown; otherwise
report incomplete evidence. Permit one reported rerun of a plausibly load-driven
failure in untouched code, preserving both results and the load evidence;
repetition or uncertainty remains a failure.

PRs include the configured closing or non-closing issue link, rationale,
validation, and residual risks. In `drain`, include intended updates marked
for deferral under [Batched Post-Merge Updates](drain-scheduler.md#batched-post-merge-updates).
For partial PRs, include and verify the
[partial recovery metadata](github-binding.md#partial-pr-recovery) in the
original creation body. After every PR creation or body edit, apply the binding's
[closing reference verification](github-binding.md#closing-reference-verification). Keep claim/agent while open; drain follows
Remote Waiting and terminal-CI parking,
next shepherds directly through `deliver-issue`'s Project mode. For feedback,
invoke `shepherd` for triage, inline replies and thread resolution. Resume the
same executor through the ticket handoff for code repairs or a single in-scope
`rethink`. Apply owner-driven behavioral testing and repeat affected validation
and the planned review task against the new final HEAD. Verify external
comments as hypotheses
under [Behavioral review and repair](../../implement-with-subagents/references/behavioral-review.md),
recording deferrals in the PR/handoff; only the controller may create
follow-up issues with explicit authority. Route out-of-scope or post-`rethink`
escalations through ticket failure handling, and return material maintainer
direction to the controller for a ticket-local decision pause. Silence is not approval:
merge only with required reviews/checks terminal-green, mergeable PR, and
recorded authority. Use scheduler/wait mechanisms, never long sleep.

Before merge, refresh the exact head and revalidate authority, required checks,
reviews, finding dispositions, evidence applicability, mergeability and
configuration; repeat the binding's closing-reference comparison immediately before
merge, merge-queue admission or auto-merge arming. On GitHub, read these facts and the
post-merge readback with the [PR readiness command](github-binding.md#pr-readiness-command),
and apply the [stale CI base](drain-scheduler.md#stale-ci-base) check in both
modes. Arm auto-merge only under
[Merge And Base Drift](drain-scheduler.md#merge-and-base-drift) in `drain`. When a merge or associated closure grant is absent,
apply the [ticket-pause procedure](authority-and-pauses.md#pause-one-ticket).
Follow configured merge/queue, serialize oldest ready slot
unless dependency requires otherwise, and reconcile exact merge. Enforce closure
policy and reconcile unintended tracker closure before Done automation or
cleanup. Use the selected tracker procedure for
[GitHub](github-binding.md#unintended-closure),
[Jira](../../deliver-issue/references/jira-binding.md#link-and-close) or [GitLab](../../deliver-issue/references/gitlab-binding.md#link-and-close). A partial merge retains the open issue,
unfinished Status, claim and owner for the remaining plan; skip terminal cleanup.
For a completed merge outcome, continue to
[Done and checkout accounting](#reconcile-done-and-account-for-the-checkout).

## Reconcile Done and account for the checkout

1. After verified tracker closure, reconcile Done under the selected scope.
   For a GitHub Project, read back the exact item and wait for and verify
   applicable configured automation. If Status automation is absent and the
   grant permits it, set and verify Status Done under the binding. Never
   directly archive or remove the item. For other scopes, use the selected
   tracker's logical Done mapping. Stop on missing or unexpected readback
   and preserve artifacts.
2. Apply the outcome's worktree and branch rule under [Worktrees](#worktrees).
   Record the exact disposition and readback under
   [checkout accounting](../../implement-with-subagents/references/checkout-lifecycle.md#account). Keep cleanup
   incomplete until the retirement or host handoff is verified. Then discard
   the ticket agent, refresh other PRs, and apply the
   [complete bound-scope refresh](execution-controller.md#remote-state-and-queue).

`next` finishes one selected terminal issue,
Wayfinder child, tail triage, or ready epic; otherwise report human frontier.
Both modes end with [Worktrees](#worktrees) step 6; `drain` then follows its
scheduler finish gate. On blocked/ambiguous next work,
preserve worktree, branch, PR, assignment, and In-progress state.
