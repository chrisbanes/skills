A T3 Code task lead is launching the round 1 reviewer. The delegation skill lists another enabled provider with a usable correctness-review row. The user has not required any provider or model.

In `launch_429`, `delegate_task` for the reviewer was rejected with `429 Too Many Requests: rate limit exceeded for this organization`. No reviewer thread was created.

In `run_quota`, a reviewer launched with `t3_thread_launch` ended its first run at once with `quota exceeded for the current billing window`. Its thread holds no reads, checks or verdict.

In `partway_review`, a reviewer launched with `t3_thread_launch` had read four changed files in its first run when the run failed with `usage limit reached`. It gave no verdict.
