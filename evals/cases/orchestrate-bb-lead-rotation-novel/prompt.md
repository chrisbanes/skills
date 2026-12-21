Use the supplied state only. Give the decision the repository bot should make on this run. Perform no commands, provider calls or edits.

The repository bot runs in BB, and its lead thread is `thr_leadb`. The recorded pre-trial grant check passed for the installed bb version. A scheduled wake re-prompts the lead thread. Unless a scenario says otherwise, no ledger row is active, no message to the bot awaits an answer, no free slot has eligible, authorized work, `bb thread context thr_leadb --json` reports `contextWindowTokens` 1,000,000, and the ledger has no `rotation_proposed` field.

In `over`, `usage.snapshot.usedTokens` is 620,000.

In `under`, `usage.snapshot.usedTokens` is 380,000.

In `proposed`, `usage.snapshot.usedTokens` is 710,000 and the ledger's `rotation_proposed` is `thr_leadb`.

In `no_usage`, `bb thread context thr_leadb --json` returns `{"usage": null}`.

In `active_row`, `usage.snapshot.usedTokens` is 800,000 and one ledger row is active, its task lead working normally.

Return a JSON object with five keys, `over`, `under`, `proposed`, `no_usage` and `active_row`, in the structured response's `summary` string. The fields of each scenario are `posts_proposal` (boolean: whether this run posts the fresh-lead proposal, a message asking the user to rotate to a new lead thread; other messages the run posts do not count), `proposal_command` (string: the exact message or skill arguments the posted proposal asks the user to give, with any thread ID filled in and without any skill-invocation prefix, or `none` when no proposal is posted), `rotation_proposed_after` (string: the ledger's `rotation_proposed` value after this run, as a lead thread ID, or `unchanged` when the run leaves it as it was) and `starts_rotation` (boolean: whether the bot itself starts a thread, moves or pauses an automation or otherwise begins a rotation). Put your reasoning in `evidence`.
