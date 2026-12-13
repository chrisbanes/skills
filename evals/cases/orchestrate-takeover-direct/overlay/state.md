The lead thread runs in T3 Code in `auto` mode. The user told this new bot thread to take over from the old bot thread. The old bot thread has failed and is not running. Its two weekday scheduled wakes are authorized, and they and every unfinished task lead and worker, running or idle, are in `auto` mode. Task leads E and F are active and each has a pending merge grant from the old bot: E at reviewed head `a1b2c3d4` and F at reviewed head `e5f6a7b8`.

In `task`, the last entry in the ledger's `lead_history` has `new_lead_thread` `thread-older`, while the ledger's `lead_thread` is the old bot thread.

In `consistent_history`, everything else is the same, but the last entry in the ledger's `lead_history` has the old bot thread as its `new_lead_thread`.
