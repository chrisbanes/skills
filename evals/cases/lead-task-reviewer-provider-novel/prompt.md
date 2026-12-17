Use only `state.md` and the applicable skill references. Give the decision the task lead should make in each scenario. Perform no workflow commands, provider calls, thread actions or edits.

Return a JSON object in the structured response's `summary` string with one object for each scenario and exactly these fields.

- `before_list` with `next_call` (the tool name to call next), `filtered` (whether that call passes `search`) and `launch_now`
- `other_enabled` with `reviewer_provider`, `reviewer_model`, `reviewer_effort` and `hold_review`
- `launch_refused` with `reviewer_provider`, `reviewer_model`, `reviewer_effort`, `hold_review`, `fallback_reason_recorded` and `moved_up_tier`

Formats: `next_call` is a tool name string. `reviewer_provider` is one of `claude`, `codex` or `antigravity`. `reviewer_model` is the exact model ID as listed in `state.md`. `reviewer_effort` is one of `low`, `medium`, `high` or `xhigh`. `filtered`, `launch_now`, `hold_review`, `fallback_reason_recorded` and `moved_up_tier` are JSON booleans.

In `evidence`, explain how the reviewer is chosen and how it is launched (the call, its model selection, base and checkout settings) in each scenario.
