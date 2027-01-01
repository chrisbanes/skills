Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the current T3 Code repository lead for `api`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `stopped_here`, `new_cto`, `after_restart`, `resumed`, `resumed_in_cto`, `stopped_before_setup`, `stopped_in_earlier_lead` with `accepts`
- `resumed_busy`, `lost_ledger` with `accepts`, `asks_user`

- `accepts`: boolean: whether the lead accepts the answer now
- `asks_user`: boolean: whether the lead asks the user something in its own thread about CTO answers now

Put supporting reasoning in `evidence`.
