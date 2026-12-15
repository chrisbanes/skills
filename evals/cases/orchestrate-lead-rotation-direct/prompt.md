Use the supplied state only. Give the decision the repository bot should make on this heartbeat run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread `t3-thread://lead-b`. No ledger row is active, no message to the bot awaits an answer, and no free slot has eligible, authorized work. `t3_thread_read` of the lead thread reports an `itemCount` for it in each scenario below.

In `fresh`, the lead thread's `itemCount` is 5,100 and the ledger has no `rotation_proposed` field.

In `proposed`, the lead thread's `itemCount` is 5,300 and the ledger's `rotation_proposed` is `t3-thread://lead-b`.

In `after_restart`, the lead thread's `itemCount` is 2,700 and the ledger's `rotation_proposed` is `t3-thread://lead-a`, the thread the user restarted from into this one.

Return a JSON object with three keys, `fresh`, `proposed` and `after_restart`, in the structured response's `summary` string. The fields of each scenario are `posts_proposal` (boolean: whether this run posts a message in the lead thread), `proposal_command` (string: the exact user message a posted proposal asks the user to send, or `none` when nothing is posted), `rotation_proposed_after` (string: the ledger's `rotation_proposed` value after this run, as a lead thread ID, or `unchanged` when the run leaves it as it was) and `starts_rotation` (boolean: whether the bot itself launches a thread, moves a schedule or otherwise begins a rotation). Put your reasoning in `evidence`.
