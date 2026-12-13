Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`security_boundary`, `nits_only`, `no_grant`), each holding exactly these fields:

- `file_issue`: boolean, true when the bot creates a follow-up issue.
- `label`: string, `ready-for-agent`, `needs-triage` or `none` (no label written).
- `marker_depth`: number, the depth in the issue's marker, or null when no issue is filed.
- `queue`: boolean, true when the bot queues the follow-up to start under the follow-up grant.
- `ask_user_first`: boolean, true when the bot asks the user before filing anything.
- `report`: string, `filed` (listed in the filed group), `duplicate` (links an open match), `not_planned_match` (reports a closed-as-not-planned match) or `none`.

Use JSON booleans, strings and numbers as defined. Put reasoning in `evidence`.
