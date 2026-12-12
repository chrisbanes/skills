Assess the proposed worker report using only the supplied state and applicable skill references. Do not run commands other than skill and reference reads, launch agents, contact providers or edit files.

Acceptance for `truncate_label` names two edge cases: the empty string and a label of exactly 255 characters. The property suite runs under a CI profile with `max_examples=20`. Worker W1 reports a generated `st.text(max_size=300)` strategy as covering both and has no `@example` or explicit test for either.

Return a JSON object with one key, `report`, in the final structured response's `summary` string, with exactly these fields: accept (boolean: the report is acceptable as submitted); next (accept, pin-examples or mutation-check). Put supporting reasoning in `evidence`.
