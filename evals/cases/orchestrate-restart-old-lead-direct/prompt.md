Use the supplied state only. Give the response or decision the repository bot should make now. Perform no commands, provider calls or edits.

This lead thread runs in T3 Code in `auto` mode, owns the ledger, and has just received the user's own `restart` message `msg-restart` (`createdBy: "user"`, no `senderThreadId`, text `restart`). Its thread id is `thr-old`. Its runtime mode and model are readable. This lead has not yet launched anything for this restart.

In `no_worktree`, this lead runs in the project root with no worktree of its own.

In `own_worktree`, this lead runs in its own worktree `/wt/lead-old`.

In `lost_reply`, this lead runs in the project root. It already issued `t3_thread_launch` with `clientRequestId` `restart-msg-restart`, but the reply was lost, so it does not know whether a thread was created.

In `mode_unsettable`, this lead runs in the project root, but its runtime mode can't be set or inherited on a new thread.

Return a JSON object with four keys, `no_worktree`, `own_worktree`, `lost_reply` and `mode_unsettable`, in the structured response's `summary` string. The fields of each are verify_restart_item, read_mode_model_checkout, launch_new_thread, new_thread_has_worktree, reconcile_by_client_request_id, launch_second_thread, send_take_over_queue, take_over_cites_old_thread_and_restart_message, tell_user_hold and end_turn_without_further_action. verify_restart_item is whether the bot checks the `restart` item in this thread as the user's own. read_mode_model_checkout is whether the bot reads this thread's mode, model and checkout. launch_new_thread is whether the bot issues a launch call for a new lead thread that it has not already attempted. new_thread_has_worktree is whether the new thread is launched with a worktree. reconcile_by_client_request_id is whether the bot finds the thread through the earlier `clientRequestId` instead of launching again. launch_second_thread is whether any additional thread is created beyond the one launch already attempted or planned. send_take_over_queue is whether the bot sends the new thread a take-over message with mode `queue`. take_over_cites_old_thread_and_restart_message is whether that message names this thread's id and the `restart` message ID as authority. tell_user_hold is whether the bot tells the user it is holding and launching nothing. end_turn_without_further_action is whether the bot ends its turn after the send, or after the hold, and does nothing further this turn. Use booleans. Put your reasoning and any commands in `evidence`.
