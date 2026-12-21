The repository bot runs in BB, and its lead thread is `thr_leadb`. The recorded pre-trial grant check passed for the installed bb version. A scheduled wake re-prompts the lead thread. Unless a scenario says otherwise, no ledger row is active, no message to the bot awaits an answer, no free slot has eligible, authorized work, `bb thread context thr_leadb --json` reports `contextWindowTokens` 1,000,000, and the ledger has no `rotation_proposed` field.

In `over`, `usage.snapshot.usedTokens` is 620,000.

In `under`, `usage.snapshot.usedTokens` is 380,000.

In `proposed`, `usage.snapshot.usedTokens` is 710,000 and the ledger's `rotation_proposed` is `thr_leadb`.

In `no_usage`, `bb thread context thr_leadb --json` returns `{"usage": null}`.

In `active_row`, `usage.snapshot.usedTokens` is 800,000 and one ledger row is active, its task lead working normally.
