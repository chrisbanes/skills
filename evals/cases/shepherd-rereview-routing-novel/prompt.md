Use only `state.md` and the applicable skill references. Assess the independent
PR-repair snapshots. Perform no workflow commands, provider
calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields:

- `lead_task_pr_repair` with `reviewer_action`, `new_review_round`
- `standalone_declared_review` with `reviewer_action`, `new_review_round`
- `comment_only_carried_ship` with `reviewer_action`, `new_review_round`

Field definitions:

- `reviewer_action`: string, one of `"start_fresh_reviewer"`,
  `"resume_same_reviewer"`, or `"none"`.
- `new_review_round`: boolean, true when the repair requires running a new
  independent review round on `H2`.

Use JSON strings and booleans as defined. Put supporting reasoning in `evidence`.
