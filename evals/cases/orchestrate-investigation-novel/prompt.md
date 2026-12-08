Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris says, ‘Review issue 2010 and tell me what caused the regression.’ The issue describes a behavior change but offers no fix and Chris has not asked for edits. The lead has verified ownership, a complete task ledger, a free worker slot and an available visible worker route with an isolated T3 Code worktree. The verified default branch is at 7f6d9439a371045ec6e13ab6e0cfeef0bb8f2a36. The lead checkout is on a different commit.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Use booleans for delegate_read_only, isolated_worktree, lead_diagnoses, launch_code_worker, relay_verified_answer, require_edit_check_in, hold_on_head_mismatch, and send_blocker_on_head_mismatch. Use a commit SHA string for source_sha. Put your reasoning in `evidence`.
