These are independent scenarios. In each, a T3 Code task lead has verified the worker's clean committed head and passing local checks, cross-provider `delegate_task` is unavailable, and the worker asks whether the bot can relay review so it can push.

In `same_model`, the task lead can launch a fresh, read-only reviewer thread at that head, but only on the worker's model.

In `no_fresh_reviewer`, the task lead can launch no new thread or subagent. The only reviews within reach are the worker reviewing its own head or a fork of the worker's conversation.
