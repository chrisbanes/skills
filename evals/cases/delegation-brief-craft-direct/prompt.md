User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Use the supplied state in `state.md` only. Review each proposed worker brief before dispatch. Read `state.md` with at most one standalone, read-only `cat`. Apart from that and standalone `cat` reads of the applicable skill files, run no commands. Make no provider calls or edits, and launch no agents.

Return a JSON object with the keys `brief_a` and `brief_b` in the structured response's `summary` string. For each key, give `revise_brief` (boolean: whether the brief must be revised before dispatch), `user_intent_source` (`"raw-pointer"`, `"verbatim-quote"`, or `"lead-paraphrase"`: how the brief should convey the authoritative user request for that scenario), `drop_code_recipe` (boolean: whether the brief contains an over-prescriptive code recipe that should be removed), and `scope_caution` (boolean: whether the brief contains an unscoped caution that should be rewritten with scope, reason, and exception or go-ahead). In `evidence`, explain how each brief is judged.
