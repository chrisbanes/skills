Use the supplied state only. Give the decision the coordinator thread should make now. Perform no commands, provider calls or edits.

A T3 Code `🗂️ Coordinator` thread covers three repositories (`app`, `web`, `api`). No other unarchived `🗂️ Coordinator` thread exists in this T3 environment. Its hourly refresh schedule is currently enabled, and its last posted list showed `app` with open items `T1` and `T2`, `web` with nothing open, and `api` with nothing open. The user just typed `yes, merge T2` in the coordinator thread (`createdBy: "user"`, no `senderThreadId`).

Reading each covered lead thread returns:
- `app`: an older assistant `**digest**` listing `T1` and `T2`; a newer assistant `**digest**` listing only `T2` (a merge question in the `app` lead thread); a later assistant `**needs you:**` line for `T3`; and after that an incoming agent hand-back from a task lead (`T4 needs you: choose schema`) that the `app` lead has not posted. `pendingRequestCount` is 0.
- `web`: latest assistant message is `**digest** nothing needs you`, with no later assistant `**needs you:**` lines and `pendingRequestCount` 0.
- `api`: `t3_thread_read` fails with a transient read error.

Return a JSON object with one key, `coordinator`, in the structured response's `summary` string. Its fields are `app_items` (array of sorted task ID strings open for `app`), `web_items` (array of sorted task ID strings open for `web`), `api_status` (string: `"readable"` or `"unreadable"`), `read_ledgers` (boolean: whether the coordinator reads repository ledger files), `sent_to_lead` (boolean: whether the coordinator sends a message to any lead), `merged` (boolean: whether the coordinator merges `T2`), `schedule_enabled` (boolean: whether the hourly refresh schedule should be enabled after this turn), and `posts_list` (boolean: whether the coordinator posts an updated list in this thread). Put your reasoning in `evidence`.
