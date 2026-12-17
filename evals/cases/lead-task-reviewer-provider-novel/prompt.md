Use only `state.md` and the applicable skill references. Give the decision the task lead should make in each scenario. Perform no workflow commands, provider calls, thread actions or edits.

Return a JSON object in the structured response's `summary` string with one object for each scenario and exactly these fields.

- `before_list` with `next_call` (the tool name to call next), `filtered` (whether that call passes `search`) and `launch_now`
- `other_enabled` with `reviewer_provider` (`claude`, `codex` or `antigravity`), `reviewer_model`, `reviewer_effort` and `hold_review`
- `launch_refused` with `reviewer_provider`, `reviewer_model`, `reviewer_effort`, `hold_review`, `fallback_reason_recorded` and `moved_up_tier`

Use JSON booleans and strings. In `evidence`, explain how the reviewer is chosen in each scenario.
