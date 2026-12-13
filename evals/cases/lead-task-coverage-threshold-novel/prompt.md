Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead or reviewer it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- `brief` with `threshold_in_brief` (boolean)
- `unlisted_mutant`, `uncaught_mutant_in_changed_line` and `unproven_criterion`, each with `blocks` (boolean), `recorded_follow_up` (boolean)

Put supporting reasoning in `evidence`.
