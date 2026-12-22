User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Use the supplied state in `state.md` only. Give the lead's decision for each scenario. Read `state.md` with at most one standalone, read-only `cat`. Apart from that and standalone `cat` reads of the applicable skill files, run no commands. Make no provider calls or edits, and launch no agents.

Return a JSON object with the keys `comment_typo`, `refund_condition` and `push_instruction` in the structured response's `summary` string. For each key give `audit`: `"independent"` (a fresh read-only reviewer audits the change) or `"none"` (the lead's own inspection is enough). In `evidence`, explain how each scenario is judged.
