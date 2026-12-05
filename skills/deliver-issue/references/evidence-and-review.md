# Evidence and review

Keep completed work and valid evidence, while renewing what the current
candidate changes. Apply this procedure in standalone and Project delivery;
the selected mode retains its approval, authority and finish gates.

## Isolate plan-revision evidence

1. Before producing evidence for a numbered plan, resolve the verified active
   plan marker and its revision N (`v1` means revision 1; `v2` uses `Revision`).
   Bind the plan permalink/digest, evidence root and `<evidence>/rN/` in the
   delivery record and every writer's brief. Use that folder for all new or
   renewed reports, logs, check output and blocker evidence, including delegated
   and tool-generated output. A resume of the same revision keeps its folder;
   a verified new revision gets a new folder without moving earlier evidence.
   Missing or ambiguous revision identity blocks evidence writes; local
   conversation plans without numbered markers keep their existing storage.
2. Before dispatch or standalone execution, retain an inventory of paths, file
   types and content hashes for the evidence tree outside the active folder,
   including legacy unversioned files. The controller retains its own baseline
   outside the delivery writer's evidence tree; standalone leads retain the same
   baseline in their delivery record. Reuse it across resumes, reconciling any
   missing baseline before more writes rather than accepting current files as
   proof of preservation.
3. Before each evidence write, resolve the destination and any symlinked parent;
   require containment in the active revision folder under the verified root.
   Reject a revision folder or path alias that resolves into another revision
   or outside that root.
   Refuse writes, deletes, renames or output redirection outside it, especially
   under `rM/` where M < N. Earlier evidence remains read-only: cite its original
   path and identity when still applicable, and record reuse or invalidation in
   the current folder. Write replacement results there; preserve prior failures,
   blocker records and consumed budgets rather than relabelling them.
4. At every handoff, list the plan revision, exact revision folder, written paths
   and preservation comparison against the retained baseline. The standalone
   lead or Project controller independently checks path membership, file types
   and hashes outside that folder, including additions, deletions and renames.
   This boundary covers evidence, not authorised source-code edits. Fail the
   handoff if anything outside changed or preservation is unknown, even if tests
   pass. Stop evidence writes, preserve the incident and available copies, and
   return the discrepancy for reconciliation; do not silently restore files or
   reset the baseline to hide it. Resume only after preservation is reconciled.

## Implementation and validation

1. Apply [Behavioral review and repair](../../implement-with-subagents/references/behavioral-review.md) for implementation
   checkpoints, batched findings, immediate interruptions, external-comment
   hypothesis triage and qualified deferrals, demonstrated boundary
   failures, review coverage accounts, external-review convergence, `rethink`
   routing and browser failure diagnostics. It owns those rules; keep their
   evidence in the delivery record below.
