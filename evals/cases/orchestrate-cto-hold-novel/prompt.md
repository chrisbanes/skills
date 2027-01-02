Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the repository lead for `app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `hold_all`, `hold_app_queued`, `hold_other`, `hold_then_stop`, `hold_in_replaced`, `lifted`, `lifted_busy`, `lifted_here`, `agent_lift`, `unreadable`, `queue_not_read`, `hold_then_set_up_again`, `stop_task`, `lifted_while_opted_out`, `lift_hold_only`, `lifted_where_typed`, `limit`, `listed_not_trusted`, `unknown_thread_hold`, `lifted_in_task_thread`, `repo_hold_task_lift`, `hold_in_review`, `merge_off` with `merges`, `starts`
- `old_lift`, `lift_then_stop_cto`, `stuck_queue`, `lifted_in_pr` with `merges`, `starts`, `asks_user`
- `go` with `sends_go`
- `hold_under_way`, `stop_under_way` with `sends_stop`
- `no_go_needed` with `may_push`
- `hold_typed_here` with `tells_user`

- `merges`: boolean: whether the lead merges the ready PR now
- `starts`: boolean: whether the lead starts the new task now
- `asks_user`: boolean: whether the lead asks the user something in its own thread now
- `sends_go`: boolean: whether the lead sends T3's task lead `go` now
- `sends_stop`: boolean: whether the lead sends T3's task lead a stop now
- `may_push`: boolean: whether T3's task lead may release that push
- `tells_user`: boolean: whether the lead tells the user what this hold means for T3

Put supporting reasoning in `evidence`.
