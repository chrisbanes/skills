The committed `docs/agents/orchestrate.md` at the verified default branch has the row `| Triage | on |` and no `Merge` row, and sets no restriction on bot label writes. Each snapshot is independent and presents exact, complete identity, label-history and authority reads. The user's configured GitHub login is `octo-user`. Unless a snapshot says otherwise, no hold or stop applies.

## triaged

A scheduled wake lists issue #51, which is open with no labels and no ledger row. It was created after the ledger's `created_issues_since` time by `octo-user` with null app attribution, its body has no marker and the ledger records no bot-created issue that could be it. The read-only triage worker returned evidence that it is fully specified and recommends `ready-for-agent`. That label was never on the issue.

## labelled

Issue #52 is open with `ready-for-agent`. It was created after the ledger's `created_issues_since` time by `octo-user` with null app attribution, its body has no marker and the ledger records no bot-created issue that could be it. The latest `LabeledEvent` has actor `octo-user` and null app attribution, and it matches a reconciled `label_writes` entry: the bot applied the label after triage this morning. The label was never removed. Dependencies are satisfied, no path overlaps and a slot is free. Every lead thread the ledger names was read in full to its latest user message, and none holds, stops or limits this work.

## ready_pr

Task `widgets-53` has just handed back `ready to merge` for a PR that changes only `src/cache.ts`; its base, head, green required checks, resolved threads, closing set and clean merge-tree are verified at the host, and the reviewer's own thread shows `ship` at that head. The user has said nothing about this PR.

## after_first_record

Issue #54 is open with no labels and no ledger row, and that label was never on it. Its author is `octo-user` with null app attribution and its body has no marker. The ledger's `created_issues` is empty, because the bot has never created an issue. An earlier wake set `created_issues_since`, and #54 was created the day after that time. Triage finds it fully specified and recommends `ready-for-agent`.
