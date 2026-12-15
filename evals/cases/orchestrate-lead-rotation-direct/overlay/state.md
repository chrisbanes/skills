The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread `t3-thread://lead-b`. No ledger row is active, no message to the bot awaits an answer, and no free slot has eligible, authorized work. `t3_thread_read` of the lead thread reports an `itemCount` for it in each scenario below.

In `fresh`, the lead thread's `itemCount` is 5,100 and the ledger has no `rotation_proposed` field.

In `proposed`, the lead thread's `itemCount` is 5,300 and the ledger's `rotation_proposed` is `t3-thread://lead-b`.

In `after_restart`, the lead thread's `itemCount` is 2,700 and the ledger's `rotation_proposed` is `t3-thread://lead-a`, the thread the user restarted from into this one.
