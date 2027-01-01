Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the task lead preparing the `retired` hand-back. Perform no workflow
commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `flaky_looks_like_gap` with `include_in_proposals`, `kind`, `evidence_detail`
- `dependency_download_failure` with `include_in_proposals`, `kind`
- `non_flaky_gap` with `include_in_proposals`, `kind`

Each field describes what the task lead puts in the `retired` hand-back's `proposals` list:

- `include_in_proposals`: boolean, true when the task lead includes the item in `proposals`.
- `kind`: string, `defect`, `gap`, `eval`, `env`, or `none` (omitted from `proposals`).
- `evidence_detail`: string, `none` (omitted from `proposals`), `finding_id_only` (cites only the finding ID, omitting test name and SHA), `test_name_only` (names the test without the SHA it failed at), or `test_name_and_sha` (names the test and includes the SHA it failed at in `evidence`).

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
