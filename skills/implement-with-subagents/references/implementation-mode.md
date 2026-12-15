# Implementation-mode procedure

1. Read repository instructions. Record the starting branch, exact `HEAD` and
   worktree status. For delivery, use the supplied checkout, branch and fixed
   base. Verify them against the delivery record on entry and resume, including
   the current candidate, accepted commits, owner handles and prior allowances.
   Reconcile existing task evidence before dispatch. An empty starting diff
   alone does not satisfy the requirements.
   For direct implementation, identify or create a clean integration branch
   from the starting head and record that base. Stop on unrelated uncommitted
   changes in the starting checkout. Preserve user work.
   Before allocating workers, inventory available checkouts through their
   owning runtime and establish the lifecycle record described below. Record
   each exact path and runtime identity, classifying the integration checkout,
   pre-existing or adopted checkouts, and run-created worker slots; never infer
   ownership from a directory name.
2. Resolve the testing policy in the entrypoint and pass required test seams
   and provider instructions to the affected owners.
3. For a compact one-step conversation plan, use its edit, boundaries and check
   as one work item. Reuse a requested ID or assign T1 in the execution record.
   For an explicit task graph, require unique stable task IDs, explicit
   dependency lists, declared dependency targets, and an acyclic graph. Reserve
   the case-insensitive task ID `none` for the `Depends on: none` root marker.
   Treat a legacy plan without dependency metadata as a sequential chain in
   listed order. Keep an unsplit request and its checklist in one work item;
   group supplied writer items only when they cannot validate in separate
   behavior-preserving commits. Record shared-file, interface, and integration
   constraints. Stop on invalid or ambiguous graphs rather than choosing a
   new dependency for the plan owner.
   Distinguish behavioral prerequisites, shared-file mutation conflicts and
   final integration requirements. Plan-proven independent preparation may run
   on the current integrated base with an explicit slice owner, permitted
   paths/resources, focused checks and a stop before shared edits or dependent
   behavior. Preserve native blockers, resource grants and final integrated
   validation; never split an accepted task or relax its prerequisites to
   create concurrency. Route changed ordering through authorized planning.
   Identify writer tasks by their authorized changes. A task that only checks a
   result or produces evidence needs no task commit or writer checkout.
   A parallel point for ownership means two plan-proven independent writers
   can be ready together, respecting dependencies and shared-write constraints.
   With any such point, workers own every writer task, including a sequential
   head or tail. Otherwise the writers are solo-eligible unless a task
   requires a worker. When writing is required, apply
   [Implementation ownership](../../delegation/references/subagent-selection.md#implementation-ownership)
   once and retain the selected writer route throughout the run.

   Before edits, preflight every task, including those whose dependencies are
   still pending. Verify from runtime and repository evidence that its
   commands, tools, permissions, workspace, agent requirements and any
   continuation can be provided when it becomes ready. Verify each required
   agent route through [delegation](../../delegation/SKILL.md).
   Apply the runtime requirements below to writer agents. Verify prerequisites
   that depend on task outputs when those outputs exist. If a required route
   or capability is unsupported or unverified, hold the run before edits and
   report the task ID, unmet requirement and safe resume action. Wait for
   temporarily busy capacity on a supported route. On resume, reconcile the
   retained routes and verify capabilities for remaining work before edits.
4. Keep the integration checkout stable and prepare the ready frontier.
   In a solo writer run, allocate no writer slots. The lead follows step 6,
   skips the separate acceptance in step 7, and commits changes directly on
   the integration branch. Rerun affected checks at that integrated head under
   step 8 before starting a dependent.
   In a delegated writer run, reconcile prior task acceptance and integration
   evidence first. Resume outstanding work from the verified current state and
   reuse valid evidence. On a model-routed serial run, use the same writer
   for each item, starting it from the then-current integrated head.
   Reuse a suitable worker checkout for sequential heads and tails. Each
   concurrent writer needs a distinct isolated checkout based on the same
   current integrated `HEAD`. Reuse a suitable idle slot before creating
   another. Create only when concurrency or
   isolation requires it and runtime and repository rules permit. Count every
   active descendant within actual caller, runtime, repository, and (when
   applicable) Project capacity. Preserve explicit multi-worker authorization
   constraints and caller-supplied scheduling priority, including priority
   across ready Project tickets before adding extra within-ticket workers.
   Serialize shared-file edits, dependencies, unavailable safe isolation, or
   insufficient capacity. Wait for temporary capacity limits; do not fall back
   to lead implementation when a worker is required. A dependent is ready only
   when every prerequisite has evidence that passes for its required inputs
   and revision. For writer prerequisites, require integration and affected
   checks passing at that integrated head, including
   planned boundary evidence under
   [to-plan's boundary-validation rule](../../to-plan/references/boundary-validation.md).
   Do not start it from a prerequisite's unintegrated branch.
   Give non-writing agents access to an existing checkout at the task's
   required revision without allocating a writer slot. Keep that checkout at
   the required revision while in use.
   When several owners need the same unresolved fact, reuse current evidence or
   have the lead investigate once. Record source, base, findings and limits
   in the existing record or authorized notes. Share them with affected
   owners and let other ready work proceed.
5. Before dispatching a task, prepare its required inputs at the integrated
   head. If it consumes a check listed in Final validation without its own task
   ID, run that check now or reuse applicable evidence from this head. Route a
   failure through step 9 before dispatch. Leave eligible PR CI pending only
   when the task can pass without that result. Reuse these results in step 10.
   Run the independent ready frontier within capacity. For each delegated
   task, including any that specifies an agent kind, apply
   [delegation](../../delegation/SKILL.md) to route and hand off
   that assignment. Dispatch a task with a specified agent kind through its
   preflighted route even when the lead owns all writes. Give the agent the
   exact task, inputs, allowed actions, pass condition, expected evidence and
   continuation instructions. Include the spec, repository instructions and
   approved test seams where applicable. Retain agent handles for repairs and
   reruns. Require writers to preserve unrelated changes and return new
   architectural or correctness decisions to the lead while keeping task
   ownership. Use the caller's supported wait or idle behavior and verify
   capacity again after resuming. Do not assume a blocking wait releases the
   caller's slot.
6. Have each writer implement only its assigned task. Follow the supplied
   testing policy and exercise the affected behavior. Apply these rules:
   - On an approved security fix, make only that change and what it needs to
     work, such as its test; raise other findings and extra hardening to the
     lead as questions, not unapproved code.
   - Before calling a test refactor behavior-preserving, re-check coverage
     (for example Hypothesis event statistics, rule-reach counts or a targeted
     mutation). A pure rename or formatting change needs no re-check.
   - Have a "never leaks" test assert the complete sanitized diagnostic, not
     only the absence of a planted canary. A test that already compares the
     output exactly needs nothing extra.
   - Under a bounded property-test profile, pin every edge case the acceptance
     criteria name with `@example` or an explicit test, and confirm each
     catches a targeted mutation. Edge cases they do not name may stay
     generated.

   If a re-check or mutation shows the test does not catch the change,
   strengthen the test, or report to the lead, before requesting review.
   Require focused checks,
   owner self-review against the task and repository standards, and a
   task-scoped commit for changes. Record each command's exit code, tested SHA,
   output tail and complete-log path, plus relevant input and environment
   identity. Delegated owners return
   that evidence in the [selection and handoff reference](../../delegation/references/subagent-selection.md)
   report format; solo work needs no separate acceptance receipt. Run a
   broader check here only when the user or repository requires it. Do not
   invoke the separate `/implement` skill.
   For a check or other non-writing task, run the declared method on its
   required inputs. Verify its outputs, evidence and any required read-only
   boundary against the task contract, then record the result without a commit.
   Return failed checks on integrated state for repair under step 9.
7. For delegated writes, perform the lead's one task acceptance before integration.
   Independently inspect the complete commit range and diff from the recorded
   base for task scope and criteria. Verify the owner's branch advanced by a task-scoped
   commit and its worktree is clean. Inspect exit status, tested revision, and
   relevant inputs and environment, and the complete log when acceptance needs
   it; a tail alone is not complete output. Reuse passing evidence
   only when the environment remains unchanged and the tested revision is the
   branch `HEAD`, or an inspected descendant changed no relevant inputs. Repeat
   an affected check when evidence is missing, failed, stale, or explicitly
   required fresh. An owner's assertion is not acceptance. Return incomplete
   work to the same owner for repair and repeat this check on its new commit.
8. While agents run, advance independent coordination work that preserves
   their owned files and evidence. For delegated writes, integrate accepted
   task commits in dependency order. Before each attempt,
   record the integration branch and exact pre-attempt SHA and verify its
   worktree is clean, including untracked files. If the Git operation conflicts
   before completion, abort that operation and verify the branch is again at
   the recorded SHA and clean. Stop if that state cannot be restored. Give the
   conflict and pre-attempt SHA to the original owner, who replays its work in
   a new isolated task branch from that SHA using an available worker slot and
   returns a task-scoped commit with fresh affected evidence. Never resolve
   task-owned source conflicts in the controller.

   In either path, after a completed integration (a direct task commit in solo
   runs), record its exact post-integration `HEAD`.
   Recheck validation already due and affected by changed inputs at that head, including
   shared interfaces, generated output, and merge or cherry-pick resolutions.
   Inspect the joined diff when cross-file interactions or conflict resolutions
   can change meaning. Release a worker checkout only under the lifecycle gate
   below. When checks pass, release newly ready dependents with no second lead
   sign-off. Do not rerun unrelated passing checks or hold a dependent for a
   routine duplicate acceptance ceremony.
9. When a check on the integrated state fails, record its task, tested head and
   failure evidence. Trace the failure to the affected writer tasks and return
   it to their original owners. If attribution is unclear, investigate
   read-only first. If fixing it requires new scope or the task's repair limit
   is reached, return to the plan owner.
   If a completed merge or cherry-pick, or a solo task commit, fails affected
   validation, keep the failed integrated `HEAD` on the integration branch.
   Hold dependent tasks on any failed check. If validation changes the worktree,
   stop until those changes are accounted for without discarding user work.
   Pause further integration while the failure is repaired. In a solo writer
   run, the lead repairs forward from that failed head, self-reviews and
   commits the repair. Skip worker handoff and acceptance.
   In a delegated writer run, retain the applicable owner handle and give the
   repair owner the failed head SHA, failing output, affected scope, and a
   checkout under the
   [failed-check repair rules](checkout-lifecycle.md#repair-after-failed-integrated-checks).
   Have that owner repair forward on the fresh branch and return a task-scoped
   commit. Apply step 7 to the repair commit, verify the integration branch
   remains at the failed SHA and clean, then integrate the repair.
   Stop if that failed-head state was lost. Keep unrelated completed owner
   branches intact for later integration. Stop if the failed state cannot be
   preserved or a repair cannot pass. Preserve the failed integrated commit.
   In either path, rerun the failed check and any affected checks on the repaired
   integrated head, following each task's declared inputs and continuation
   instructions. Record the repair and renewed result before releasing
   dependents.
10. Validate the final integrated HEAD. Reuse passing evidence from that head
    while its inputs and environment remain valid. Run outstanding affected
    and mandatory pre-push checks, including any explicitly required fresh run.
    Apply the same rule to the required local full suite unless the delivery
    controller identifies required PR CI that runs the equivalent suite on
    this commit and no user, repo or provider rule requires it before push.
    If this diff changes CI inputs, revalidate that coverage with the controller
    before deferring the suite. Record those exact pending checks for the
    caller. Apply each plan task's own pass condition before deferring anything
    it requires. Repair local failures forward from the failed head under step 9.
    Verify evidence for every task against its declared pass condition and
    required revision. Rerun tasks whose evidence is stale or invalidated by
    changed inputs, following step 9 for failed checks. Reuse applicable
    evidence on resume. For an empty final diff, establish full acceptance on
    the clean baseline before returning no-change. Check combined evidence
    and pending CI against the final head. Account for worker checkouts at
    completion, interruption and blockers.

## Resume a delivery repair

Verify the finding, PR head and base against the retained checkout and delivery
record. Use the repair guidance linked from the entrypoint to diagnose the
finding. Take the repair tasks and checks from the delivery handoff.
Return scope changes for replanning. Resume the original owner for an in-scope
repair. If unavailable, reconcile its work and verify its writer has stopped
before recording an authorized replacement. Preflight the remaining tasks
under step 3, then execute them and return the resulting head and task
evidence to delivery.

## Runtime requirements

An agent assigned to write must be able to edit, run validation and commit in
its assigned checkout, and resume in the same session for repairs. For a
read-only assignment, verify afterwards that the checkout is unchanged when
the runtime cannot enforce read-only access.

Runtime caveats:

- [Claude Code](https://code.claude.com/docs/en/sub-agents): `Explore` and
  `Plan` are one-shot and cannot own a writer task. The lead creates each run-owned
  worker checkout at the integrated SHA under the checkout lifecycle's
  [create rule](checkout-lifecycle.md#create) and passes the absolute path in
  the brief. Never use
  `Agent(isolation: "worktree")`; it bases on the default branch, not the
  integrated `HEAD`.
- [OpenCode](https://opencode.ai/docs/agents): `build` is a primary agent, not
  a delegable subagent.
- [Pi](https://github.com/earendil-works/pi/tree/main/packages/coding-agent):
  no built-in subagent; inspect its delegation extension and agent
  definitions. A bare or non-resumable Pi cannot own a writer task.

## Worker checkout lifecycle

Apply these rules when worker checkouts exist; a solo run creates none and
retains its integration checkout. Follow the
[checkout lifecycle](checkout-lifecycle.md) for worker checkouts.


## Ownership boundaries

- Keep remote mutations with the controller unless the user explicitly grants
  another owner and repository instructions permit it. PR and tracker delivery
  are outside this workflow.
- Reuse each item owner for its repairs and follow-up checks. Do not split an
  item across agents or transfer it merely to clear a failed check.
- Read-only helpers may discover or check independently. They do not edit,
  commit, or replace an implementation owner.
- Never absorb another item's edits or pre-existing user changes into an
  owner's commit.
