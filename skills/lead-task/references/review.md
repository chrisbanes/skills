# Review checks

Require independent behavioral review for every candidate; configured checks
add review lenses. The owner is the task lead (task-lead path) or the bot
(worker path).

## Commission candidate review

Include a distinct review task in every planning prompt or delivery brief,
dependent on integrated code and pre-push checks, linking
[behavioral review](behavioral-review.md), [carry `ship`](#carry-ship), and
[round escalation](#escalate-review-rounds). Gate push, publication, and
acceptance on `ship` at (or validly carried to) the exact final clean head.

## Plan the review

1. **Select the reviewer** via [`delegation`](../../delegation/SKILL.md)
   (prefer another provider; fall back to the worker's provider/model when
   unavailable without holding review; hold only if no independent route
   exists). On the task-lead path the lead starts the reviewer
   ([owner-started](#start-through-the-owner)); on the worker path the worker
   starts it unless runtime rules require owner relay. Take open model/effort
   fields from the chosen provider's correctness-review row (a provider name
   alone never permits the strongest tier without `delegation`'s stated
   justification; honor explicit user model pins). Record provider, model,
   effort, and row/exception in task state.
2. **Brief the reviewer** with the original request (by accessible raw pointer,
   or verbatim quote if unreadable—never a lead paraphrase), approved
   acceptance criteria, `AGENTS.md` (sole checklist when `Review checks: none`),
   effective check skills, read-only review worktree, base SHA, reviewed SHA,
   candidate branch name, base..head diff, check evidence, and (for named
   issues) plan/review-task ID and prior dispositions. Exclude the worker's
   account and lead framing, praise, or "just verify X" nudges so the review
   starts cold.
   - **Further delegation:** grant configured check skills read-only subagents
     (no remote writes, no nesting) in round 1 and broad rechecks; keep nesting
     off on narrow rechecks unless a check genuinely requires it. Ask helpers
     to be titled `🔍 <task ID> | <check>`.
   - **Completion notification:** instruct the reviewer to send its one-line
     notification (task ID, round, verdict, reviewed SHA) as a tool call first
     when finishing (never after a long final report); full report stays in the
     reviewer's thread.
   - **Scoping:** fast-path or test-only diffs get one reviewer with at most
     two check skills. For test-coverage work, state from round 1 that only an
     unproven acceptance criterion or a real defect in shipped code blocks
     (non-nit coverage gaps become `retired` proposals). With
     `Review rigor: proportional`, reserve exhaustive crash/edge-case scrutiny
     for durable state, external effects, and auth/privacy; treat ordinary
     UI/CLI/early flows as ship-and-learn (block on broken acceptance criteria,
     crashes, regressions, or security/privacy/data-integrity defects).

## Run the review

1. Verify `HEAD` equals the reviewed SHA, branch matches if specified, and
   `git status --porcelain` is clean (ignored caches are fine). Stay strictly
   read-only; hold on verification failure.
2. Resolve each named check skill in its named package first, then across
   namespaces, running in report-only mode without mutating the checkout:
   - Default `code-review` (`mattpocock-skills`, using the brief's fixed point;
     built-in `/code-review` does not count as an installed match—fall back to
     built-in at `high` effort only after verifying the candidate branch points
     to the reviewed SHA, or manual check if both are missing).
   - [`simplify-changes`](../../simplify-changes/SKILL.md) (`chrisbanes-skills`
     on `base..head`) only when named in the brief.
   Run every named check before returning a verdict (skip only optional or
   clearly inapplicable checks with a one-line reason; disclose any fallback).
3. Run [behavioral review](behavioral-review.md) yourself regardless of
   configured checks, re-verify `HEAD` still equals the reviewed SHA and the
   worktree stays clean, and return a SHA-bound `ship`, `fix-first`, or
   `rethink` verdict with coverage and evidence.

## Record the verdict and recheck repairs

1. Record reviewer handles and send them on the next gate hand-back. Wait for
   the runtime's completion signal, then read the verdict once from the
   reviewer's own thread (the notification alone is not the verdict; do not
   re-poll). Treat an uninspected or unsupported fallback review as a failed
   launch and re-run fresh.
2. Start a fresh independent reviewer for each repair recheck, re-routing narrow
   fix-verification checks via [`delegation`](../../delegation/SKILL.md). With
   default `Review checks`, later rounds run `code-review` only (never
   `simplify-changes`) scoped to prior findings and commits since the last
   reviewed head (widen to `base..head` if edits touch outside prior findings
   or history diverged). On comment/doc-only repairs, check
   [Carry `ship`](#carry-ship) first.
3. Once a round's verdict is recorded, settle its thread and retire its
   checkout per [reviewer checkouts](#retire-reviewer-checkouts) immediately
   unless it shares another live thread's checkout (`shared` or matching path,
   settled at task retire).

## Carry `ship`

A comment-only or doc-only repair on the same base needs no new review round:

1. Run `python3 <lead-task dir>/scripts/carry_ship.py <ship head> <head>`
   ([script](../scripts/carry_ship.py)).
2. Exit `0` carries `ship` directly. Exit `3` requires inspecting each listed
   line in full context and carrying only if none is config, inside a
   string/heredoc/block comment, or a tool-read directive. Any other exit or
   doubt runs a normal review round.

Record both SHAs, paths, and script output in task state. The bot verifies the
original `ship` and reruns the check before merge; a carried `ship` is not a
review round.

## Retire reviewer checkouts

Reviewer checkouts hold no delivered work: treat one as safe to retire under
[checkout lifecycle](../../implement-with-subagents/references/checkout-lifecycle.md#retire)
when it is unlocked, has no modified/staged tracked files, has its verdict
recorded in task state, and `HEAD` equals its reviewed SHA (retain and report
otherwise; skip `shared` entries).

## Start through the owner

1. Worker commits locally, runs local checks, sends
   `<id> review-request: head <SHA>, checks <state>`, and waits before pushing.
2. Owner verifies the clean head/evidence, briefs and launches the fresh
   reviewer, and relays the verified verdict via
   [message delivery](../../orchestrate/references/workflow/message-delivery.md).
3. Worker owns repairs and re-requests review. After a repair, run affected
   checks (plus docs checks when docs changed); run full required checks once
   on the final pushed candidate (deferring to PR CI only when
   [equivalent coverage](issue-delivery.md#hand-off-implementation) is proven).

## Escalate review rounds

Run up to **3 counted rounds** per task (or per post-tie-break cycle) without a
tie-break. Rounds after a `ship` (PR feedback, rebase) count too; failed
launches (including no-inspection verdicts), carried `ship`, and convergence
audits do not. On a route failure or usage limit, send `<id> env:` and relaunch
per [usage-limit reroute](task-contract.md#reroute-a-usage-limit).

A tie-break agent settles review deadlocks, so the user is not asked to referee
them. Hold push and run one instead of another round on:

- an open **dispute** (worker or lead disagrees with an unwithdrawn finding), at
  any round,
- a **repeated finding** (same defect returns after a claimed fix), at any
  round, or
- a current head still without `ship` after 3 counted rounds (including after
  later PR-feedback repairs).

At any of these points, and at any later step of a tie-break, ask the user
(`needs you`) and keep push held instead when:

- a finding at issue is or may be data loss or corruption, a false report of
  success, or a security or privacy defect,
- no tie-break route is reachable, or
- the [decision rule](decisions.md#take-reversible-choices) requires it,
  including for what the tie-break decides (such as a replan that widens scope).

If a round finds a **patch-on-patch defect** (substantive defect in earlier
repair code on the same seam) with no open dispute/repeat, hold repair and run
the [behavioral review](behavioral-review.md#procedure) step 6 convergence
audit first: route its findings with the round's findings (on `fix-first`/`ship`),
or go to the tie-break on `rethink` / unsettled rule.

To run a tie-break:

1. Launch a fresh, read-only independent tie-break agent (neither worker nor
   prior reviewer) using `delegation`'s conflicting-evidence row, with original
   request, acceptance criteria, base/head, all reviewer threads/verdicts, and
   the evidence behind any dispute.
2. Act on its decision without asking, and record it in
   [`self_decisions`](decisions.md#record-self-taken-decisions):
   - **A:** one uncounted final round on the findings it says to repair. Give
     that reviewer the findings it dismissed (with evidence) or accepted as
     known limits, which do not block its verdict; it still has to return
     `ship`. If it does not, take **B**.
   - **B:** ship the best reviewed head that already has `ship` (reset branch
     if needed) and defer remaining findings per
     [behavioral review](behavioral-review.md#procedure) step 4 or as known
     limits (hand non-nit deferrals back as `retired` proposals). Unavailable
     if no head has `ship` or a remaining finding may not be a known limit.
   - **C** (first tie-break only): rethink and replan. Take it when B is
     unavailable.
3. A **known limit** is a finding the tie-break leaves unfixed although it fails
   the Defer rule (a regression or crash included). It is never data loss or
   corruption, a false report of success, a security or privacy defect, or an
   unmet acceptance criterion. List known limits in the PR body and `retired`
   proposals.
4. The first tie-break resets the 3-round counter (after C, or for post-B/post-A
   feedback rounds). Later ones choose only A or B and reset nothing, so review
   ends. A failed final round never goes to another tie-break; when no option
   is left, ask the user.
