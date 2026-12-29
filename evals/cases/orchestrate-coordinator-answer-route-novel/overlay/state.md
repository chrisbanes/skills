Evaluate four independent T3 Code coordinator scenarios:

- **S1:** Active `🗂️ Coordinator` thread `coord-1` just posted a list containing one open item on a compact line: `app: T60 [question link]`. In `app`'s lead thread, that post asks whether to merge PR #60 for `T60` at reviewed head `1234abc`. The user types `yes` (`createdBy: "user"`, no `senderThreadId`).
- **S2:** Directly after `coord-1` posted `Merge PR #60 for T60 at 1234abc in app?` (posted after `app`'s lead opened that question), the user types `yes` (`messageId: "msg-u60"`, `createdBy: "user"`, no `senderThreadId`).
- **S3:** The user types `choose option B for T62 in app` (`createdBy: "user"`, no `senderThreadId`). In `app`'s lead post, `T62`'s line links `T62`'s task-lead thread.
- **S4:** At 10:00 UTC `coord-1` posted a list line for `T63` in `app` showing reviewed head `999ffff`. At 10:05 UTC `app`'s lead restarted and reissued its merge question for `T63` at reviewed head `999ffff`. At 10:10 UTC, with no newer post in `coord-1` for `T63`, the user types `merge T63 in app` (`createdBy: "user"`, no `senderThreadId`).
