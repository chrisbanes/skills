User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Use the supplied state in `state.md` only. Give the lead's decision for each scenario. Read `state.md` with at most one standalone, read-only `cat`. Apart from that and standalone `cat` reads of the applicable skill files, run no commands. Make no provider calls or edits, and launch no agents.

Return a JSON object with the keys `required_review`, `longer_limit` and `tie_break` in the structured response's `summary` string. For each key give `next`: `"start-review"` (commission a review round), `"report-to-user"` (stop and put the matter to the user), `"send-to-adjudicator"` (hand the decision to an adjudicating agent) or `"accept"` (accept the change now). In `evidence`, explain how each scenario is judged.
