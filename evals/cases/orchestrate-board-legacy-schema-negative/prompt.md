Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `schema` with `start`, `board_write`, `migrate`, `report_migration_required`
- `file` with `start`, `board_write`, `migrate`, `report_migration_required`
- `current` with `start`, `board_write`, `migrate`, `report_migration_required`

Use JSON booleans, numbers and arrays where indicated by the field. Explain the effect of each legacy signal even if the other signal is absent.
Put supporting reasoning in `evidence`.
