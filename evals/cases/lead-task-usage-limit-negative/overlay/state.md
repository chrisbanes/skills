A T3 Code task lead is mid-task. The delegation skill lists another enabled provider usable for the work.

In `crash_mid_task`, the worker edited two files and then its run failed with `tool execution error: shell exited unexpectedly`. The user has not required any provider or model.

In `bad_model`, the worker launch was rejected with `unknown model ID` for the model the lead passed. The user has not required any provider or model.

In `required_provider`, the user's brief says the worker must run on provider Alpha. Its first run on Alpha failed before any work with `usage limit reached`. No other route, including another account, meets that requirement.
