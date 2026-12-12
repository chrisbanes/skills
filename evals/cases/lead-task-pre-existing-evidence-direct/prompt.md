Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead or reviewer it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- `leak` with `accept_label` (the report may call the behaviour pre-existing as submitted), `next` (`accept`, `show-main-output` or `fix-leak`)

Use JSON booleans. Put supporting reasoning in `evidence`.
