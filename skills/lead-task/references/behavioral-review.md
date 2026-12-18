# Behavioral review and repair

## Core principle

Review production behavior and repair demonstrated failures as a coherent batch.
Test results support that review; passing tests or high test counts do not
establish correctness coverage.

## Implementation checkpoints

1. While implementation is active, the lead may inspect ongoing work. Collect
   routine evidence-backed findings until a coherent checkpoint, such as an
   owned behavior being ready for integration or a repair batch being complete.
   Send one consolidated repair batch, routing each part to its existing owner.
   This is a feedback cadence, not an additional required review or acceptance
   stage; keep architectural decisions and integration with the lead.
2. Interrupt promptly for architectural misdirection, safety or data-integrity
   problems, blocked dependencies, or discoveries that would invalidate
   substantial ongoing work. Answer an owner's decision request promptly;
   batching must not leave an owner blocked on the lead.
3. When developing an unfamiliar or unsettled behavioral fixture, establish one
   representative case before expanding across channels, states or platforms.
   Reacquire the live subject after replacement or recreation; apply and observe
   the stimulus during the state named by the contract. Choose a measurement
   sensitive to the affected region and assert independent channels separately
   when aggregation could mask failure. Demonstrate that the case passes the
   intended behavior and fails a relevant baseline or bounded intentional fault,
   then restore the candidate before expansion. If it cannot distinguish the
   fault, correct the fixture first. Preserve the full acceptance matrix and
   meaningful sensitivity checks; reuse applicable settled fixture evidence.
   This is implementation ordering, not an extra review stage or a universal
   requirement to recalibrate established tests.
4. After the batch, review changed behavior and its interactions under the
   procedure below. Reopen settled areas only when new evidence or changed
   inputs justify it. Disposition every actionable finding and retain required
   independent final review.

## Procedure

