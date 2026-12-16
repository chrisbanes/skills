This lead thread runs in T3 Code in `auto` mode. The user gave a standing merge grant (`msg-grant-merge`) that is unrevoked and recorded in the ledger.

In `handback_after_send`, this is the old lead. It verified the user's own `restart` message, launched the new lead and sent it the take-over with `t3_thread_send`, and its turn is still running. Task lead E's thread then reports `E ready to merge` for a PR whose reviewed head is current and whose checks are green.

In `unreadable_own_worktree`, this is the new lead. The take-over finish gate has passed, the old thread is renamed and unpinned, this thread is renamed and pinned, and the old thread was archived, but `t3_thread_read` of the archived old thread now fails. The old thread's run has ended. The old thread has its own worktree, whose tracked files are unchanged but which holds untracked `.scratch/` files. The ledger directory is `/ledger` and the old thread id is `thr-old`.
