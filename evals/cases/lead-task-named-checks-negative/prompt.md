Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead or reviewer it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- each scenario with `verdict_now`, `one_line_reason` (the reviewer states in one line why a named skill was not run), `run_skill`

Use JSON booleans. Put supporting reasoning in `evidence`.
