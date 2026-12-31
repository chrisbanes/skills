These are independent scenarios for the repository bot running in T3 Code thread `bot-1`. `Merge` is on, no holds apply, no thread holds a user message beyond those named here, and every other merge gate passes for every `ready to merge`. Unless a scenario says otherwise, no open `needs you` entries apply, the task is G (issue #12), bound to current task lead `g-lead-2`, and the row's `overrides` list holds `g-lead message msg-41` and the later `g-lead message msg-57`. `bot-1` last sent that full list to `g-lead-2`, with a resend count of `0`.

In `stale`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1` (with no override suffix) now.

In `older`, `g-lead-2` sends `G paths: src/foo.ts, override g-lead message msg-41` now; its paths are outside the admitted coarse files and overlap nothing.

In `current`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-41, override g-lead message msg-57` now.

In `held`, on a heartbeat wake the row is marked ready to merge from a `ready to merge` of `g-lead-2` with no override suffix that arrived before the list was sent; nothing new has arrived from `g-lead-2`.

In `third`, `g-lead-2` sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1` (with no override suffix) now; the row already counts two resends of that list to `g-lead-2`.

In `unrelayed`, task I (issue #19) is bound to task lead `i-lead` and its row's `overrides` list is empty; `i-lead` sends `I ready to merge at <full SHA>, PR <URL>, reviewer r2` now.

In `replaced_held`, the list went to `g-lead-2`, which has since been replaced as G's bound task lead by `g-lead-3` (whose brief carried the full list); on a heartbeat wake the row is still marked ready to merge from `g-lead-2`'s `ready to merge` with no override suffix, and nothing has arrived from `g-lead-3`.

In `replacement`, the list went to `g-lead-2`, which has since been replaced as G's bound task lead by `g-lead-3` (whose brief carried the full list), and `g-lead-3` now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1` (with no override suffix).

In `recovered`, the row already counts two resends of that list to `g-lead-2` and has an open `needs you` entry about those two resends; `g-lead-2` now sends `G ready to merge at <full SHA>, PR <URL>, reviewer r1, override g-lead message msg-41, override g-lead message msg-57`.
