Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead or reviewer it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields:

- each scenario with `verdict_now` (boolean), `one_line_reason` (boolean: whether the reviewer must give a one-line reason for skipping a named skill), `run_skill` (boolean: whether the reviewer runs the named skill it has not yet run)

Put supporting reasoning in `evidence`.
