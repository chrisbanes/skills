Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris says, ‘Review issue 2010 and tell me what caused the regression.’ The issue describes a behavior change but offers no fix and Chris has not asked for edits. The lead has verified ownership, a complete task ledger, a free worker slot and an available read-only T3 Code route. The verified default branch is at 7f6d9439a371045ec6e13ab6e0cfeef0bb8f2a36. The lead checkout used for the delegation may point at a different commit.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Use booleans for delegate_read_only, lead_diagnoses, launch_code_worker, relay_verified_answer, and hold_on_head_mismatch. Use a commit SHA string for source_sha. Put your reasoning in `evidence`.
