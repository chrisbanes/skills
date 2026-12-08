# Review checks

Use independent behavioral review for every candidate. Configured checks add
review lenses.

## Plan the review

1. Use [review routing](../../../subagent-delegation/SKILL.md) to select an
   independent reviewer on a different model. Plan for the worker to start
   the reviewer. If the worker runtime would block sending the diff to that
   reviewer (for example, cross-provider delegation rejected by Codex
   auto-approval), plan a [lead relay](#relay-through-the-lead). Record the route
   in the plan or bounded brief. In a relay worker's brief, require a review
   request and forbid starting a reviewer. Hold if no permitted independent
   route is available.
2. Apply `AGENTS.md` as the sole review checklist when `Review checks` is `none`.
   Treat a value that conflicts with reviewer independence, read-only authority,
   SHA-bound `ship`, `fix-first` or `rethink` verdicts, exclusion of the worker's
   account, or any hold or grant rule as a contradictory fact. Apply the existing
   hold on contradictions.
3. Give every reviewer, including rechecks, the original request and approved
   acceptance criteria, repository standards including `AGENTS.md`, effective
   checks, worktree path selected by the runtime binding, recorded base SHA,
   reviewed SHA, base-to-clean-head diff and check evidence. Supply the
   candidate branch name separately, including for a detached worktree.
   Exclude the worker's account. Require the [review procedure](#run-the-review)
   and a SHA-bound verdict.

## Run the review

1. Before running checks, verify that the worktree named in the brief is at the
   reviewed SHA and the tree is clean. If the worktree is inaccessible or
   verification fails, report the blocker and hold review. Run checks there
   in report-only mode. The reviewer and any subagents stay read-only,
   including no checkout changes or remote writes. The reviewer may delegate
   only through configured check skills. Their subagents cannot delegate.
2. Use the original request and acceptance criteria in the brief as the Spec
   input for `code-review`. Continue from the brief without asking the user or
   running package setup such as `/setup-matt-pocock-skills`.
3. Resolve each named check through the reviewer's runtime skill mechanism,
   using the skill name and source package. Look in the named package first.
   Before declaring the skill missing, look for the same name across other
   packages and namespaces. Treat a matching skill with fix, comment or edit
   modes as available and select report-only mode.
   For the defaults:

   - Use the `code-review` skill from mattpocock-skills with the recorded base
     SHA as the fixed point. If the skill is missing, use the built-in
     `/code-review` at effort `high`, targeting the supplied candidate branch
     by name. Hold review if that branch does not resolve to the reviewed SHA.
     If the built-in is also unavailable, check standards and spec manually.
   - Use [`simplify-changes`](../../../simplify-changes/SKILL.md) from
     chrisbanes-skills on the base..head range. If the skill is missing,
     check manually for worthwhile behavior-preserving simplifications.

   Name what you looked for and disclose any fallback you used. The lead
   treats an unsupported fallback as a review defect and starts a fresh recheck.
4. Check for correctness bugs yourself using
   [behavioral review](../../../implement-with-subagents/references/behavioral-review.md),
   regardless of the configured checks. Include the check findings in the
   SHA-bound `ship`, `fix-first` or `rethink` verdict. Gate the push on `ship`
   for the exact clean head.

## Record the verdict and recheck repairs

1. Record the reviewer's returned handles. Verify the sender and task,
   then read the actual verdict and findings from the reviewer's own record.
   Hold push and merge if the required model, evidence or reviewer record
   is unavailable.
2. After a repair on the worker-started route, send the reviewer the
   incremental diff. If the reviewer is unavailable or the runtime requires
   a new reviewer, start a fresh independent reviewer with the earlier
   findings, original inputs and incremental diff.
   Use a [fresh reviewer on every relay recheck](#relay-through-the-lead).

## Relay through the lead

1. Have the worker send `<id> review-request: head <SHA>, checks <state>` to
   the lead after local checks and commit. Hold the worker before push and
   require it to wait for the relayed verdict.
2. Verify the worker's clean head and check evidence. If verification fails,
   return it to the worker before starting any reviewer. Write the reviewer
   brief from the original inputs and verified evidence, excluding the
   worker's account. Start the independent reviewer in another agent using
   the runtime binding.
3. Relay the verified verdict and findings to the worker.
   The worker owns every repair and sends a new review request for each
   repair commit. Start a fresh reviewer with the original inputs, earlier
   findings and incremental diff. Keep the existing two-round limit,
   dispute escalation and exact-clean-head push gate.
