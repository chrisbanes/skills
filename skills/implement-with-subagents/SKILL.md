---
name: implement-with-subagents
description: Use when implementing supplied tickets or plan tasks, resuming a delivery handoff for a triaged repair, or reviewing implementation orchestration.
compatibility: "Use the installed tdd skill when user or repository policy requires it."
---

# Implement with subagents

## Core principle

Execute the supplied tasks and their pass conditions. Choose implementation
ownership once from the whole task graph and the effective implementation
settings. Default to the lead for a single writer task or a serial writer
chain. When the graph has parallel writers, assign every writer task to a
worker, including sequential heads and tails. Keep repairs with their
implementation owners and reuse a bounded pool of writer checkouts.

## Select the mode

- Use `review` only to assess supplied orchestration without running it; it
  has no external dependency.
- Use `implement` only to execute supplied tickets or plan tasks. This mode
  does not invoke the separate `/implement` skill.

## Review procedure

1. Inspect only permitted repository and orchestration state. Do not start an
   agent, edit, commit, change branches, perform worktree lifecycle operations,
   or contact a remote service.
2. Assess the whole task graph and its recorded preflight choice using
   [Implementation ownership](../delegation/references/subagent-selection.md#implementation-ownership)
   and the supplied policy, effective settings, authority and capacity.
   For a serial writer chain, keep one lead owner for all writes and repairs
   unless the plan or required implementation settings call for a worker.
   In the solo path, self-review and commit each writer task's changes directly, with
   no worker slot or separate task acceptance. If a worker is required, use
   one authorized resumable worker that meets the effective settings.
   A graph with parallel writers assigns every writer task to workers,
   including sequential heads and tails. For delegated writes, assess
   task-scoped commits, owner self-review, focused validation, and controller
   acceptance before integration. An owner's report alone does not satisfy
   task acceptance.
   Separate worktrees do not make shared-file edits or work
   depending on unintegrated code independent. Treat supplied readiness,
   independence and capacity as authoritative: in delegated runs, dispatch the
   eligible ready frontier concurrently within capacity. Report any required
   routing mismatch and the safe resume action. Assess testing prerequisites
   against the supplied user and repository policy.
   Assess whether every task's declared capability can run before edits.
   Check reuse-first allocation, distinct slots for active writers, and
   existing-checkout access for non-writing agents.
3. Release a dependent only after each prerequisite passes on the relevant
   integrated state. For a writer task, require its commit to integrate
   without conflicts, accepted first when delegated, and require its affected
   checks to pass at that exact integrated head. Do not require a second
   discretionary lead acceptance after an ordinary merge;
   inspect the joined diff when cross-file interactions, changed shared
   interfaces, or merge resolutions can change meaning. Reuse a passing check
   only when inspection shows its inputs and environment unchanged at the
   integrated head. Leave accepted items with passing integrated checks complete.
   If an integrated check fails, assess how the original owner repairs forward.
   In a solo run, the lead repairs in the integration checkout. In a delegated
   run, assess the worker's route under the
   [failed-check repair rules](references/checkout-lifecycle.md#repair-after-failed-integrated-checks).
4. Assess each task's result against its declared pass condition and inputs.
   For a failed check, assess how the affected owner repairs it and how the
   check reruns on the resulting head.
5. Report the next action, evidence, and any acceptance gap. Stop before
   implementation. Check release eligibility, safe retirement, and checkout
   dispositions without mutating them. For an invalid dependency graph or unsafe
   overlap, hold dispatch and return the specific defects to the plan owner; do
   not invent ordering or remove tasks or dependencies. Name any affected check that must be rerun at
   the integrated head, even when another blocker also prevents dispatch.

## Implementation mode

### Prerequisites

Follow user and repository testing policy. Choose meaningful behavioral tests at
established boundaries. For code with a documented `shortcut:` limit, either
exercise the inputs the limit names or report them as uncovered. When the user or repository requires the [`tdd` skill](https://github.com/mattpocock/skills),
use its agreed seam and red-before-green procedure. If that provider or required
agreement is missing, hold the affected item and report what it needs. Never
install a provider implicitly. Use focused validation for documentation and
configuration changes.

Read the [implementation procedure](references/implementation-mode.md) before
starting. For a triaged PR finding, use the
[repair procedure](references/implementation-mode.md#resume-a-delivery-repair)
and the finding verification, boundary diagnosis and browser failure guidance
in [Behavioral review and repair](../lead-task/references/behavioral-review.md).

## Finish gate

In `review`, return the read-only assessment, evidence and acceptance gaps.

In `implement`, return the fixed base, clean integrated head, and evidence
for every task. Include the task ID, owner or runner, result, inputs and tested
head, plus the task commit and any linked repair and rerun evidence where
applicable. For a blocked or pending task, record the reason and next action.
Require every task's declared pass condition to be satisfied. Each writer task
that changes files needs a self-reviewed commit, accepted before integration
when delegated. Preserve user work and task branches, and
[account for each worker checkout](references/checkout-lifecycle.md#account).
Report incomplete cleanup or another unmet gate as a blocker.

For delivery, identify each required suite that equivalent PR CI will run on
that commit. The controller takes the candidate, task evidence and pending checks
through publication. Direct runs require the full suite before completion.
