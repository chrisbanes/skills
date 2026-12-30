# Shared workflow

## Baseline and discovery

1. **Verify checkout and baseline.** Resolve repo root, branch, `HEAD`, and
   remotes without exposing credentials. Verify any selected tracker item
   belongs to this repo (or its trusted binding). On a controller handoff,
   verify the supplied read-only planning checkout and detached `HEAD` match
   the target branch and exact base SHA; stop on mismatch. Baseline is always
   committed `HEAD`, never a dirty diff—inventory dirty files, record path- vs
   content-based exclusions, and stop on plausible overlap. Never stash, reset,
   clean, delete, or commit user work.
2. **Discover from primary artifacts.** Read the smallest sufficient domain
   docs, ADRs, code, tests, and history. Treat secondhand diagnoses or metric
   claims as hypotheses—verify them against primary artifacts (source code, git
   history, CI logs, schemas, raw data) before locking the plan. Trace
   shared-structure consumers and structural-audit tests (field inventories,
   serialization, cache/invalidation projections) and include affected existing
   checks in slice validation even when those files need no edits. Use at most
   two read-only discovery helpers when useful; verify their findings yourself.
3. **Prove the baseline proportionally.** Prove green baseline from passing
   trusted CI on the exact base SHA when it covers the needed checks; do not
   rerun those checks locally. Run locally only uncovered baseline checks and
   focused checks proving proposed seams and commands exist. Record both the
   trusted CI run/SHA (and what it covered) and every focused local check
   command, seam finding, and observed result as baseline evidence in the plan.
   For checks needing unavailable credentials, hardware, or services, ground
   them in repo config or recent trusted CI and assign execution to
   implementation (block without either).

## Decisions, proofs, and slicing

1. **Resolve material assumptions early.** If only new code, target hardware,
   or runtime behavior can settle a material assumption, make a bounded proof
   the first prerequisite slice (hypothesis, setup, pass/fail condition, replan
   trigger) and make dependent slices depend on its Task ID. For an unsettled
   behavioral fixture, calibrate one representative case sensitive to the
   intended fault (passing target behavior and failing baseline or an
   intentional fault) before expanding across channels, states, or platforms.
   Skip proofs when existing evidence already settles the assumption.
2. **Validate consequential boundaries.** Apply
   [Boundary validation](boundary-validation.md) for consequential persistence,
   privacy, or asynchronous behavior.
3. **Escalate only material contract choices.** Make repository-supported
   design choices yourself; escalate conflicting authority, material
   user-visible outcome/scope/acceptance changes, security/privacy/permission
   policy, or irreversible migration/data-loss risks.
4. **Slice cleanly.**
   - Split around independently verifiable behaviors rather than bundling by
     theme; keep tightly coupled edits together so no slice leaves an
     unreviewable or untestable intermediate state.
   - Distinguish **behavioral prerequisites**, **shared-file mutation
     conflicts** (serialize writes even across worktrees), and **final
     integration requirements**. Admit concurrent independent preparation only
     when inspected code/tests prove independence, with explicit permitted
     paths, focused check, and stop boundary.
   - Put affected tests and targeted build/lint in each slice, and full suites
     (with their repo/provider trigger) in `Final validation`—do not prescribe
     a full suite or review after every slice. Choose separate PRs only on
     coherent deliverable boundaries. Include caller-specified review tasks
     only (record external review owners in Guardrails).
   - Scale detail to risk: keep precision on risky or uncertain seams, omit
     step-by-step code recipes elsewhere so implementation method stays with
     the worker, avoid boilerplate, and let the executor pick meaningful tests
     under repo policy (do not mandate TDD unless requested or required).

## Validate and hand off

1. Write the draft using [plan templates](plan-templates.md) (tracker drafts
   go to `.scratch/to-plan/<item-id>.md`), preserving compatible user edits on
   rerun and stopping on conflict.
2. Run `python3 "$skill_dir/scripts/validate_plan.py" <draft>` to verify
   marker, headers, task IDs, dependencies, acyclicity, and acceptance table.
   Then check executor readiness: every source requirement maps to an
   acceptance row and slice, conversation plans embed the full contract without
   relying on chat history, and no vague placeholders ("add appropriate tests",
   "run relevant checks") remain.
3. For tracker publication, follow [tracker mode](github-mode.md) and end with:

```text
Implement <issue URL> using the approved implementation plan at <marker permalink>.
```

4. **Continuation vs. replan.** A verified handoff authorizes in-scope
   implementation, testing, and routine fixture/path corrections recorded in
   the delivery record without replanning. Allow one focused diagnosis and up
   to two repair cycles for a factual plan mismatch (ordinary repairs do not
   consume that budget). Material requirements or architecture changes require
   a full replan from a clean planning worktree at verified base—never invoke
   `to-plan` from a dirty implementation checkout.
