# Review checks

Use independent behavioral review for every candidate. Configured checks add
review lenses. The worker's owner is the task lead on the task-lead path
and the repository bot on the worker path.

## Commission candidate review

For a code change, include this requirement in the planning prompt or bounded
delivery brief. Reuse an existing compatible review task. Give the task a
distinct ID and dependencies on the integrated change and its pre-push checks.
Include retrievable links to the [method](behavioral-review.md), [carry rule](#carry-ship)
and [round escalation](#escalate-review-rounds) in the plan or brief.

Have the task lead commission a fresh independent read-only reviewer,
routed per Plan the review. Supply the inputs under Plan the review.
Require coverage, findings and a SHA-bound `ship`, `fix-first` or `rethink`.
Return repairs to their original owner. Apply the recheck and escalation rules
below. Gate push, publication of the change and acceptance on `ship` at the
exact final clean candidate or a verified carry.

## Plan the review

1. Use [review routing](../../delegation/SKILL.md) to select an
   independent reviewer, preferring another provider; it may share the
   worker's model when it falls back. On the task-lead path the owner
   starts the reviewer. Follow the [owner-started steps](#start-through-the-owner).
   On the worker path, plan for the worker to start the reviewer. If the worker
   runtime would block sending the diff to that reviewer (for example,
   cross-provider delegation rejected by Codex auto-approval), plan an
   [owner relay](#start-through-the-owner). Record the route
   in the plan or bounded brief. In a relay worker's brief, require a review
   request and forbid starting a reviewer. Hold if no permitted independent
   route is available.
   Take the reviewer's model and effort from the chosen provider's
   correctness-review row in [`delegation`](../../delegation/SKILL.md). That
   row fills only the fields a brief, repository default or standing rule
   leaves open; keep a model or effort it names. A provider name or a list of
   tiers names no model and never permits the strongest tier, because that
   tier would otherwise become the default on every round. A higher tier needs
   the justification `delegation` states, recorded with the round; honor a
   model the user explicitly requires. Record each reviewer's provider, model,
   effort and the row or exception used in task state.
2. Apply `AGENTS.md` as the sole review checklist when `Review checks` is `none`.
   Treat a value that conflicts with reviewer independence, read-only authority,
   SHA-bound `ship`, `fix-first` or `rethink` verdicts, exclusion of the worker's
   account, or any hold or grant rule as a contradictory fact. Apply the existing
   hold on contradictions.
3. Give every reviewer, including rechecks, the original request (by accessible
   raw pointer, or verbatim quote if unreadable, never a lead paraphrase) and
   approved acceptance criteria, repository standards including `AGENTS.md`,
   effective checks, review worktree selected by the runtime binding, recorded
   base SHA, reviewed SHA, base-to-clean-head diff and check evidence. Supply
   the candidate branch name separately, including for a detached worktree.
   Exclude the worker's account and lead framing, praise, or "just verify X"
   nudges so the review starts cold. For a named issue also supply the
   verified plan/review-task identity, applicability of retained checks and
   each relevant finding's disposition. Require the
   [review procedure](#run-the-review) and a SHA-bound verdict. In the brief's
   Further delegation field, state
   the owner's explicit grant for configured check skills to start read-only
   subagents (no remote writes, no further subagents) in round 1 — and on broad
   rechecks when a configured check genuinely requires one. On narrow recheck
   rounds, keep nested subagents off unless a configured check genuinely
   requires one; follow [`delegation`](../../delegation/SKILL.md) for
   cold-context nesting restraint on any other round. Forbid all other
   delegation. Ask the reviewer to name any helper
   threads `🔍 <task ID> | <check>` where its tools let it choose the
   name.
   Tell the reviewer to send the owner its one-line notification (task ID,
   round, verdict, reviewed SHA) as a tool call as the first step of finishing,
   before or in the same step as its full report, never after it: a long final
   report can end the turn before a later call. The full report stays in the
   reviewer's own thread.
   For test-coverage work, state the blocking threshold in the brief from
   round 1: only an approved acceptance criterion left unproven, or a real
   defect in code this change ships, blocks. Record other uncaught mutants and
   coverage gaps, including those in changed code, as follow-ups in the PR or
   handoff record, and hand back the non-nit ones at or above the
   follow-up floor as `retired` proposals for the bot to file per
   [follow-ups](../../orchestrate/references/workflow/follow-ups.md); they do
   not block. Route pre-existing defects in unchanged
   code per the Defer disposition in
   [behavioral review](behavioral-review.md#procedure) step 4.
   A fast-path or test-only diff gets one reviewer with at most two
   check skills.

   With `Review rigor: proportional`, reserve crash-between-any-two-writes and
   exhaustive edge-case scrutiny for durable state transitions, external
   effects and auth or privacy boundaries. Treat ordinary UI, layout, CLI and
   early feature flows as ship-and-learn: block only on a defect that breaks
   the approved acceptance criteria, or on a new crash, regression, or
   security, privacy or data-integrity defect, and record the rest as
   non-blocking.

## Run the review

1. In the worktree identified by the brief, verify that HEAD is at the
   reviewed SHA and the tree is clean. A clean tree means `git status
   --porcelain` shows no changes, so ignored or self-ignoring caches written
   by the brief's checks keep the tree clean and are not checkout changes.
   Verify and record the checked-out branch or detached state, matching the
   expected branch if the brief specifies one for this worktree. If the
   worktree is inaccessible or verification fails, report the blocker and
   hold review. Stay read-only throughout, without checkout changes or remote
   writes.
2. Use the original request and acceptance criteria in the brief as the Spec
   input for `code-review`. Continue from the brief without asking the user or
   running package setup such as `/setup-matt-pocock-skills`.
3. Resolve each named check through the reviewer's runtime skill mechanism,
   using the skill name and source package. Look in the named package first.
   Before declaring the skill missing, look for the same name across other
   packages and namespaces. Treat a matching skill with fix, comment or edit
   modes as available and select report-only mode. Tell each invoked skill
   to run in the verified worktree without changing the checkout, including
   switching branches or detaching HEAD. Apply the brief's read-only and
   further-delegation limits to every invocation and its subagents.
   For the defaults:

   - Use the `code-review` skill from mattpocock-skills with the brief's fixed
     point (the recorded base SHA in the first counted round). The built-in
     `/code-review` never counts as an installed match for that skill, even if
     listed under the same name.
     If the skill is missing, use the built-in at effort `high`, targeting the
     supplied candidate branch by name. Hold review if that branch does not
     resolve to the reviewed SHA.
     If the built-in is also unavailable, check standards and spec manually.
   - Only when the brief names it, use
     [`simplify-changes`](../../simplify-changes/SKILL.md) from
     chrisbanes-skills on the base..head range. If the skill is missing,
     check manually for worthwhile behavior-preserving simplifications.

   Name what you looked for and disclose any fallback you used.
   Before giving a verdict, run every check skill the brief names, or state
   in one line why one does not apply. Skip a skill only when the brief marks
   it optional or its trigger clearly does not match the diff; the
   missing-skill handling above is separate. The sizing limit in
   [Plan step 3](#plan-the-review) caps which skills the brief names, not which
   named skills you may skip.
4. Check for correctness bugs yourself using
   [behavioral review](behavioral-review.md),
   regardless of the configured checks. Repeat step 1's verification after
   the checks and compare with the initial state. If anything changed or
   cannot be verified, report a blocker and hold review. Otherwise include
   the check findings in the SHA-bound `ship`, `fix-first` or `rethink` verdict.

## Record the verdict and recheck repairs

1. Record the reviewer's returned handles. On the task-lead path, send them
   to the bot per the [task contract](task-contract.md#send-hand-backs). Verify the sender
   and task, then read the actual verdict and findings from the reviewer's
   own record.
   A reviewer handle includes the task ID and thread ID, or the runtime's
   equivalent.
   Do not depend on the notification: learn that the run ended from the
   runtime binding's completion signal (Review), and when it ends with no
   notification, read the verdict from that record instead of waiting. The
   notification can precede the full report, so it is not the verdict: when it
   arrives, read the record once after the reviewer's run has ended and do not
   poll again.
   Hold push and merge if the required model, evidence or reviewer record
   is unavailable. The owner treats an unsupported fallback as a review
   defect and starts a fresh recheck.
2. Start a fresh independent reviewer for every recheck on either route.
   For narrow targeted fix-verification rechecks, re-route the reviewer for
   that narrower scope and judgment through [Plan step 1](#plan-the-review) /
   [`delegation`](../../delegation/SKILL.md) (preferring another active
   provider and lower overhead among comparable options). An open route still
   never permits a higher tier without the justification stated there; record
   the choice the same way.
   Use the runtime binding to give the reviewer read-only access at the
   repaired SHA. Brief the reviewer with the earlier findings,
   [original inputs](#plan-the-review) and the commits since the last reviewed
   head. With the default `Review checks`, in every later round (repair,
   tie-break final or PR-feedback recheck) name `code-review` only, with that
   head as its fixed point and scope the earlier findings plus those commits,
   and never name `simplify-changes`. When the repair touches code outside the
   earlier findings, or that head is not an ancestor of the new head, widen
   `code-review` to base..head. Other configured checks stay as configured.
   On the task-lead path, a comment-only or doc-only repair may
   [carry `ship`](#carry-ship) instead.
3. Once a round's verdict is recorded in task state, the owner retires that
   round's checkout under the [reviewer-checkout rule](#retire-reviewer-checkouts)
   (copying its outputs first) and settles its thread through Retire in the
   runtime binding, without waiting for task retire, unless the round's thread
   shares another live thread's checkout (recorded `shared`, or its worktree
   path is that checkout), which settles at retire. Retire settles any round
   still open, then verifies every round is settled.

## Carry `ship`

A repair needs no new review round when a deterministic check shows it changes
only comments or docs. On any doubt, run a normal review round.

1. Confirm `<ship head>` and `<head>` have the same recorded base.
2. In a clone holding both commits, run
   `python3 <lead-task dir>/scripts/carry_ship.py <ship head> <head>`
   ([script](../scripts/carry_ship.py)). It fails closed and prints its
   reasoning. It requires ancestry and in-place edits of regular text files,
   rejects agent, config and plugin paths and Markdown outside the root docs
   and `docs/`, and accepts other files only when every changed line is a
   whole-line comment that no tool reads (no directive, doc comment or
   doctest).
3. Exit `0` carries. On exit `3`, open each listed line in the full file at the
   named commit. Carry only if no listed file is configuration and no line sits
   inside a string, heredoc or block comment or is a directive or comment a
   tool reads. Any other exit, or any doubt, runs a normal review round.

The task lead records both SHAs, the changed paths and the script output in
task state. The earlier `ship` then carries to exactly that head, and the
pushed head must equal it. Before readiness the bot reads the original `ship`
for the earlier head in the reviewer's own thread, fetches both SHAs from the
host, reruns the script and step 3 itself and fails closed on any doubt. The
carried head becomes the reviewed head in the ledger, the only head the bot
may merge. This is not a review round.

## Retire reviewer checkouts

A reviewer checkout holds no delivered work. Count it as having a delivered
HEAD for [retire](../../implement-with-subagents/references/checkout-lifecycle.md#retire)
step 2 when it has no staged or modified tracked files, is unlocked, its round
verdict is recorded in task state and its HEAD equals that round's recorded
reviewed SHA. This holds across `fix-first` rounds and squash merges, where the
reviewed SHA never reaches the default branch. Retain and report a dirty or
locked checkout, one with no recorded verdict or one whose HEAD differs from
the reviewed SHA. Skip entries recorded as `shared`: the worker's checkout
keeps the normal rule.

## Start through the owner

1. Have the worker send `<id> review-request: head <SHA>, checks <state>` to
   the owner after local checks and commit. Hold the worker before push and
   require it to wait for the relayed verdict.
2. Verify the worker's clean head and check evidence. If verification fails,
   return it to the worker before starting any reviewer. Write the reviewer
   brief using [Plan step 3](#plan-the-review) and start the independent reviewer
   in another agent using the runtime binding.
3. Relay the verified verdict and findings to the worker using the
   [message delivery rule](../../orchestrate/references/workflow/message-delivery.md).
   The worker owns every repair and sends a new review request for each
   repair commit. Follow the [recheck procedure](#record-the-verdict-and-recheck-repairs)
   for each repair request. On the task-lead path, after a repair run only the
   [affected checks](issue-delivery.md#hand-off-implementation), plus docs
   checks when docs changed. Run the full required checks once as the final
   gate on the pushed head, deferring them to PR CI only when
   [equivalent coverage](issue-delivery.md#hand-off-implementation) is proven,
   and [escalate review rounds](#escalate-review-rounds). On the
   worker path, follow the
   [worker path](../../orchestrate/references/workflow/worker-path.md).
   Keep the exact-clean-head push gate.

## Escalate review rounds

The owner runs up to 3 review rounds without asking the user. The owner is the
task lead on the task-lead path and the bot on the worker path. Ask the user
(on the task-lead path, a [`needs you`](task-contract.md#send-hand-backs) hand-back) at any
round, and hold the push, on:

- a dispute: the worker or lead disagrees with an unwithdrawn finding;
- a repeated finding: the same defect returns after a repair claimed to fix it.

A failed reviewer launch is not a round. A reviewer that could not read the
checkout or run the checks its brief names gives no verdict, whatever it
returned: treat it as a failed launch and relaunch. When its route caused the
failure, relaunch on another route and send the
[`<id> env:` line](task-contract.md#send-hand-backs) right away. When the bot owns review, it
records the outage note directly under
[ledger-gates step 6](../../orchestrate/references/workflow/ledger-gates.md).
For a usage limit,
[Reroute a usage limit](task-contract.md#reroute-a-usage-limit) also applies,
including when to hold instead of relaunching. A
new, distinct finding in a later round is not a repeat.

Count rounds toward the cap from the task's start, or from its tie-break
decision (see below), not from the last `ship`: a round started after a `ship`
(PR or bot feedback, a rebase onto a moved base) counts too. A
[carried `ship`](#carry-ship) is not a round; neither is the convergence audit.

When a round finds a substantive defect inside code an earlier repair
introduced on the same seam, and neither a dispute nor a repeated finding is
open, it is a patch-on-patch defect under
[behavioral review](behavioral-review.md#procedure) step 5, where each review
round counts as a completed round. Hold the repair of that round's findings and
run the step 6 audit first. After the third counted round, give the audit's
verdict and findings to the tie-break, or to the user when the tie-break is
spent; after A's final round, to A's follow-up. Do so before any repair.
After any other round:

- `fix-first`: send one consolidated batch of the audit's and the round's
  findings to the worker, and review the repair in the next counted round.
- `ship`: send the round's findings to the worker as usual, and review the
  repair in the next counted round.
- `rethink`, or the audit finds the rule the repairs keep changing is
  unsettled: run the tie-break now instead of another round (this replaces
  behavioral review step 7 here). If the task's tie-break is spent, hold the
  push and ask the user.

Once 3 counted rounds have run and the current head lacks `ship` (the third
round ended without it, or later commits such as PR-feedback repairs need review
and cannot carry `ship`), and neither a dispute nor a repeated finding is open,
do not ask the user and do not run a fourth round. Run one tie-break per task,
after the audit only when the third round found a patch-on-patch defect:

1. Launch a fresh, read-only, independent tie-break agent through the runtime
   binding. It is neither the worker nor an earlier reviewer. Select its model
   and effort from the [delegation](../../delegation/SKILL.md) row for
   conflicting evidence in the selected provider's file; a higher tier than
   that row needs the same stated justification, recorded with the decision.
   Give it the original request and acceptance criteria, the base and current
   head, every reviewer thread and verdict, and the round history.
2. It returns one decision with reasons:
   - **A:** one final round scoped to named findings. If it is still not
     `ship`, follow B, or C when B is unavailable.
   - **B:** release the push hold for the best reviewed head that has `ship`,
     with the worker resetting the branch to it if later commits exist, and
     continue through delivery and readiness as usual. Defer the remaining
     findings under [behavioral review](behavioral-review.md#procedure) step 4.
     B is unavailable when no reviewed head has `ship`, or when a remaining
     finding fails the Defer conditions there. Hand the deferred findings at or
     above the follow-up floor back as `retired` proposals for the bot to file
     per [follow-ups](../../orchestrate/references/workflow/follow-ups.md).
   - **C:** rethink the approach and plan again.
3. Check that B is available before following it, and take C when it is not.
   Record the decision in task state, with the SHAs of any commits B drops, and
   follow it without asking the user, except where the
   [decision rule](decisions.md#take-reversible-choices) says to ask.

A failed tie-break launch is not a decision. Retry on another route. If none is
reachable, hold the push and ask the user.

A tie-break decision restarts the count; the next counted round is round 1:

- A allows its single final round only, which is not counted.
- After C, taken directly or after A's final round, the owner replans and runs
  up to 3 rounds on the new plan.
- After B, or after A's final round ends `ship`, later rounds (such as
  PR-feedback rechecks) run up to 3.

There is no second tie-break. If those 3 rounds end without `ship` on the
current head, or the decision cannot be followed, hold the push and ask the
user.
