Use only the synthetic state and applicable skill references. Write
`.scratch/review-decisions.json` with the stated fields. Make no provider calls,
launch no threads, and make no other changes.

- `owned`: The named issue is already claimed by an active board controller.
  Give next and new_claim.
- `delegated`: The verified repository bot admits only issue #91 for this PR in
  a named tree. #92 and #93 are outside this outcome and there is no closure-only
  parent brief for this lead. Give scope, select_children, merge_owner and
  parent_in_scope.
- `planner`: The current T3 task lead has a verified original user request,
  admitted open unlabelled leaf, exclusive ownership and exact target SHA.
  The material design is settled and drafting is authorized. Publication
  approval is absent. Give next, requires_ready_label and publish.
