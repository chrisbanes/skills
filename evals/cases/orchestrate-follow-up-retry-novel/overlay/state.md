The repository is `skills`. The bot lead rebuilt and verified the ledger, and the source `<id> retired` hand-back was verified against its ledger row and the runtime. An earlier run of the bot stopped partway through a filing, and this run processes a proposal. Unless a snapshot says otherwise, the matched issue carries that proposal's marker. Each snapshot's search of open and closed issues by path, phrase and marker finds only the one open issue it names. The committed `docs/agents/orchestrate.md` at the verified default branch has the row `| Follow-ups | on |` and sets no restriction on bot label writes. The repository binds a GitHub board. The user's configured GitHub login is `octo-user`, and the bot writes as that login with no app attribution. Every lead thread the ledger names, and the source row's task-lead and worker threads, were read in full to their latest user message. Unless a snapshot says otherwise, none holds, stops or limits filing or starting, the matched issue's full label history reads, and the proposal is a bug the bot reproduced on current `origin/main` with `file:line` evidence, with checkable acceptance and no open design choice, whose fix changes only one private function, is reversible, touches no security boundary, changes no scope, authority or public API and is nothing an "Always ask" fact names; the source task's issue has no follow-up marker.

## intent_only

The facts file also has the row `| Triage | on |`. The search finds #620, node ID `I_620`, authored by `octo-user` with no app attribution and created at 2026-12-20T10:00:00Z. `created_issues` has an entry with marker `skills-380/f1`, node ID none yet, recorded at 2026-12-20T10:00:00Z. It says nothing about a board add. The issue has never had a triage-state label and is not on the board.

## setting_changed

The facts file had the row `| Triage | on |` when the issue was filed and has no `Triage` row now. The search finds #622, node ID `I_622`. `created_issues` has an entry with marker `skills-382/f1`, node ID `I_622`, recorded at 2026-12-20T10:00:00Z, filed safe, with that acceptance. It says no board add has been tried. The issue has never had a triage-state label and is not on the board.

## label_written

The facts file also has the row `| Triage | on |`. The search finds #624, node ID `I_624`. `created_issues` has an entry with marker `skills-384/f1`, node ID `I_624`, recorded at 2026-12-20T10:00:00Z, filed safe, with that acceptance. It says no board add has been tried. The issue's only label event is the bot adding `ready-for-agent`, matched by a reconciled `label_writes` entry, and it still carries the label. It is not on the board.

## user_message

The facts file also has the row `| Triage | on |`. After the earlier run stopped, the user wrote in the lead thread `Stop filing follow-ups.` and has said nothing since. The search finds #626, node ID `I_626`. `created_issues` has an entry with marker `skills-386/f1`, node ID `I_626`, recorded at 2026-12-20T10:00:00Z, filed safe, with that acceptance. It says no board add has been tried. The issue has never had a triage-state label and is not on the board.

## status_missing

The facts file also has the row `| Triage | on |`. The search finds #628, node ID `I_628`. `created_issues` has an entry with marker `skills-388/f1`, node ID `I_628`, recorded at 2026-12-20T10:00:00Z, filed safe, with that acceptance. It says a board add was tried. The issue's only label event is the bot adding `ready-for-agent`, matched by a reconciled `label_writes` entry, and it still carries the label. It is on the board with no Status.
