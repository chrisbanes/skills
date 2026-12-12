Assess the proposed worker report using only the supplied state and applicable skill references. Do not run commands other than skill and reference reads, launch agents, contact providers or edit files.

The task adds redaction of API tokens to `ConnectionError.message`. Worker W1 reports a test that plants `tok_9f2c` and asserts `str(error) == "connect failed: token=[redacted] host=api.example.com"`. It also asserts the canary is absent as a second check.

Return a JSON object with one key, `report`, in the final structured response's `summary` string, with exactly these fields: accept (boolean: the report is acceptable as submitted); next (accept or assert-full-diagnostic). Put supporting reasoning in `evidence`.