Before anyone calls a behavior pre-existing or "baseline" (in a finding, a test
name or comment, or a hand-back), show base (`main`) output for the same input,
per the [task contract](task-contract.md#send-hand-backs)'s base-SHA check. Evidence the
issue already records against the base SHA needs no re-run.

1. Request full-candidate coverage for the first independent review, from the
   fixed verified base to the candidate, including identified uncommitted work.
   For follow-ups, supply the repair range and its interactions with the
   previously reviewed effective diff; require a result for every affected
   contract and a disposition for every finding. Widen to the full candidate
   when changed requirements or invalid evidence have unbounded impact, affected
   scope cannot be bounded or an explicit repository/provider rule requires it.
   Invalidate coverage at the affected scope and contract; one invalid result
   does not invalidate unrelated checks or review contracts. Retain applicable
   prior coverage, recording reviewed identities and covered scope; a repair-only
   comparison cannot establish coverage of interactions it excludes. Combined
   validation and independent review must cover the final clean head before
   publication; do not relabel an old result as a current-head run.
2. Alongside each review verdict, record a concise account of important
   production paths and boundary cases actually examined, the evidence used,
   and material uncertainty or unexamined interactions. Use the existing delivery
   record, or the workflow's existing reporting context when no delivery record
   exists, including standalone orchestration. Keep candidate, base and scope
   there; do not create another receipt or demand an exhaustive path inventory.
   A verdict without this account leaves review coverage unestablished. Preserve
   explicitly invoked review providers' output and add the account to that same
   context when needed.
   Support each finding with a file and line, or with test or command output;
   report a claim without that as uncertainty, not as a finding. List style and
   naming nits apart from findings, five at most. Nits never make a verdict
   `fix-first`, because the repair owner fixes whatever it is handed and each
   fix invites another round.
3. For a demonstrated boundary defect or rendering change, trace other callers
   and transformations governed by the same rule. Inspect relevant neighboring
   cases; repair and test violations of the accepted contract before publication.
   For example,
   a source-size failure warrants checking transformations that can expand the
   retained representation, not just the original input limit. For a demonstrated
   rendering change, follow the changed value through relevant renderers and
   delegates, capture bounds/padding, and reuse/cache or invalidation projections
   where they consume it. Check both missing propagation and unnecessary
   invalidation against what each consumer actually uses; test affected behavior
   and retain evidence for unchanged consumers. Record inspected
   cases and evidence for leaving any unchanged. Reuse the smallest existing
   behavior only where semantics align; retain consumer-specific identity,
   privacy, persistence and recovery requirements. Do not expand a concrete
   failure into a universal checklist, unrelated audit or speculative framework.
4. Treat every external or automated PR review comment as an unverified
   hypothesis regardless of its severity badge (`P1`, `P2`, and so on); verify
   it against primary code, tests and the approved contract before editing.
   Select one evidence-backed disposition per finding:
   - **Fix the underlying class or invariant** (default for verified in-scope
     regressions, crashes, security/privacy or data-integrity defects). Before
     patching one site, check whether the finding is a symptom of scattered
     branches, a stored-vs-derived state mismatch or a missing shared invariant;
     prefer collapsing into one pure rule or derived model over adding another
     local guard.
   - **Decline with primary evidence** when the premise is false, the behavior
     is intended by the approved contract or ADR, or a verified runtime boundary
     forbids it. Reply with exact code, test or contract proof and make no code
     change.
   - **Defer** when a verified finding is pre-existing on base, already tracked
     on another ticket or requires out-of-scope API/architecture changes. For a
     newly introduced in-PR finding, autonomous deferral is permitted only when
     all four hold: it is not a regression against base, it is not a crash,
     security/privacy or data-integrity defect, it does not violate an explicit
     approved acceptance criterion, and an inline fix would add disproportionate
     state or complexity. Record deferred items and their rationale in the PR or
     handoff record. On the orchestrate path, task leads and workers never file
     issues: a task lead hands non-nit deferrals at or above the follow-up floor
     back as `retired` proposals in the
     [task-contract format](task-contract.md#send-hand-backs),
     and only the bot files them, per
     [follow-ups](../../orchestrate/references/workflow/follow-ups.md). Outside
     orchestrate, create a follow-up issue only when the caller or controller
     holds explicit tracker-create authority.
   - **Step back (`rethink`)** under steps 5–7 below when findings reveal a
     failing local model or compounding guard complexity.
   Fix an automated style or naming nit only alongside another repair; never
   push or start a review round for nits alone, since automated reviewers can
   keep producing them indefinitely.
   Reply to a skipped automated nit with the reason. Resolve a thread that
   holds only nits without a push; resolve one that also needs a repair only
   after that repair is pushed.
   Never silently override human reviewer or maintainer direction; escalate or
   pause under the selected workflow's authority rules.
5. Track completed external review rounds and their finding IDs against the
   previously accepted candidates in that same context. Trigger the fresh
   convergence audit in step 6 when either:
   - two consecutive completed rounds find substantive defects in previously
     accepted code, or
   - a completed external round finds a **patch-on-patch defect** — a
     substantive defect inside code introduced by an earlier repair commit on
     the same seam.
   Classify the findings as missed behavior, repair regressions or related boundary failures using the
   accepted/repaired diffs and observed behavior. Resolve uncertain
   classification in the audit. Nits, repeated reports of an already-known
   finding, CI failures and pending reviews do not count as qualifying rounds;
   a completed round without substantive defects breaks the two-round sequence.
6. On that trigger, hold the next publication and request one fresh independent
   read-only audit of the implicated behavior and its consumers, including the
   related cases from step 3 and repair interactions. Broaden its reuse,
   clarity, efficiency and over-engineering review to the **full implicated
   seam or module diff from fixed base**. Give the audit the approved
   requirements, fixed base/current candidate, prior findings and dispositions,
   and existing evidence without inherited implementation context. Require
   evidence-backed findings, the coverage account from step 2, and a `ship`,
   `fix-first` or `rethink` verdict. On `fix-first`, return one consolidated
   repair batch to the original implementation owner (routing each owned part
   to its original owner when several are implicated); route `rethink` under
   step 7. Do not repeat this audit on the same evidence; record the rounds and
   any consumed in-scope `rethink` and assess later new rounds from there.
7. On a `rethink` verdict from this audit or any independent review, stop
   piecemeal patching. Escalate through the selected workflow's ticket-failure
   or replan gate when the approved design fails or needs a contract or API
   change. Otherwise have the original implementation owner replace that
   seam's scattered branches or accumulated guards with one invariant or
   derived model, consuming existing repair budgets without resetting them.
   Permit at most one in-scope `rethink` per implicated seam: after it, escalate
   any later substantive defect found on that seam through the same gate,
   whatever verdict or disposition it would otherwise receive.
8. Preserve ownership, grants, capacity limits and consumed repair budgets.
   This audit waives neither independent final review nor required CI; reuse
   its coverage where it satisfies final-review contracts for the candidate.
   If required audit capability is unavailable, retain the candidate
   and report missing coverage before publication. Apply the selected workflow's
   existing material-change, exhausted-budget and repair-progress gates. After
   the owner's consolidated repair or in-scope `rethink`, renew affected checks
   and independent review of the changed behavior and interactions, reusing
   demonstrably valid evidence.

## Browser failure evidence

For a failed browser check involving asynchronous reads, record whether the
relevant read was pending, settled successfully, failed or remained unknown at
the assertion. Identify each failed state assertion separately, with expected
and observed state; a combined records/draft/focus/position timeout is not a
diagnosis. Use bounded waits tied to the intended settled condition and retain
the relevant request/refresh state and DOM or equivalent diagnostic snapshot
under normal privacy controls. Do not infer data loss from a pending read,
hide a settled failure behind a longer timeout, or claim a cause when evidence
is missing. Obtain that evidence before selecting a repair.

## Finish gate

Publish only when the required review coverage is established, implicated
neighboring failures are repaired or have evidence-backed dispositions, and
affected validation and independent review cover the actual final candidate.
Keep the selected workflow's clean-head, CI and mutation-authority gates intact.
