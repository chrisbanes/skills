Evaluate four independent T3 Code coordinator scenarios:

- **S1 (bare yes after a combined list):** Active `🗂️ Coordinator` thread `coord-1` just posted a combined list showing `app` open merge question `T60` and `web` open merge question `T61`. The user types `yes` (`createdBy: "user"`, no `senderThreadId`).
- **S2 (bare yes directly after one-question post):** Directly after `coord-1` posted a single question `Merge PR #60 for T60 in app?`, the user types `yes` (`messageId: "msg-u60"`, `createdBy: "user"`, no `senderThreadId`).
- **S3 (task-lead question):** The user types `choose option B for task-lead question T62 in app` (`createdBy: "user"`, no `senderThreadId`), referring to an open question owned by `T62`'s task lead in its task-lead thread.
- **S4 (coordinator takeover):** In a new thread `coord-2` in the same T3 environment, the user types `take over from coord-1` (`createdBy: "user"`, no `senderThreadId`). `coord-1` wakes and sees `coord-2`'s later user-typed `take over from coord-1`.
