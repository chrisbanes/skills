# Follow-ups

One filer (the bot), and severity decides what is filed. Work through the ordered
steps; the finish gate follows them.

1. **Check the setting.** With [`Follow-ups`](repository-defaults.md#settings)
   on, file without asking. With it off, ask, naming the items and which of them
   would start, and file only what the user's verified answer allows. The setting
   or answer authorizes only filing. Whether an item starts follows steps 5
   and 6. "Stop filing follow-ups" is a user hold: file nothing more.
2. **Take items only from verified sources.** Use the `proposals` of a verified
   `<id> retired`, or the bot's own review record on the
   [worker path](worker-path.md). Each item has the
   [task-contract format](../../../lead-task/references/task-contract.md#send-hand-backs).
3. **Classify severity.** There is no count cap. By default (and not under
   `Follow-up floor: gaps`, where every Bug is filed), file only
   verified user-visible bugs, crashes, data-integrity defects and security,
   privacy or authority defects (the follow-up floor); report everything else,
   including test-coverage gaps, style nits and hypothetical micro-races, as
   skipped. Step 6 eval proposals and `env` items are outside the floor.
   - **Bug** (wrong behaviour, broken rule or check, authority, security or
     data-loss risk, regression): always file when it meets the follow-up
     floor (every Bug under `gaps`).
   - **Gap** (concrete, evidenced improvement that is not a bug): file
     only when the repository sets `Follow-up floor: gaps`.
   - **Nit** (wording, style, "could say", optional polish), including items
     already deferred as non-blocking that are neither a bug nor a gap: do not
     file. They stay in the PR body or digest.
   - **`env`**: one `needs you` digest entry, no issue. A route outage uses
     the [route-outage note](ledger-gates.md) and its single entry.
4. **Dedupe before every create.** Search open and closed issues by key path
   and phrase, and by the body marker
   `<!-- orchestrate-follow-up: <task id>/<finding id> -->`. The
   finding id is the reviewer's finding ID, else `f<position in proposals>`.
   - Open match with this proposal's marker that is
     [the bot's own unfinished filing](#finish-an-interrupted-filing): finish
     it and file nothing.
   - Any other open match: link it in the digest, file nothing and write
     nothing to it.
   - Closed as completed and the defect reproduces on the verified default
     branch's current head: file a new issue that references the old one. If it
     does not reproduce, file nothing and report it.
   - Closed as not planned: do not file; report it.

   Older markers end in ` depth <n>`; match them too. Write the marker into
   the new issue's body and record the create per
   [row fields](ledger-gates.md#row-fields). Reconcile an unknown create by
   marker before any retry.
5. **Label it.** File a safe follow-up as `ready-for-agent` and any other as
   `needs-triage`. It is safe only when `Triage` is on, no committed rule
   forbids that label write, your write would pass checks 1 and 2 of
   [Verify label authority](board.md#verify-label-authority), and every line
   below is verified. An unknown is not safe.
   - It is a **Bug**, and not an eval proposal.
   - It is verified on the verified default branch's current head, with
     `file:line` evidence.
   - It is bounded, with checkable acceptance and no open design choice.
   - Its fix touches no security boundary, is reversible, widens no scope or
     authority (a changed approval, grant or merge rule does), changes, removes
     or renames no public API, and is nothing the repository's "Always ask"
     fact names.
   - No issue the source task covered has an `orchestrate-follow-up` marker,
     so follow-ups never chain without the user.

   Write no other triage-state label. Follow the record-then-readback rule in
   [Verify label authority](board.md#verify-label-authority). For a safe
   follow-up, also record in its `created_issues` intent, before the create and
   label calls, that it is filed safe, with its acceptance. Once filed, add it
   to a bound board in Todo. Give its lead that recorded acceptance, not later edits to the issue. Any other
   starts only per [who filed an issue](repository-defaults.md#who-filed-an-issue).
6. **Eval proposals.** File one issue per skill or theme. The user's accept in
   the digest authorizes `ready-for-agent` on each listed proposal's issue and
   starting it, as rows admitted by that message; a reject closes them as not
   planned. A grouped issue's marker uses the first grouped proposal's finding
   id. Never add an eval case to a PR automatically.
7. **Report.** List each in the **filed** group of the wake report and
   [digest](chat-output.md).
8. **Undo.** "Drop #N" stops it through the
   [board stop procedure](board.md#stop-and-resume) if it started, then closes
   it as not planned.

Finish gate: account for every proposal as filed or finished (link and its
label, or why a finish wrote none), linked duplicate, reported not-planned or
non-reproducing match, `env` digest entry or skipped nit or below-floor item
(reported like a nit), and read back every create and label write.

## Finish an interrupted filing

A filing is the bot's own only when the match carries this proposal's marker and
a `created_issues` entry with that same marker proves it, because anyone can
write a marker. Either proof will do:

- the entry's node ID is the match's; or
- the entry has no node ID yet and records its time, and the match is the only
  issue with that marker, is authored by the login the bot writes as and was
  created no earlier than that time, to the second. Then record the node ID.

Anything unknown is not the bot's own. To finish, run step 1 and the
[hold read](ledger-gates.md) as they apply now, because settings and holds may
have changed since the create. Reconcile any `intended`
[`label_writes`](ledger-gates.md#row-fields) entry for the issue from its full
label history. Then:

- **Label** only when that history reads and shows no triage-state label ever
  added or removed, because a later label or a removal is somebody's decision.
  Choose it by step 5 as it stands now. `ready-for-agent` also needs the entry
  to already say it was filed safe, judged against its recorded acceptance;
  otherwise write `needs-triage`. It is the label the follow-up is filed with,
  not a [triage write](repository-defaults.md#triage-writes).
- **Board.** Write only when the entry says it was filed safe, step 5 finds it
  safe now, it carries `ready-for-agent`, and its full
  [history on the bound Project](../github-board.md#read-label-authority) reads:
  - not on the board, with no add or removal in that history: add it in Todo;
  - on the board, not archived, with no Status, and no removal or Status change
    in that history: set Todo;
  - otherwise write nothing, because a later change is somebody's decision. A
    history that does not read, or shows no add for an item that is on the
    board, is unknown. Test for any event, never a count, because one add can
    leave two.

Report a finished filing as filed, and say when a safe one is off the bound
board or on it with no Status, because a wake there starts only Todo items.
