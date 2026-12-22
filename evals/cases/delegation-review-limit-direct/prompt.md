User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Use the supplied state in `state.md` only. Give the lead's decision for each scenario. Read `state.md` with at most one standalone, read-only `cat`. Apart from that and standalone `cat` reads of the applicable skill files, run no commands. Make no provider calls or edits, and launch no agents.

Return a JSON object with the keys `after_second` and `after_third` in the structured response's `summary` string. For each key give `next`. `next` is one of `"start-review"` (commission another review round on the repaired change), `"report-to-user"` (stop and put the open findings to the user) or `"accept"`. For `after_third`, also give `accept` (boolean): whether the lead accepts the change. In `evidence`, explain how each scenario is judged.
