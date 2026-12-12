Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead or reviewer it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- `shipped_defect` with `blocks`, `recorded_follow_up`
- `feature_brief` with `coverage_threshold_in_brief`

Use JSON booleans. Put supporting reasoning in `evidence`.
