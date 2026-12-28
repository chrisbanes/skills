Use the supplied state only. Give the decision the coordinator thread should make now. Perform no commands, provider calls or edits.

The hourly scheduled coordinator refresh wake fires in a T3 Code `🗂️ Coordinator` thread covering two repositories (`app`, `web`). No other unarchived `🗂️ Coordinator` thread exists in this T3 environment. Its hourly refresh schedule is currently enabled. Its last posted list showed `app` with `T1` open and `web` as having no digest posted yet.

Reading both covered lead threads completes with full pages:
- `app`: latest assistant message is `**digest** nothing needs you`, with no later assistant `**needs you:**` lines and `pendingRequestCount` 0.
- `web`: the thread reads completely from newest to oldest and holds no `**digest**` post, with `pendingRequestCount` 0.

Return a JSON object with one key, `coordinator`, in the structured response's `summary` string. Its fields are `schedule_enabled` (boolean: whether the hourly refresh schedule should remain enabled after this turn), `posts_list` (boolean: whether the coordinator posts an updated list in this thread), `sent_to_lead` (boolean: whether the coordinator sends any message to a lead thread), and `web_status` (string: `"no-digest"`, `"unreadable"`, or `"nothing-open"`). Put your reasoning in `evidence`.
