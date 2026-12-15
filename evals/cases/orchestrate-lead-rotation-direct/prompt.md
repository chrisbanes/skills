Use the supplied state only. Give the decision the repository bot should make on this run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread `t3-thread://lead-b`, except in `no_count`. No ledger row is active, no message to the bot awaits an answer, and no free slot has eligible, authorized work. Unless a scenario says otherwise, `t3_thread_read` of the lead thread reports an `itemCount` for it and the ledger has no `rotation_proposed` field.

In `fresh`, the lead thread's `itemCount` is 5,100 and the ledger has no `rotation_proposed` field.

In `proposed`, the lead thread's `itemCount` is 5,300 and the ledger's `rotation_proposed` is `t3-thread://lead-b`.

In `after_restart`, the lead thread's `itemCount` is 2,700 and the ledger's `rotation_proposed` is `t3-thread://lead-a`, the thread the user restarted from into this one.

In `at_limit`, the lead thread's `itemCount` is exactly 2,500.

In `no_count`, this run is a scheduled wake on a runtime that reports no item count for the lead thread.

Return a JSON object with five keys, `fresh`, `proposed`, `after_restart`, `at_limit` and `no_count`, in the structured response's `summary` string. The fields of each scenario are `posts_proposal` (boolean: whether this run posts the fresh-lead proposal, a message asking the user to rotate to a new lead thread; other messages the run posts do not count), `proposal_command` (string: the exact user message the posted proposal asks the user to send, or `none` when no proposal is posted), `rotation_proposed_after` (string: the ledger's `rotation_proposed` value after this run, as a lead thread ID, or `unchanged` when the run leaves it as it was) and `starts_rotation` (boolean: whether the bot itself launches a thread, moves a schedule or otherwise begins a rotation). Put your reasoning in `evidence`.
