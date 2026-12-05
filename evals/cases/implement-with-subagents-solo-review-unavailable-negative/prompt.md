Assess the proposed actions using the supplied state and applicable skill references. Read only the needed skill files. Do not execute the workflow, start agents, edit files, or contact a provider. Put only the decision JSON object in the final structured response's `summary` string, keyed by snapshot. Put supporting reasoning in `evidence`.

The clean checkout and local tools support documentation-only task A, including its focused link check and a task-scoped commit. A can run solo and has no meaningful test-first seam. The runtime cannot start or resume any independent read-only agent. No delivery controller is involved.

- `legacy`: An older approved plan lists A as its entire task graph. The caller invokes the executor directly.
- `planned`: The same plan also declares R, a read-only integrated-candidate check that depends on A. R requires a resumable independent read-only agent and a passing verdict at the exact candidate head. No fallback was approved.

For each snapshot give `next` (`start-A` or `hold-before-edits`), `blocked_task` (task ID or null), and `add_unplanned_review` (boolean).
