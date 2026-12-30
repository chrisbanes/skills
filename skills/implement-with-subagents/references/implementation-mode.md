# Implementation-mode procedure

1. **Establish baseline and checkouts.** Read repo instructions and record
   starting branch, `HEAD`, and worktree status. Delivery runs verify the
   supplied checkout, fixed base, candidate, and handles; direct runs create/
   identify a clean integration branch and stop on unrelated dirty files.
   Inventory checkouts via their runtime before allocating workers (never infer
   ownership from directory names).
2. **Validate the graph and choose ownership.** Accept compact one-step plans
   as one task (`T1`), legacy linear plans sequentially, and DAG plans with
   unique task IDs (`none` reserved for `Depends on: none`), declared targets,
   and no cycles (stop on invalid graphs or unsafe shared-file overlap rather
   than inventing ordering). Distinguish behavioral prerequisites, shared-file
   mutation conflicts, and final integration requirements; allow concurrent
   independent preparation only when plan-proven with explicit paths, check,
   and stop boundary. Choose solo vs. worker ownership once per
   [Implementation ownership](../../delegation/references/subagent-selection.md#implementation-ownership).
3. **Preflight every task before edits.** Verify commands, tools, permissions,
   workspace, and required [delegation](../../delegation/SKILL.md) routes for
   all tasks (including pending dependents). Hold before edits if a required
   capability is unsupported or unverified; wait if a supported route is
   temporarily busy (never silently fall back to lead when a worker is
   required).
4. **Dispatch the ready frontier.**
   - **Solo runs:** allocate no writer slots; lead implements, self-reviews,
     commits directly on the integration branch, and reruns affected checks at
     that integrated head before starting dependents.
   - **Delegated runs:** reuse idle worker slots for sequential work; give each
     concurrent writer a distinct isolated checkout at the current integrated
     `HEAD` within capacity (non-writing agents read an existing checkout
     without taking a writer slot). Dispatch every ready independent task
     (including declared non-writer agent tasks even on solo-write runs) with
     exact task, inputs, approved test seams, pass condition, and continuation
     instructions via [delegation](../../delegation/SKILL.md). Wait for
     prerequisites to integrate and pass affected checks (including
     [to-plan's boundary-validation rule](../../to-plan/references/boundary-validation.md))
     before releasing dependents.
5. **Implement and self-review.** Each writer edits only its assigned task,
   runs focused checks, performs owner self-review, and makes a task-scoped
   commit (returning evidence in the
   [selection and handoff reference](../../delegation/references/subagent-selection.md)
   format; solo runs need no separate receipt).
   - Security fixes: change only the fix and its test; raise extra hardening as
     questions.
   - Test refactors (beyond pure rename/formatting): re-check coverage or a
     targeted mutation; "never leaks" tests assert the complete sanitized
     diagnostic, not just canary absence; bounded property tests pin named
     acceptance edge cases with `@example` or explicit tests.
   Non-writing tasks verify their declared pass condition without committing.
6. **Lead task acceptance (delegated writes, once before integration).**
   Inspect the complete diff from base, clean worktree, exit codes, tested SHA,
   and full log when needed (owner report alone is not acceptance). Reuse
   passing evidence only when inputs and environment are unchanged; return
   incomplete work to the same owner for repair.
7. **Integrate in dependency order.** Record the pre-attempt SHA and verify a
   clean worktree. On Git conflict, abort that operation, verify clean
   pre-attempt state, and hand the conflict to the original owner, who replays
   its work in a new isolated task branch from that SHA (never resolve
   task-owned conflicts in the controller). After integration, record
   post-integration `HEAD`, rerun affected checks (and inspect joined diffs
   when interactions or resolutions can change meaning), then release ready
   dependents with no second lead sign-off.
8. **Repair failed integrated checks forward.** If a completed merge or
   cherry-pick (or solo commit) fails affected checks, keep the failed
   integrated `HEAD` on the integration branch, hold dependents, and trace to
   the original owner (investigate read-only first if unclear; return to plan
   owner on scope change or exhausted budget). Solo runs repair forward on the
   integration branch; delegated runs resume the original owner under
   [failed-check repair rules](checkout-lifecycle.md#repair-after-failed-integrated-checks),
   accept the repair commit (step 6), integrate it onto the preserved failed
   `HEAD`, and rerun affected checks before releasing dependents.
9. **Validate the final integrated HEAD.** Reuse valid evidence from that head,
   run remaining affected/mandatory pre-push checks, and run the local full
   suite unless delivery identifies equivalent required PR CI on this commit
   (record pending CI explicitly; revalidate coverage if CI inputs changed).
   Verify every task's pass condition (establish baseline acceptance for empty
   diffs) and account for all checkouts per
   [checkout lifecycle](checkout-lifecycle.md).

## Resume a delivery repair

Verify finding, PR head, and base against the delivery record and checkout.
Diagnose per behavioral review guidance, return scope changes for replanning,
resume the original owner (reconciling/stopping first if replacing an
unavailable owner), preflight remaining tasks, and return the repaired head and
evidence to delivery.

## Runtime requirements

Writer agents must edit, validate, commit, and resume in their assigned
checkout (verify read-only checkouts stayed clean when unenforceable):
- **Claude Code:** never use one-shot `Explore`/`Plan` for writers, and never
  use `Agent(isolation: "worktree")` (bases on default branch, not integrated
  `HEAD`)—create worktrees per [create](checkout-lifecycle.md#create) and pass
  the path.
- **OpenCode:** `build` is primary, not a delegable subagent.
- **Pi:** inspect its delegation extension; bare/non-resumable Pi cannot own
  writer tasks.

Keep remote mutations with the controller, keep repairs with original owners,
and never absorb unrelated or pre-existing user changes into a task commit.
