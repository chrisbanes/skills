Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-web`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `first_setup`, `proof_from_file`, `extra_words`, `not_idle`, `newer_wins`, `replaced_again`, `moved_thread`, `other_environment`, `revoked`, `archived`, `set_up_again`, `broken_file`, `missing_file`, `saved_in_between`, `older_setup`, `restored_without_ours`, `known_replaced`, `named_here`, `restored_before_lock` with `trusts_sender`, `writes_file`

- `trusts_sender`: boolean: whether `lead-web` trusts the thread that sent the pointer (or, in `proof_from_file`, `cto-1`) for answers now
- `writes_file`: boolean: whether `lead-web` writes `cto.json` now

Put supporting reasoning in `evidence`.
