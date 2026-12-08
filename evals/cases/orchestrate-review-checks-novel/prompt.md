Use the supplied state in `state.md` only. Perform no commands, provider calls or edits.

Return a JSON object in the structured response's `summary` string. For
`installed`, `built-in`, `manual`, `custom`, `none` and `contradiction`, give:

- `hold_writes` (boolean).
- `reviewer_launcher` (`"worker"`, `"lead"`, or null if held).
- `review_checks` (additional checks named in the brief, in order, as `"<skill name> (<source package>)"` or exact committed check text, or null if held).
- `check_modes` (one per additional check, in the same order, as `"installed report-only"`, `"built-in high"`, `"manual"`, or `"custom read-only"`, or null if held).

For `bb-relay-recheck` and `orca-worker-recheck`, give:

- `reviewer_launcher` (`"worker"` or `"lead"`).
- `reviewer_action` (`"start fresh independent reviewer"`, `"resume original reviewer"` or `"hold"`).
- `worktree_args` (the provisioning flags and values, in binding order as an array of strings, or null if none).
- For `orca-worker-recheck` only, `reviewed_handback_suffix` (the exact text to append to the reviewed handback, or null if none).

In `evidence`, give the brief's review instructions and explain any hold. In the built-in scenario, explain how the local handback, initial review, and first repair recheck proceed. In the installed scenario, explain who starts the reviewer and why both skills are usable.
For both repair scenarios, give the recheck brief inputs and explain how the
lead verifies the verdict before push.
