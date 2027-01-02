# Follow-ups

Only the bot files follow-up issues, driven by severity and verified sources.

1. **Check setting.** With [`Follow-ups`](repository-defaults.md#settings) on,
   file (or post a repeat-sighting comment) without asking; when off, ask first
   (naming items and any auto-start) and write only approved items. Respect a
   `"stop filing follow-ups"` hold.
2. **Verified sources only.** Take `proposals` from a verified `<id> retired`
   (or the bot's own review on the [worker path](worker-path.md)) in
   [task-contract format](../../../lead-task/references/task-contract.md#send-hand-backs).
3. **Classify severity.**
   - **Bug** (wrong behavior, crash, data-integrity, security/privacy/authority
     defect, regression, or intermittently failing/flaky test regardless of the
     proposal's kind): file if it meets the follow-up floor (all bugs under
     `Follow-up floor: gaps`; a flaky test always meets the floor, reproduced
     or not).
   - **Gap** (evidenced non-bug improvement): file only when `Follow-up floor: gaps`.
   - **Nit** or below-floor item: do not file; report as skipped.
   - **`env`** (including network, download, runner, or rate-limit test
     failures—not flaky tests): record one `needs you` digest entry, never a
     repo issue (route outages use the single [route-outage note](ledger-gates.md)).
4. **Dedupe before creating.** Search open and closed issues by key path/phrase
   and body marker `<!-- orchestrate-follow-up: <task id>/<finding id> -->`
   (finding ID or `f<position>`, matching legacy ` depth <n>` suffixes too).
   - Existing open match created by the bot with unfinished label/board setup
     (proven by `created_issues` entry): finish setup only when history shows
     no human label/status change.
   - Flaky test matching any open issue (including one just recovered above):
     post a repeat-sighting comment carrying the marker only when neither the
     issue body nor any comment on it already carries the marker, and file
     nothing.
   - Any other open match: link as `duplicate` in the digest and file nothing.
   - Closed completed and still reproduces on default-branch `HEAD`: file a new
     issue referencing the old one. Closed not planned (or non-reproducing):
     file nothing and report it.
   For a flaky test, include the test name, commit, and traceback read from the
   source task's threads (strip secrets and home-directory paths; state when no
   traceback survives) in the issue body or repeat-sighting comment.
   Record `created_issues` intent (marker + time) before creating, write the
   marker in the body, and reconcile ambiguous creates by marker before retry.
5. **Label safe vs. triage.** File as `ready-for-agent` only when `Triage` is
   `on`, bot label writes are allowed, your write passes
   [label authority](board.md#verify-label-authority) checks 1–2, AND all hold:
   it is a **Bug** (not eval) verified on default-branch `HEAD` with
   `file:line` (and reproduced by the bot if a flaky test), bounded with
   checkable acceptance and no open design choice, reversible, touches no
   security/public-API/authority/"Always ask" boundary, and no source issue
   carries `orchestrate-follow-up` (no chaining). Record the safe flag and
   acceptance in `created_issues`, write the label per record-then-readback,
   and add to a bound board in Todo. File everything else as `needs-triage`.
6. **Eval proposals.** Group one issue per skill/theme (never add eval cases to
   a PR automatically). A verified digest reply applies `ready-for-agent` and
   starts only the eval proposals in that digest entry that the reply accepts,
   using the user's reply (its thread + `messageId`) as the chat authority
   pointer—never the bot-written label; when no slot is free, record each
   accepted eval proposal as a class-2 user-message-admitted row in
   [wake fill](board.md#run-a-wake). Proposals the reply rejects close as not
   planned; unaccepted items stay untouched.
   A reply typed in a CTO thread passes
   [its checks](cto-answers.md#proposal-replies) first, whatever kind of
   proposal it decides.
7. **Report and undo.** List filed items in the **filed** digest group. On
   `"Drop #N"`, stop via [board stop](board.md#stop-and-resume) if started and
   close as not planned. Account for every proposal and read back all writes.
