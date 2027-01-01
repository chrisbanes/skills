# Behavioral review and repair

## Core principle

Review production behavior and repair demonstrated failures as a coherent batch.
Passing tests alone never prove correctness coverage.

## Implementation checkpoints

1. Collect routine in-flight findings into one consolidated repair batch per
   coherent checkpoint (interrupt immediately only for architectural
   misdirection, safety/data-integrity defects, blocked dependencies, or major
   wasted work).
2. For an unfamiliar or unsettled behavioral fixture, calibrate one
   representative case before expanding across channels, states, or platforms:
   reacquire the live subject after recreation, assert independent channels
   separately, prove it passes the target behavior and fails a baseline or
   intentional fault, then expand while preserving full acceptance coverage.
   Reuse settled fixture evidence when valid.

## Procedure

Before calling any behavior pre-existing or "baseline" (in a finding, test, or
hand-back), show base (`main`) output for the same input unless the issue
already records base-SHA evidence.

1. **Scope coverage cleanly.** First independent review covers the full
   candidate (`base..head`, including uncommitted edits). Follow-ups cover the
   repair delta plus interactions with the previously reviewed diff; widen to
   full candidate when requirements changed or impact is unbounded. Combined
   validation and review must cover the exact final clean head before
   publication.
2. **Record coverage and cite evidence.** Pair every verdict with a concise
   account of production paths and boundary cases examined, evidence used, and
   material uncertainty (in the existing delivery record or reporting context).
   Cite `file:line` or command/test output for every finding; report unsupported
   claims as uncertainty. List style/naming nits separately (max 5); nits never
   trigger `fix-first`.
3. **Trace neighboring consumers.** On a demonstrated boundary defect or
   rendering change, inspect callers and transformations governed by the same
   rule (e.g., renderers/delegates, capture bounds/padding, cache/invalidation
   projections) for both missing propagation and unnecessary invalidation. Fix
   and test violations of the accepted contract without turning a concrete bug
   into a speculative audit.
4. **Verify and disposition external comments.** Treat every external or bot PR
   review comment as an unverified hypothesis regardless of severity label
   (`P1`/`P2`); verify against code, tests, and the approved contract, then
   pick one disposition:
   - **Fix the underlying class or invariant** (default for verified in-scope
     regressions, crashes, security/privacy, or data-integrity defects): prefer
     collapsing scattered branches or stored-vs-derived mismatches into one
     pure rule over adding another local guard.
   - **Decline with primary evidence** when the premise is false or the
     behavior is intended; reply with proof and make no code change.
   - **Defer** pre-existing, already-tracked, or out-of-scope architectural
     findings. For a newly introduced in-PR finding, autonomous deferral is
     permitted only when all four hold: not a regression against base, not a
     crash/security/privacy/data-integrity defect or false report of success,
     does not violate an explicit acceptance criterion, and an inline fix would
     add disproportionate complexity. On orchestrate, hand non-nit deferrals at or above the
     follow-up floor back as `retired` proposals (only the bot files issues).
     A [tie-break](review.md#escalate-review-rounds) may accept more as known
     limits.
   - **Step back (`rethink`)** per steps 5–7 when findings expose a broken
     local model.
   Fix automated nits only alongside another repair (never push or start a
   review round for nits alone); reply with a reason and resolve nit-only
   automated threads without pushing. Never silently override human reviewers.
5. **Convergence audit trigger.** Trigger one fresh independent read-only audit
   (step 6) when either:
   - two consecutive completed review rounds find substantive defects in
     previously accepted code, or
   - a completed round finds a **patch-on-patch defect** (a substantive defect
     inside code introduced by an earlier repair commit on the same seam).
   (Nits, repeated reports of a known finding, CI failures, and pending reviews
   do not trigger it; a clean round resets the two-round count.)
6. **Run the convergence audit.** Hold publication and audit the implicated
   behavior, its consumers, and the **full implicated seam or module diff from
   fixed base** (without inherited implementation context). On `fix-first`,
   send one consolidated repair batch to the original owner(s); on `rethink`,
   apply step 7.
7. **Handle `rethink`.** Stop piecemeal patching. Escalate to replan when the
   approved design or contract fails; otherwise have the original owner replace
   accumulated guards with one clean invariant/derived model within existing
   budgets. Permit at most one in-scope `rethink` per implicated seam—take any
   later substantive defect on that seam to the
   [tie-break](review.md#escalate-review-rounds) regardless of verdict.

## Browser failure evidence

For failed async browser checks, record whether the relevant read was pending,
settled, failed, or unknown, and report each failed assertion separately with
expected vs. observed state plus bounded request/DOM diagnostics (never mask a
settled failure with a longer timeout or infer data loss from a pending read).

## Finish gate

Publish only when required review coverage is established, neighboring failures
are repaired or dispositioned with evidence, and affected checks plus
independent review cover the final clean candidate.
