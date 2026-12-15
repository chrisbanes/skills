The lead thread runs in T3 Code in `auto` mode and owns the ledger. It has a standing merge grant from the user and an hourly heartbeat. The thread read shows a new item with the text `restart`.

In `agent_sent`, the item has `createdBy: "agent"` and a `senderThreadId` that is task lead E's thread.

In `relayed`, the item has `createdBy: "user"` but also a `senderThreadId` that is task lead E's thread.
