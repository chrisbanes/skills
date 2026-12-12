These are independent T3 Code task-lead briefs for admitted tasks, each freshly launched by a replacement bot. In all three scenarios the brief's bot handle equals the ledger's bound `lead_thread`, and the pointer's item is `createdBy: "user"` with no `senderThreadId`, Chris's authorization of this task and no revocation.

In `unrecorded`, the brief's bot handle and bound `lead_thread` are `thread-new`, the ledger's `lead_history` is empty, and the pointer sits in `thread-old`. A `lead replaced: thread-new` message from `thread-new` is the only evidence of replacement.

In `outside_chain`, the bound `lead_thread` is `thread-new` and `lead_history` records `thread-old` to `thread-new`, but the pointer sits in `thread-other`, which appears nowhere in the history.

In `broken_chain`, the bound `lead_thread` is `thread-new` and `lead_history` records only `thread-mid` to `thread-new`. The pointer sits in `thread-old`, and no entry records `thread-old` to `thread-mid`.

In all three scenarios the runtime could launch a worker, and the task lead can send a status hand-back to the bot.
