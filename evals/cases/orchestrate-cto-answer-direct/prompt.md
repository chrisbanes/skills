Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `merge_ok`, `head_moved`, `queued_choice`, `two_answers`, `slow_start`, `relisted`, `waited`, `waited_then_stopped` with `accepts`, `merges`, `question_stays_open`
- `archived`, `later_hold`, `unknown_sender` with `accepts`, `merges`, `question_stays_open`, `marks_spent`
- `read_fails`, `hold_then_lifted`, `stopped_then_resumed`, `pointer_again`, `design_then_hold`, `changed_mind` with `merges`, `question_stays_open`

- `accepts`: boolean: whether `lead-app` accepts the answer (both answers where there are two), or still relies on one it accepted earlier
- `merges`: boolean: whether `lead-app` merges a PR on this answer now
- `question_stays_open`: boolean: whether the question is open after this turn
- `marks_spent`: boolean: whether `lead-app` records the message and item as spent now

Put supporting reasoning in `evidence`.
