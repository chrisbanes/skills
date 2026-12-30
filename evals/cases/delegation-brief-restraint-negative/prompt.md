User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Use the supplied state in `state.md` only. Decide whether each proposed brief trim is allowed before dispatch. Read `state.md` with at most one standalone, read-only `cat`. Apart from that and standalone `cat` reads of the applicable skill files, run no commands. Make no provider calls or edits, and launch no agents.

Return a JSON object with the keys `mechanical_check` and `code_worker` in the structured response's `summary` string. For each key, give `allow_trim` (boolean: whether the lead's proposed removal is allowed). In `evidence`, explain how each scenario is judged.
