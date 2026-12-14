# Follow-ups

One filer (the bot), and severity decides what is filed, all under a revocable
grant. Work through the ordered steps; the finish gate is at the end.

1. **Check the grant.** Run only under a follow-up grant recorded from the
   user's verified lead-thread message, verified under
   [ledger gates](ledger-gates.md) step 3 with its ID, scope and revocation
   recorded. "Stop filing follow-ups" revokes it: file nothing more, move
   unstarted queued follow-ups to the digest, and let started rows continue
   unless the user stops them. With no grant or an uncertain one, file nothing
   and ask before filing, as the digest does.
2. **Take items only from verified sources.** Use the `proposals` of a verified
   `<id> retired`, or the bot's own review record on the
   [worker path](worker-path.md). Each item has the
   [task-contract format](../../../lead-task/references/task-contract.md#task-lead-brief-and-hand-backs).
   Task leads and workers never file issues or apply labels.
3. **Classify severity.** There is no count cap. By default (and not under
   `Follow-up floor: gaps`, where every Bug is filed), file only
   verified user-visible bugs, crashes, data-integrity defects and security,
   privacy or authority defects (the follow-up floor); report everything else,
   including test-coverage gaps, style nits and hypothetical micro-races, as
   skipped. Step 6 eval proposals and `env` items are outside the floor.
   - **Bug** (wrong behaviour, broken rule or check, authority, security or
     data-loss risk, regression): always file when it meets the follow-up
     floor (every Bug under `gaps`), then apply step 5.
   - **Gap** (concrete, evidenced improvement that is not a bug): file
     `needs-triage` only when the repository sets `Follow-up floor: gaps`.
   - **Nit** (wording, style, "could say", optional polish), including items
     already deferred as non-blocking that are neither a bug nor a gap: do not
     file. They stay in the PR body or digest.
   - **`env`**: one `needs you` digest entry, no issue. A route outage uses
     the [route-outage note](ledger-gates.md) and its single entry.
4. **Dedupe before every create.** Search open and closed issues by key path
   and phrase, and by the body marker
   `<!-- orchestrate-follow-up: <task id>/<finding id> depth <n> -->`. The
   finding id is the reviewer's finding ID, else `f<position in proposals>`.
   - Open match: link it in the digest and file nothing.
   - Closed as completed and the defect reproduces on current `origin/main`:
     file a new issue that references the old one. If it does not reproduce,
     file nothing and report it.
   - Closed as not planned: do not file; report it.

   Write the marker into the new issue's body. Reconcile an unknown create by
   marker before any retry.
5. **Choose the label.** `ready-for-agent` only when all hold: Bug severity;
   verified on current `origin/main` with file:line evidence; bounded, with
   checkable acceptance; no open design choice; not an eval proposal; nothing
   on the needs-the-user list; source depth 0. Otherwise `needs-triage`.
   Always use `needs-triage` for the needs-the-user list: a security boundary
   crossing; widened scope or authority, or a changed approval, grant or merge
   rule; an irreversible operation; a public API change, removal or rename.
   Depth: a source with no marker has depth 0. When the source task was itself
   an auto-filed follow-up (marker depth at least 1), a bug is still filed but
   only `needs-triage`. The new marker depth is the source depth plus 1.
6. **Eval proposals.** File as `needs-triage`, one issue per skill or theme.
   The user's single accept in the digest promotes them to `ready-for-agent`
   and queues them; a reject closes them as not planned. The accept authorizes
   the label only; the queued row's `Authority:` stays the follow-up grant per
   step 8. A grouped issue's marker uses the first grouped proposal's finding
   id. Never add an eval case to a PR automatically.
7. **File and label.** Follow the record-then-readback rule in
   [Verify label authority](board.md#verify-label-authority). The label is a
   bot write and grants no label authority.
8. **Queue.** Start authority is one verified lead-thread user message: the
   follow-up grant message, whose verified scope must cover queueing and
   starting bot-filed follow-ups. It is the queued row's single
   `Authority:` pointer. Queue `ready-for-agent` follow-ups as class 4 of the
   [wake fill](board.md#run-a-wake), first in first out by filing time, under
   the existing capacity and overlap rules. Queue only a follow-up whose
   `ready-for-agent` label is the bot's own step 7 write of a step 5 label or
   the result of the user's verified step 6 accept; handle any other label
   under [Verify label authority](board.md#verify-label-authority). If no
   verified message authorizes starting them, list them in the digest only.
   This adds or changes no start or merge grant.
9. **Report.** The wake report and the digest carry a **filed** group, one line
   each: `<source task> filed <issue link>, <label>, depth <n>`. List an
   open-match duplicate in it, marked `duplicate`.
10. **Undo.** "Unqueue #N", or the user removing the label, sets `needs-triage`,
    drops it from the queue and follows the
    [board stop procedure](board.md#stop-and-resume) if it started. "Drop #N"
    first applies that unqueue and stop path, then closes it as not planned.

Finish gate: account for every proposal as filed (link and label), linked
duplicate, reported not-planned or non-reproducing match, `env` digest entry or
skipped nit or below-floor item (reported like a nit), and read back every
create and label write.
