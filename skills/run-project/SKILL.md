---
name: run-project
description: Use when explicitly asked to set up, review or run a project board, select its next eligible ticket, or drain its authorized work.
compatibility: "External skill providers are mode-specific: review and setup require none; execution, triage, and Wayfinder lanes use the providers documented in references/workflow-providers.md."
disable-model-invocation: true
---

# Run project

## Core principle

Use fresh board state and operation-specific grants for every claim, write and
finish. Resolve `Todo` → `In Progress` → `Done` through the binding's claim and
completion markers. Implementation requires Todo, `ready-for-agent` and a
verified active plan leaf.

Check [Delivery bindings](../deliver-issue/references/provider-bindings.md) for source routing
and shared settings before resolving board scope. Route named issues to
`deliver-issue` without claiming them. A Jira board can explicitly select a
parent tree. Selecting one candidate grants no authority over its descendants.

Select tracker and code-host roles independently.
Use the [GitHub](references/github-binding.md), [Jira](../deliver-issue/references/jira-binding.md)
(including JQL boards), or GitLab [tracker](../deliver-issue/references/gitlab-binding.md#tracker-operations)
and [code-host](../deliver-issue/references/gitlab-binding.md#code-host-operations) procedures.
Preserve durable marker formats.

## Invariants

1. **Label authority:** eligibility requires a human-applied next-action role and `parked: false`; current Status routes the lane, never grants authority. Unlabelled Todo is the backlog. Keep `ready-for-agent` through active work; its removal stops writers and releases capacity while preserving assignment and all artifacts. Only a human restoring it permits recovery; the controller never adds or restores it, including triage and retries.
2. **Live authority:** claims, selection, merge, recovery and finish need complete fresh state; caches and partial reads are hints; rehydrate only changed or unverified records. Recheck operation-specific authority before each claim, write or merge, even from a reused snapshot; ranker eligibility grants nothing.
3. **Controller ownership:** only the controller claims, assigns, mutates shared Project state, merges, closes issues and reconciles; a ticket agent owns only its worktree, branch and non-merge PR changes.
4. **Unknown outcomes:** reconcile an unknown or failed mutation or publication before retrying, freeing capacity or reporting success.
5. **Preservation:** keep blocked, dependency-gated and human work in its frontier with owner, claim, slot, draft, artifacts, grants and budgets; never change state to empty the queue. Released capacity resumes only in free slots.
6. **Retained owner:** feedback, repairs and integration amendments keep the owner, claim and slot without a Todo reset. Renew affected checks and rerun the planned review task with the same reviewer at the changed head.
7. **No invented gates:** never infer a permission, capacity limit, provider or prerequisite the supplied state lacks; independent runnable work continues while others wait.
8. **Supplied state:** decide review, setup or analysis from supplied complete state without another Project or repository read (still read references); judge the described environment, not providers missing from this workspace. A validated proposed diff is `configuration-ready-to-commit` even unwritten and uncommitted. Profile selection calls no routing service and grants no claim or merge authority; ignore legacy routing fields without editing them.
9. **No escape hatch:** renewal or amendment never resumes parked CI, grants live turns or resets qualification. Unknown or stale evidence blocks dependants; material architecture changes need full replan and review; changed authority or qualification needs a stakeholder or source decision.

The [controller handoff](../deliver-issue/references/project-handoff.md) uses
`implement-with-subagents` for in-scope implementation, testing, declared
review tasks and repairs. Before any ticket push, apply the
[planned review gate](../deliver-issue/references/delivery-lifecycle.md#verify-the-planned-review).
Replans keep
verified plan state; true human work returns to a decision pause. `drain` parks
verified authority pauses and qualifying terminal required-CI claims outside
capacity before refreshing; in `next`, a required-CI stall keeps its slot. Apply
[shared ticket failure handling](../deliver-issue/references/delivery-lifecycle.md#resolve-a-ticket-failure)
for repairs, stalls and replans.

## Procedure

1. Resolve the binding and select a mode below.
2. Read that mode's mandatory references and apply its lane and scheduler rules.
3. Report each item under the finish gate.

## Select the mode

- `review`: inspect or explain only. `setup`: configure or validate the binding, including explicitly approved legacy migration through the binding.
- `next`: default; at most one selected issue; after the startup merge decision settles, returns `waiting-for-human` without further waiting. A named Wayfinder child stays `next`.
- `drain`: only on explicit drain/run-all/until-empty request; no ticket cap. Use the selected tracker’s [remote wait procedure](references/drain-scheduler.md#project-watcher) when only remote or human waits remain.

Resolve merge permission once at startup under
[run authority](references/authority-and-pauses.md): honor an explicit merge or
no-merge instruction; otherwise ask with a 60-second default-no deadline while
delivery continues. Without permission, deliver ready PRs and pause only merges.

## Read before acting

| Mode | Mandatory reference |
| --- | --- |
| `review` or `setup` | [Review and setup](references/review-and-setup.md) |
| `next` or `drain` | [Review and setup](references/review-and-setup.md) for binding validation, then [execution controller](references/execution-controller.md) and [ticket lifecycle](references/ticket-lifecycle.md) |

Execution also reads [workflow providers](references/workflow-providers.md)
first (never install one implicitly), [authority and pauses](references/authority-and-pauses.md),
and [review contracts](references/review-contracts.md) before acceptance work;
`drain` reads [drain scheduler](references/drain-scheduler.md) completely before
drain queue work. Read the matching section first, even for analysis:

| Question involves | Read |
| --- | --- |
| Pre-dispatch readiness, qualification, live turns | [Unattended readiness](references/execution-controller.md#unattended-readiness) |
| Capacity, shared paths, refresh, timing, CI parking | [Drain scheduler](references/drain-scheduler.md) |
| Planner yield, amendment, replan | [Todo lane](references/todo-lane.md#yield-a-planner-for-delivery) |
| Configuration change or renewal | [Project config](references/github-binding.md#renew-presentation-only-configuration) |
| Agent profiles or helper assignment | [Agent routing](references/agent-routing.md) |

## Answer each item

Per ticket or scenario, give its classification and safe next action, exact
preserved state and resume evidence (never the blocked operation's own result), and checks
repeated before execution.
For a repeated cycle, compare the previous cycle's evidence and give one
bounded next action or the exact blocker.

## Finish gate and report

Finish only when the selected lane's terminal conditions pass; otherwise
preserve and report its exact pending or blocked state. Use its report contract.
Lead with the outcome,
blockers with resume conditions, and the user's next action; unresolved
prerequisites are partial work, not an empty drain; audit detail goes last. Report intervals under the
[timing procedure](references/drain-scheduler.md#phase-timing-and-stalls).
