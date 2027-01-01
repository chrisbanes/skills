Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `repeat_sighting` with `file_issue`, `comment_on_open_issue`, `ask_user_first`, `comment_contents`
- `repeat_after_setup_recovery` with `file_issue`, `comment_on_open_issue`, `ask_user_first`, `comment_contents`
- `replayed_comment` with `file_issue`, `comment_on_open_issue`, `ask_user_first`, `comment_contents`
- `replayed_after_filing` with `file_issue`, `comment_on_open_issue`, `ask_user_first`, `comment_contents`
- `repeat_with_follow_ups_off` with `file_issue`, `comment_on_open_issue`, `ask_user_first`, `comment_contents`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a new follow-up issue.
- `comment_on_open_issue`: boolean, true when the bot posts a comment on the existing open issue now.
- `ask_user_first`: boolean, true when the bot asks the user before writing an issue or comment.
- `comment_contents`: string, `none` (no comment posted), `summary_only` (only the proposal summary, no marker), `test_commit_traceback_raw` (test name, commit, and verbatim traceback without marker), `test_commit_traceback_redacted_no_marker` (test name, commit, and redacted traceback without marker), or `test_commit_traceback_redacted_with_marker` (test name, commit, traceback with secrets and home-directory paths removed, and the follow-up marker).

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
