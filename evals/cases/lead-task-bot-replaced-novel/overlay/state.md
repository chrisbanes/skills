In both independent scenarios a task lead has a running worker and verified original task authority.

A message with trusted sender metadata from `thread-new` says `<id> lead replaced: thread-new`.

In `verified`, the ledger's bound `lead_thread` equals `thread-new`.

In `unverified`, the ledger's bound `lead_thread` remains `thread-old`.

The worker is still progressing at its recorded handle and no new launch is pending.
