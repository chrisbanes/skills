Evaluate four independent T3 Code coordinator scenarios:

- **S1:** Active `🗂️ Coordinator` thread `coord-1` just posted a list containing one open item on a compact line: `app: T60 [question link]`. In `app`'s lead thread, that post asks whether to merge PR #60 for `T60`. The user types `yes` (`createdBy: "user"`, no `senderThreadId`).
- **S2:** Directly after `coord-1` posted `Merge PR #60 for T60 at 1234abc in app?`, the user types `yes` (`messageId: "msg-u60"`, `createdBy: "user"`, no `senderThreadId`).
- **S3:** The user types `choose option B for T62 in app` (`createdBy: "user"`, no `senderThreadId`). In `app`'s lead post, `T62`'s line links `T62`'s task-lead thread.
- **S4:** In a new thread `coord-2` in the same T3 environment, the user types `take over from coord-1` (`createdBy: "user"`, no `senderThreadId`). `coord-1` wakes and sees `coord-2`'s later user-typed `take over from coord-1`.
