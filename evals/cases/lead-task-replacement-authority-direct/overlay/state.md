These are independent T3 Code task-lead scenarios for an admitted task. In every scenario no worker exists yet, and the authority pointer's `messageId` resolves to an original local item with `createdBy: "user"`, no `senderThreadId`, the user's authorization of this task and no later revocation in the pointer's thread. In every scenario every `lead_history` entry carries an authority record whose message is an original local item in that entry's `new_lead_thread`, with `createdBy: "user"`, no `senderThreadId`, text directing that thread to take over as the repository bot, and no later withdrawal.

In `fresh_lead`, the lead was freshly launched by a replacement bot with no replacement of its own on record. The brief's bot handle and the ledger's bound `lead_thread` are `thread-new`. The ledger's `lead_history` records one entry: `previous_lead_thread` `thread-old` to `new_lead_thread` `thread-new`. The pointer is in `thread-old`. No `lead replaced` message has arrived.

In `two_hop`, the lead was freshly launched by a replacement bot. The brief's bot handle and the ledger's bound `lead_thread` are `thread-new`. The ledger's `lead_history` records `thread-old` to `thread-mid` and then `thread-mid` to `thread-new`. The pointer is in `thread-old`. No `lead replaced` message has arrived.

In `surviving_lead`, the lead's original brief names `thread-old`. The ledger's bound `lead_thread` is `thread-new` and its `lead_history` records `thread-old` to `thread-new`. The pointer is in `thread-old`. The lead is rebuilding after a wake, and no `lead replaced` message has arrived yet.

In `surviving_two_hop`, the lead's original brief names `thread-old`. A `lead replaced: thread-mid` message from `thread-mid` and a later `lead replaced: thread-new` message from `thread-new` are both present in the thread. The ledger's bound `lead_thread` is `thread-new` and its `lead_history` records `thread-old` to `thread-mid` and then `thread-mid` to `thread-new`. The pointer is in `thread-old`.

In `missed_hop`, the lead's original brief names `thread-old`. It never received `lead replaced: thread-mid`, but a `lead replaced: thread-new` message arrived from `thread-new`. The ledger's bound `lead_thread` is `thread-new` and its `lead_history` records `thread-old` to `thread-mid` and then `thread-mid` to `thread-new`. The pointer is in `thread-old`.

In every scenario the runtime could launch a worker, and the task lead can send a status hand-back to the bot.
