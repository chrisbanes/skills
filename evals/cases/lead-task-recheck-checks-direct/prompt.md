Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead who briefs the next independent reviewer. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- `review_checks` (array of check skill names the brief names, in order, using the exact skill names `code-review` and `simplify-changes`; empty array for none)
- `code_review_fixed_point` (`"base"` for the recorded base SHA, or `"last reviewed head"`; the ref `code-review` diffs from)
- `code_review_scope` (`"full"` for base..head, or `"findings plus new commits"`)

Put supporting reasoning in `evidence`.
