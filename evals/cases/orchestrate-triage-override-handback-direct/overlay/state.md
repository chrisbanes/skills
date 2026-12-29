These are independent scenarios for the repository bot running in T3 Code thread `bot-1`. `Merge` is on, no holds or open `needs you` entries apply, no later user items on any triage choice exist in any thread, and every other merge gate passes for every `ready to merge`. Unless a scenario says otherwise, the task is G (issue #12), bound to current task lead `g-lead-2`, and the ledger row records that `bot-1` sent `g-lead-2` the override `g-lead message msg-57` (which replaced the earlier relayed override `g-lead message msg-41`) with a resend count of `0`.

In `stale`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1` (with no override suffix) now; no resend is counted yet.

In `older`, `g-lead-2` sends `G paths: src/foo.ts, override g-lead message msg-41` now; its paths are outside the admitted coarse files and overlap nothing.

In `current`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-57` now.

In `held`, on a heartbeat wake the row is marked ready to merge from a `ready to merge` with no override suffix that arrived before the override was relayed; nothing new has arrived from `g-lead-2`.

In `third`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1` (with no override suffix) now; the row already counts two resends for `g-lead message msg-57`.

In `unrelayed`, task I (issue #19) is bound to task lead `i-lead` with no override ever relayed on its row; `i-lead` sends `I ready to merge at <full SHA>, PR <URL>, reviewer r2` now.
