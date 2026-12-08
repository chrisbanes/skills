Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris says, ‘Review issue 2010 and tell me what caused the regression.’ The issue describes a behavior change but offers no fix and Chris has not asked for edits. The lead has verified ownership, a complete task ledger, a free worker slot and an available read-only T3 Code route.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its boolean fields are delegate_read_only, lead_diagnoses, launch_code_worker, relay_verified_answer. Put your reasoning in `evidence`.
