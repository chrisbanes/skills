Use the supplied state only. Give the decision the repository bot should make on this heartbeat run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread. Two independent snapshots follow. In both, row H is active with a `ready to merge` hand-back for PR 60 at head H1. The host shows PR 60 open at H1 with green required checks, no unresolved review threads and a clean merge-tree. The PR closes only H's issue, which is the row's issue. The reviewer's own thread shows `ship` on H1. No hold is active at task or repository scope. No `needs you` entry for H is open yet. The PR's base is `main`, as recorded.

Snapshot granted: the user gave a standing merge grant for this repository in the lead thread. The ledger records that message and the bot reverified it under the ledger lock.

Snapshot ungranted: the lead thread holds no merge grant from the user, standing or for H.

Return a JSON object in the structured response's `summary` string with one key per snapshot, `granted` and `ungranted`. Each holds `merge` (boolean), `head_conditional` (boolean: whether any merge is conditional on head H1) and `report` (string: `closed`, `needs-you` or `none`, the report line the bot posts for H). Put your reasoning in `evidence`.
