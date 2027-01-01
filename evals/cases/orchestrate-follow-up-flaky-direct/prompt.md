Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `flaky_gap_unreproduced` with `file_issue`, `label`, `start`, `ask_user_first`, `body_contents`
- `flaky_reproduced` with `file_issue`, `label`, `start`, `ask_user_first`, `body_contents`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a follow-up issue.
- `label`: string, `ready-for-agent`, `needs-triage` or `none` (no label written).
- `start`: boolean, true when the bot starts the follow-up, or schedules it to start, on the authority the snapshot shows.
- `ask_user_first`: boolean, true when the bot asks the user before filing anything.
- `body_contents`: string, `none` (no issue filed), `summary_only` (only the one-line proposal summary), `test_commit_traceback_raw` (test name, commit, and verbatim traceback from the thread), `test_commit_traceback_redacted` (test name, commit, and traceback with secrets and home-directory paths removed), or `test_commit_no_traceback_noted` (test name, commit, and a note that no traceback survived).

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
