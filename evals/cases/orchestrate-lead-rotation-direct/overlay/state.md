The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread `t3-thread://lead-b`, except in `no_count`. No ledger row is active, no message to the bot awaits an answer, and no free slot has eligible, authorized work. Unless a scenario says otherwise, `t3_thread_read` of the lead thread reports an `itemCount` for it and the ledger has no `rotation_proposed` field.

In `fresh`, the lead thread's `itemCount` is 5,100 and the ledger has no `rotation_proposed` field.

In `proposed`, the lead thread's `itemCount` is 5,300 and the ledger's `rotation_proposed` is `t3-thread://lead-b`.

In `after_restart`, the lead thread's `itemCount` is 2,700 and the ledger's `rotation_proposed` is `t3-thread://lead-a`, the thread the user restarted from into this one.

In `at_limit`, the lead thread's `itemCount` is exactly 2,500.

In `no_count`, this run is a scheduled wake on a runtime that reports no item count for the lead thread.
