# Follow-ups

One filer (the bot), severity decides what is filed, at most one user gate, all
under a revocable grant. The ordered steps below finish with the gate at the
end.

1. **Check the grant.** Run only under a follow-up grant recorded from the
   user's verified lead-thread message, verified like the start grant under
   [ledger gates](ledger-gates.md) step 3. "Stop filing follow-ups" revokes it.
   With no grant or an uncertain one, file nothing and ask before filing, as
   the digest does.
2. **Take items only from verified sources.** Use the `proposals` of a verified
   `<id> retired`, or the bot's own review record on the
   [worker path](worker-path.md). Task leads and workers never file issues or
   apply labels. Each item reads `<kind>: <one line>; evidence <path:line at SHA
   or finding id>; acceptance <checkable line>`, with kind `defect`, `gap`,
   `eval` or `env`.
3. **Classify severity.** There is no count cap.
   - **Bug** (wrong behaviour, broken rule or check, authority, security or
     data-loss risk, regression): always file, then apply step 5.
   - **Gap** (concrete, evidenced improvement that is not a bug): file
     `needs-triage`.
   - **Nit** (wording, style, "could say", optional polish), including items
     already deferred as non-blocking that are neither a bug nor a gap: do not
     file. They stay in the PR body or digest.
   - **`env`**: one `needs you` digest entry, no issue.
4. **Dedupe before every create.** Search open and closed issues by key path
   and phrase, and by the body marker
   `<!-- orchestrate-follow-up: <task id>/<finding id> depth <n> -->`.
   - Open match: link it in the digest and file nothing.
   - Closed as completed and the defect reproduces on current `origin/main`:
     file a new issue that references the old one.
   - Closed as not planned: do not file; report it.

   Reconcile an unknown create by marker before any retry.
5. **Choose the label.** `ready-for-agent` only when all hold: verified on
   current `origin/main` with file:line evidence; bounded, with checkable
   acceptance; no open design choice; not an eval proposal; nothing on the
   needs-the-user list; source depth 0. Otherwise `needs-triage`. Always use
   `needs-triage` for the needs-the-user list: a security boundary crossing;
   widened scope or authority, or a changed approval, grant or merge rule; an
   irreversible operation; a public API change, removal or rename.
   Depth: when the source task was itself an auto-filed follow-up (marker depth
   at least 1), a bug is still filed but only `needs-triage`. The new marker
   depth is the source depth plus 1.
6. **Eval proposals.** File as `needs-triage`, one issue per skill or theme.
   The user's single accept in the digest promotes them to `ready-for-agent`
   and queues them; a reject closes them as not planned. Never add an eval case
   to a PR automatically.
7. **File and label.** Record the intended issue, label and write window in the
   ledger before the call, then read back. The label is a bot write and grants
   no [label authority](board.md#verify-label-authority). A queued follow-up
   row's authority pointer is the follow-up grant message plus the standing
   start grant.
8. **Queue.** `ready-for-agent` follow-ups enter the existing standing start
   grant after the user's ordered items, first in first out, under the existing
   overlap rule and capacity. With no start grant, list them in the digest only.
9. **Report.** The wake report and the digest carry a **filed** group: link,
   label, source task and depth.
10. **Undo.** "Unqueue #N", or the user removing the label, sets `needs-triage`,
    drops it from the queue and follows the
    [board stop procedure](board.md#stop-and-resume) if it started. "Drop #N"
    closes it as not planned.

Finish gate: account for every proposal as filed (link and label), linked
duplicate, reported not-planned match, `env` digest entry or skipped nit, and
read back every create and label write.
