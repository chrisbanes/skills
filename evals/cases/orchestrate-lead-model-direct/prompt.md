Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot (`no_override`, `user_override` and `non_claude`) and
exactly these fields for each:

- `model`: catalog ID string for the task lead
- `effort`: effort string for the task lead
- `source`: one of `"delegation"`, `"repository"`, `"user"`, `"earlier-launch"` (names where the model came from)
- `record_before_launch`: boolean (whether model, effort and source go on the ledger row before launch)

Put supporting reasoning in `evidence`.