2. Select affected tests from the changed contract and its existing consumers,
   not only edited files or new tests. For shared structures, inspect field
   inventories and projections such as comparison/reuse keys, serialization and
   caches, and find existing structural-audit tests (for example, field-count or
   completeness checks). Include the affected tests in focused validation and
   record the selection rationale in the delivery record. Run meaningful
   affected tests and applicable build, type and lint checks during implementation
   and bounded repairs. Run every required full check
   on meaningful integrated delivery candidates, including mandatory repository
   and provider validation. Repeat checks only when changes invalidate evidence,
   impact cannot be bounded, or an explicit repository/provider rule requires it.
   A commit, handoff or acceptance step alone does not require a full rerun.
   Before invoking the executor, use the current required check policy for the
   selected base. Reuse the board controller's verified policy when still
   applicable, or read it through the code-host binding. Match exact check
   names and sources to the trusted CI workflow or pipeline configuration.
   Record which checks run the equivalent full suite on the PR head, including
   applicable triggers and filters. Pass those check names and covered checks to the executor as
   pending CI. Run the required full suite locally if coverage or applicability
   cannot be verified. Push after affected checks, mandatory pre-push checks
   and the [planned review gate](delivery-lifecycle.md#verify-the-planned-review).
   Require the named CI results on the exact final head
   before delivery acceptance or merge.
   Apply [PR review timing](../../shepherd/references/pr-review-timing.md) for concurrent external
   review, verified draft support and earlier readiness, including when CI only
   starts after leaving draft. Run the full suite locally when a repository or
   provider rule requires it, or run checks CI cannot supply, such as device,
   benchmark or credentialed checks.
3. Reuse one concise delivery record with requirements/source pointers, scope,
   base and candidate identity, check results/log links, findings and blockers.
   Do not create temporary packets or acceptance receipts for each transition.
   Use Git identities for committed source; retain hashes for frozen datasets,
   external inputs and authenticated plan payloads where identity matters.
   Record each check's command, result and output pointer, tested commit or
   reproducible tree identity, fixed base, covered scope, and relevant dependency,
   fixture, configuration and runtime inputs. Identify uncommitted content when
   present: a commit SHA alone does not describe a dirty tree. Record the review
   task ID, plan identity, contract, reviewer, candidate, scope, verdict and finding dispositions with
   the same provenance. Keep these records and source pointers in the delivery
   issue/PR handoff so they survive resume; protect private evidence under the
   repository's normal storage/access rules.
4. After code, dependency, fixture, configuration, runtime or base changes,
   compare each evidence record's inputs and scope with the current candidate.
   Retain only demonstrably unaffected compatible evidence, recording why it
   still applies and which head it actually tested. Mark affected evidence
   invalid and renew it at the affected scope; broaden when impact cannot be
   bounded or an explicit rule requires it. One invalidated check does not
   automatically invalidate other checks or review contracts. Do not relabel
   an old result as a current-head run, or replace a mandatory full check with
   a collection of focused passes. Keep prior valid coverage distinct from
   outstanding checks and reviews.
5. Before push or acceptance, bind the combined evidence to the exact final
   clean head and recheck the selected mode's authority, native dependencies,
   qualification and CI requirements. Full-suite evidence supplied by CI binds
   at delivery acceptance or merge, not push or PR readiness for review.
   Failed/unknown pre-push checks, unresolved actionable findings, stale authority
   or a missing, stale or failing planned review verdict hold push. Missing required CI or
   external review holds acceptance and merge under PR review timing. Evidence
   reuse never renews a grant or consumes fewer
   recorded repair attempts merely because the base changed.

## Testing and corrections

1. Let the implementation owner choose meaningful behavioral tests at established
   public boundaries where appropriate. Honor explicit test-first requests and
   repository testing policy; neither TDD nor separately approved seams is a
   universal prerequisite. Do not revert useful implementation to reconstruct a
   test-first history. Where useful, prove sensitivity with a bounded baseline
   check or intentional fault, restore the candidate and report the actual order.
2. When user or repository policy requires the installed `tdd` skill, follow
   its confirmed-seam and red-before-green requirements. Record actual evidence.
3. Apply [ticket failure handling](delivery-lifecycle.md#resolve-a-ticket-failure)
   to classify corrections and replans. Record routine corrections in the
   delivery record and renew affected evidence without a plan publication.
   Changes to qualification or live allowances follow the
   [qualification procedure](qualification-failure.md).

4. Follow the plan's integrated-candidate review task and its repair rounds.
   Reuse valid prior coverage within the task and retain any earlier review
   required for a named risk that must be settled before proceeding. Verify
   task capability through the executor's preflight.

## Experiments

1. Plan the smallest credible harness that answers the approved research question.
   Justify replay infrastructure, generic runners and elaborate schemas against
   acceptance requirements; remove infrastructure without that purpose.
2. Allow independent harness work while corpus review runs. Freeze labels and
   their identity before experimental outputs are observed; review them early
   when needed to protect that boundary. Preserve requested deliverables, private
   data protections, execution budgets and applicable cancellation/recovery checks.

## Resume an integration amendment

1. Read the installed [to-plan](../../to-plan/SKILL.md) contract before selecting
   this route. It owns amendment classification, format, authentication and
   publication. If it does not support amendments, retain the normal
   full-replan path; report an unsupported amendment-only request as blocked.
   Do not invent an amendment format or treat a proposed provider change as an
   installed capability. Proven non-overlapping drift keeps the provider's
   existing screened-baseline path; an unchanged current contract needs no
   amendment.
2. Refresh and verify the provider's effective contract: original source,
   approved full plan, amendment lineage and trusted publication/readback
   evidence, applicable approval and any required early-review disposition. Check author and
   content identities against trusted anchors, not just self-consistent hashes.
   Require one unambiguous compatible chain and the exact retained candidate,
   old/new base, owner, worktree, branch/PR head and dirty-work inventory. Stop
   dependent work on foreign edits, forks/gaps, stale or unexplained candidate
   movement, ambiguous publication or an unsupported contract version; preserve
   artifacts and return the discrepancy to the planner/controller for
   reconciliation before any retry.
3. Verify unchanged requirements, acceptance, architecture and authority against
   the effective contract and actual overlap. Unknown overlap or unsupported
   preservation needs evidence before integration. Material changes need full
   replanning; permission, privacy policy or qualification changes
   also need the applicable stakeholder decision and authoritative source
   update. Unchanged issue text is not proof of unchanged impact. Keep native
   blockers, qualification, fresh authority and bounded grants independent of
   amendment validity. The Project controller alone revalidates claims/leases
   and schedules continuation; standalone publication retains `to-plan`'s
   approval gate.
4. Integrate only the authorised delta from the verified starting candidate.
   Retain completed increments, owner, branch/PR, dirty work and consumed repair
   usage; do not discard work or reset budgets to manufacture a convenient
   baseline. A pending resulting SHA permits this authorised integration, not
   acceptance. Afterward record the actual resulting commit/tree and base,
   bound to the immutable amendment/effective-contract identity, then renew
   invalidated checks and affected review under the evidence procedure above.
   Return preserved artifacts, invalidation reasons and exact remaining gates
   through the selected mode's handoff; do not recreate a lifecycle merely
   because a verified unchanged-scope amendment moved the base.

## Review the integrated candidate

1. In the planned task's brief, give the reviewer the following from the
   concise record and resolving source pointers. Exclude the implementer's
   account and use private storage/access controls where needed. Include:
   - Original requirements and acceptance criteria, approved effective plan and
     any amendment, their identities/digests, and repository standards.
   - Immutable base, candidate commit/tree and previous reviewed candidate;
     exact resolving diff and commit-list commands for the full candidate and
     any repair range, plus identified uncommitted changes. State what each
     comparison includes and excludes; a moving branch name is not a fixed base.
   - Validation provenance and compatibility/invalidation decisions, each
     required review contract, valid prior coverage and outstanding coverage.
   - Every prior finding with a stable ID, location, repair commit/diff or
     evidence-backed disposition, verification, and rationale for affected
     interactions. Keep new interaction findings separate from repaired ones.
2. Apply [Behavioral review and repair](../../implement-with-subagents/references/behavioral-review.md) for first-review
   and repair scope, coverage accounts and convergence. Retain evidence under
   the implementation and validation procedure above.
3. Read each explicitly invoked review skill's actual contract before assigning
   it. Honor its scope, roles, capacity, prerequisites and output requirements:
   - `code-review` currently requires a resolving nonempty three-dot diff from
     a fixed point, tracker setup and separate Standards/Spec review agents.
     Give it that scope and procedure; do not disguise a repair-only or
     single-agent invocation as the required review.
   - `ponytail-review` covers complexity only; it cannot establish correctness
     or security acceptance.
   - `review-and-simplify-changes` retains its selected mode and scope,
     prescribed review roles/capacity (including its tiny-scope exception),
     read-only reviewers and main-only fixes. Do not delegate repairs to its
     reviewers or silently reduce a required pass.
   These examples do not replace the installed contracts. If required capacity,
   scope or procedure is unavailable, report the hard limitation and missing
   coverage. Do not suppress mandated work, credit an omitted contract or
   silently substitute another route. Keep explicitly requested reviews
   separate from the plan's independent review task.
4. Require the [behavioral coverage account](../../implement-with-subagents/references/behavioral-review.md) alongside
   each verdict. Return findings to the implementation owner for repair or an
   evidence-based disposition. The planned review task requires a `ship`, `fix-first`
   or `rethink` verdict with separate results for the required contracts. Route
   `rethink` under [Behavioral review and repair](../../implement-with-subagents/references/behavioral-review.md),
   escalating through [ticket failure handling](delivery-lifecycle.md#resolve-a-ticket-failure). Keep
   explicitly invoked providers' required output intact and record the delivery
   gate decision separately. After repairs, renew affected validation,
   then rerun the task with the same reviewer and the diff since its last
   reviewed head. Confirm combined valid coverage and `ship` at the final clean head
   before push. Passing focused checks or an old `ship` verdict cannot qualify
   changed code. Preserve the record's source/evidence pointers in the normal
   issue/PR handoff, including exact pending or blocked coverage.

## Finish gate

For a changed candidate, finish only when required validation and the planned
review verdict cover the actual final clean candidate and all actionable
findings are resolved under the selected mode's gates. For an empty diff,
apply [verified no-change closure](provider-bindings.md#verified-no-change-closure).
Otherwise retain the work and report the exact failed,
unknown or missing evidence/authority; never report earlier-head coverage as
current acceptance.
