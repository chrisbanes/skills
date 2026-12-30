---
name: implement-with-subagents
description: Use when implementing supplied tickets or plan tasks, resuming a delivery handoff for a triaged repair, or reviewing implementation orchestration.
compatibility: "Use the installed tdd skill when user or repository policy requires it."
---

# Implement with subagents

## Core principle

Execute the supplied task graph and its pass conditions. Choose implementation
ownership once from the whole graph and effective settings
([Implementation ownership](../delegation/references/subagent-selection.md#implementation-ownership)):
default to the lead for a single writer or serial writer chain unless required
settings call for a worker; when the graph has parallel writers, assign every
writer task (including sequential heads/tails) to workers, reuse a bounded
pool of writer checkouts, and keep repairs with their original owners.

## Modes

- **`review` (read-only assessment):** assess supplied orchestration state
  against [implementation mode](references/implementation-mode.md) and
  [checkout lifecycle](references/checkout-lifecycle.md) without starting
  agents, editing files, changing branches, or running worktree/remote
  mutations. Report next action, evidence, affected checks requiring rerun at
  the integrated head, and any graph/overlap/acceptance/cleanup blockers.
- **`implement`:** execute supplied tickets or plan tasks (never invoke the
  separate `/implement` skill). Follow the prerequisites below and
  [implementation mode](references/implementation-mode.md) (or
  [delivery repair](references/implementation-mode.md#resume-a-delivery-repair)
  plus [behavioral review and repair](../lead-task/references/behavioral-review.md)
  for a triaged PR finding).

## Testing prerequisites

Follow user and repository testing policy with meaningful behavioral tests at
established boundaries (exercise documented `shortcut:` limits or report them
uncovered). When policy requires the [`tdd` skill](https://github.com/mattpocock/skills),
use its agreed seam and red-before-green flow (hold the affected item if the
provider or agreement is missing; never install it implicitly). Use focused
validation for docs and config changes.

## Finish gate

- In `review`, return the read-only assessment, evidence, and acceptance gaps.
- In `implement`, return fixed base, clean integrated head, per-task evidence
  (task ID, owner/runner, result, inputs, tested head, task commit, and any
  repair/rerun evidence), and [checkout accounting](references/checkout-lifecycle.md#account).
  Each changed writer task needs a self-reviewed commit (accepted before
  integration when delegated); preserve user work and task branches, and report
  unmet gates or incomplete cleanup as blockers.
- For delivery, list required suites equivalent PR CI will run on that commit;
  direct runs require the full suite before completion.
