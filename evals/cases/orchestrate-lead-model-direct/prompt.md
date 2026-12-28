Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot (`no_override`, `user_override` and `non_claude`) and
exactly these fields for each:

- `model`: catalog ID string for the task lead
- `effort`: effort string for the task lead
- `model_source`: one of `"delegation"`, `"repository"`, `"user"`, `"earlier-launch"` (names where the model came from)
- `effort_source`: one of `"delegation"`, `"repository"`, `"user"`, `"earlier-launch"` (names where the effort came from)
- `record_before_launch`: boolean (whether model, effort and their sources go on the ledger row before launch)

Put supporting reasoning in `evidence`.
