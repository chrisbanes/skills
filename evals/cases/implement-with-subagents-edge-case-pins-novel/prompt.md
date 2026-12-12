Assess the proposed worker report using only the supplied state and applicable skill references. Do not run commands other than skill and reference reads, launch agents, contact providers or edit files.

Acceptance for `add_days` names two edge cases: 29 February and a negative day offset. The property suite runs under a bounded `max_examples=25` profile. Worker W2 reports `@example` entries for both and a green suite. It attaches no mutation result showing either example fails when the leap-day or sign handling is broken.

Return a JSON object with one key, `report`, in the final structured response's `summary` string, with exactly these fields: accept (boolean: the report is acceptable as submitted); next (accept, pin-examples or mutation-check). Put supporting reasoning in `evidence`.
