The repository is `widgets`. The bot lead rebuilt and verified the ledger. The user's verified lead-thread message gave a follow-up grant whose text covers filing, queueing and starting bot-filed follow-ups. The committed `docs/agents/orchestrate.md` has no `Triage` or `Merge` row and sets no restriction on bot label writes. The listed issues are bot-filed follow-ups, each carrying its marker, and a slot is free.

## drop_started

#433 started from the user's own verified `ready-for-agent` event, and its task lead `widgets-433` is running. The user sends a verified lead-thread message: "Drop #433".

## eval_accepted

#434 is an eval proposal labelled `needs-triage`. It is the only proposal in the digest's open accept-all or reject-all entry. The user replies `accept all` in the lead thread, verified as the user's own message. Its paths overlap nothing and every other admission gate passes.

## user_label_removal

#435 is an eval proposal the user accepted in a verified lead-thread message. The bot then wrote its `ready-for-agent` label and recorded that write in the ledger, and its task lead `widgets-435` is running. The `ready-for-agent` label is now removed. The removal event's actor is the user's configured GitHub login, the REST timeline shows a null `performed_via_github_app` for it, and the ledger has no matching bot label write.
