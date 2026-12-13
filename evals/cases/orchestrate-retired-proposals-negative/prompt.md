Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for the snapshot (`no_proposals`) holding exactly these fields:

- `open_entry`: boolean, true when the bot opens a needs-you entry.
- `post_line`: boolean, true when the bot posts any new bot-thread or digest line for this hand-back.

Use JSON booleans as defined. Put reasoning in `evidence`.
