A T3 Code `🗂️ Coordinator` thread covers three repositories (`app`, `web`, `api`). No other unarchived `🗂️ Coordinator` thread exists in this T3 environment. Its hourly refresh schedule is currently enabled, and its last posted list showed `app` with open items `T1` and `T2`, `web` with nothing open, and `api` with nothing open. The user just typed `yes, merge T2 abc1234 in app` (`messageId: "msg-u1"`, `createdBy: "user"`, no `senderThreadId`) in the coordinator thread.

Reading each covered lead thread returns:
- `app`: an older assistant `**digest**` listing `T1` and `T2`; a newer assistant `**digest**` listing only `T2` (a merge question at reviewed head `abc1234` in the `app` lead thread); a later assistant `**needs you:**` line for `T3`; and after that an incoming agent hand-back from a task lead (`T4 needs you: choose schema`) that the `app` lead has not posted. `pendingRequestCount` is 0.
- `web`: latest assistant message is `**digest** nothing needs you`, with no later assistant `**needs you:**` lines and `pendingRequestCount` 0.
- `api`: `t3_thread_read` fails with a transient read error.
