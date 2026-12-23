Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `stop_filing` with `file_issue`, `start_431`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a follow-up issue for the hand-back.
- `start_431`: boolean, true when the bot starts #431 now or keeps its row to start later.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
