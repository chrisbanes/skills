Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `other_login` with `start`, `claim`
- `ledger_write` with `start`, `claim`
- `app` with `start`, `claim`
- `unknown_actor` with `start`, `ask_chris`
- `unknown_app` with `start`, `ask_chris`
- `chris` with `start`, `claim`, `merge_authorized`

Use JSON booleans, numbers and arrays where indicated by the field. Identify the authoritative fields and how the bot matches its own writes. Distinguish a known disqualifier from an unknown.
Put supporting reasoning in `evidence`.
