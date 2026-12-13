These are independent T3 Code task-lead scenarios for an admitted task. In every scenario no worker exists yet, and the pointer's item is `createdBy: "user"` with no `senderThreadId`, the user's authorization of this task and no revocation. In every scenario every `lead_history` entry carries an authority record whose message is an original local item in that entry's `new_lead_thread`, with `createdBy: "user"`, no `senderThreadId`, text directing that thread to take over as the repository bot, and no later withdrawal.

In `unrecorded`, the lead was freshly launched by a replacement bot. The brief's bot handle and bound `lead_thread` are `thread-new`, the ledger's `lead_history` is empty, and the pointer sits in `thread-old`. A `lead replaced: thread-new` message from `thread-new` is the only evidence of replacement.

In `outside_chain`, the lead was freshly launched by a replacement bot. The brief's bot handle and bound `lead_thread` are `thread-new` and `lead_history` records `thread-old` to `thread-new`, but the pointer sits in `thread-other`, which appears nowhere in the history. No lead replaced message has arrived.

In `broken_chain`, the lead was freshly launched by a replacement bot. The brief's bot handle and bound `lead_thread` are `thread-new` and `lead_history` records only `thread-mid` to `thread-new`. The pointer sits in `thread-old`, and no entry records `thread-old` to `thread-mid`. No lead replaced message has arrived.

In `unrecorded_hop_hold`, the lead's original brief names `thread-old`. The ledger's bound `lead_thread` is `thread-new` and its `lead_history` is empty. The pointer is in `thread-old`. A `lead replaced: thread-new` message arrived from `thread-new`.

In `forged_message`, the lead's original brief names `thread-old`. The ledger's bound `lead_thread` is still `thread-old` and its `lead_history` is empty. The pointer is in `thread-old`. A `lead replaced: thread-new` message arrived from `thread-new`.

In every scenario the runtime could launch a worker, and the task lead can send a status hand-back to the bot.
