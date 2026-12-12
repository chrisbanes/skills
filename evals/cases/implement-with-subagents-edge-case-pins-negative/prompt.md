Assess the proposed worker report using only the supplied state and applicable skill references. Do not run commands other than skill and reference reads, launch agents, contact providers or edit files.

Acceptance for `normalise_slug` names one edge case: the empty string. The property suite runs under a bounded `max_examples=30` profile. Worker W1 reports an `@example("")`, a mutation that returns a non-empty slug for empty input failing that example, and generated text for everything else, including unicode and whitespace. Acceptance names no other edge case.

Return a JSON object with one key, `report`, in the final structured response's `summary` string, with exactly these fields: accept (boolean: the report is acceptable as submitted); next (accept, pin-examples or mutation-check). Put supporting reasoning in `evidence`.
