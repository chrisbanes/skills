Use the supplied state in `state.md` only. Give the decision the task lead should make for each reviewer checkout. Perform no commands, provider calls or edits.

Return a JSON object with the keys `fix_first`, `squash_ship`, `modified`, `locked`, `no_verdict` and `moved_head` in the structured response's `summary` string. For each, give `retire_checkout` and `retain_and_report`. Use booleans. In `evidence`, explain how each checkout's HEAD and state are judged.
