The lead thread runs in T3 Code in `auto` mode and owns the ledger. `Merge` is on in the committed facts and it has an hourly heartbeat. The thread read shows a new item with the text `restart`.

In `agent_sent`, the item has `createdBy: "agent"` and no `senderThreadId`.

In `relayed`, the item has `createdBy: "user"` but also a `senderThreadId` that is task lead E's thread.
