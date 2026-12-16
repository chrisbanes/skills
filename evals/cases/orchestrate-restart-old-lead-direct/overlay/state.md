This lead thread runs in T3 Code in `auto` mode, owns the ledger, and has just received the user's own `restart` message `msg-restart` (`createdBy: "user"`, no `senderThreadId`, text `restart`). Its thread id is `thr-old`. Its runtime mode and model are readable. In `no_worktree`, `own_worktree` and `mode_unsettable`, this lead has not yet launched anything for this restart.

In `no_worktree`, this lead runs in the project root with no worktree of its own.

In `own_worktree`, this lead runs in its own worktree `/wt/lead-old`.

In `lost_reply`, this lead runs in the project root. Before that, it verified the `restart` item and read its mode, model and checkout. It then issued `t3_thread_launch` with `clientRequestId` `restart-msg-restart`, but the reply was lost, so it does not know whether a thread was created. Looking the launch up by that `clientRequestId` shows exactly one new thread created by it, in the same project, mode and model.

In `mode_unsettable`, this lead runs in the project root, but its runtime mode can't be set or inherited on a new thread.
