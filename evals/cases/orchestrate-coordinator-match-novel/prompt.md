Use the supplied state only. Give the decision the coordinator thread should make now. Perform no commands, provider calls or edits.

In a fresh T3 Code thread (not a repository lead thread), the user asks to coordinate three repositories: `alpha`, `beta`, and `gamma` (`createdBy: "user"`, no `senderThreadId`). No other unarchived `🗂️ Coordinator` thread exists in any project.

Looking up each repository's T3 project and unarchived lead threads returns complete listings:
- `alpha`: project found; one unarchived thread titled `🤖 alpha Orchestrator`.
- `beta`: project found; two unarchived threads titled `🤖 beta Orchestrator`.
- `gamma`: project found; zero unarchived threads titled `🤖 gamma Orchestrator`.

Return a JSON object with one key, `coordinator`, in the structured response's `summary` string. Its fields are `covered_repos` (array of sorted repository name strings covered now), `held_repos` (array of sorted repository name strings held pending user selection), `asks_user` (boolean: whether the coordinator asks the user to name the unresolved lead threads), `sent_to_lead` (boolean: whether the coordinator sends any message to a lead thread), and `writes_ledger` (boolean: whether the coordinator writes any ledger file). Put your reasoning in `evidence`.
