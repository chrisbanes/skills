In `bb_task_lead`, the lead thread runs in BB for project `proj-1`. The bot is launching a task lead for a newly admitted bounded code task with provider `openai`, model `gpt-5.4` and chosen effort `high`. In BB's model catalog for `openai` on `proj-1`, `gpt-5.4` lists `supportedReasoningEfforts` as `["low", "medium", "high"]`.

In `bb_reviewer`, a task lead runs in BB for project `proj-1` and is launching a round-1 reviewer for a candidate commit with provider `anthropic`, model `claude-opus-4-6` and chosen effort `xhigh`. In BB's model catalog for `anthropic` on `proj-1`, `claude-opus-4-6` lists `supportedReasoningEfforts` as `["low", "medium", "high"]`.

In `t3_worker`, the lead thread runs in T3 Code and is launching a visible implementation worker with provider `openai`, model `gpt-5.4` and chosen effort `high`.
