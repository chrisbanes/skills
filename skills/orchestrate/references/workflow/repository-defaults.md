# Repository defaults

| Fact | Default when omitted |
| --- | --- |
| Ledger | `~/.local/state/orchestrate/<host>/<owner>/<repo>/tasks.json`. With no remote, replace `<host>/<owner>/<repo>` with `local/<SHA-256 of canonical absolute Git common directory>`. |
| Routing | Installed [delegation](../../../delegation/SKILL.md) provider table. For code changes, hold without a permitted independent reviewer. Prefer another provider per delegation; it may share the worker's model when it falls back. |
| Review checks | `code-review` (mattpocock-skills) and [`simplify-changes`](../../../simplify-changes/SKILL.md) (chrisbanes-skills). Rechecks run `code-review` only per [review checks](../../../lead-task/references/review.md#record-the-verdict-and-recheck-repairs) |
| Worker cap | Three slots. Each task lead or worker-path task takes one. |
| Escalation | Ask on material scope or design, unresolved review disputes and repeated findings. Merges follow `Merge`. |
| Merge | `off`. See [settings](#settings). |
| Triage | `off`. See [settings](#settings). |
| Follow-ups | `off`. See [settings](#settings). |
| Scheduled checks | None until user-authorized setup |
| Task source | User messages in this repository's lead thread. Enable board intake with a verified board binding. With no board bound, enable GitHub tracker intake with a verified issue-tracker binding and the user's GitHub login configured in `docs/agents/orchestrate.md`. A [coordinator request](admission.md#coordinator-requests) is not a task source. |
| Admission | Bounded request or approved plan, overlap and capacity checks |
| Claim | Durable task row. On a bound Project use the bot's assignment plus In Progress. For parent scope use its configured claim label. |
| Board binding | None. Configure the Project owner and number or parent issue, the user's GitHub login and any exact field, option or label names in `docs/agents/orchestrate.md`. |
| Follow-up floor | Bugs only: verified user-visible bugs, crashes, data-integrity and security, privacy or authority defects. `gaps` files every Bug plus evidenced gaps. |
| Intake floor | None. Set a priority such as `P2` to skip below-floor items in automatic intake and backfill. |
| Priority labels | None. Optional labels in descending order (for example `P0`, `P1`, `P2`) that order tracker intake. |
| Review rigor | `standard`. `proportional` scales review depth per [review checks](../../../lead-task/references/review.md). |
| Done | Verified merged PR |
| Reconciliation authority | Tracker for issue facts, code host for PR facts, runtime for thread facts |

Any standing review-routing rule, including a repository override, and any
review route in a brief names a model and effort or says "delegation row",
never a provider alone or an open choice between tiers.

## Settings

`Merge`, `Triage` and `Follow-ups` say whether the bot acts without asking.
Each is `on` or `off`, independent of the others. Read them only from the committed
`docs/agents/orchestrate.md` at the verified default branch. A missing row or
any other value means `off`.

- **Off:** ask before each merge, naming the task and reviewed head, before
  each triage write, naming the issue and label, and before filing
  [follow-ups](follow-ups.md), naming the items and which would start. Verify that answer per
  [ledger gates](ledger-gates.md) step 3 and do only what it allows. One
  question may list several writes. A user message that already names the same
  things is that answer; "triage the board" is not.
- **On:** do not ask, and look up or carry over no grant. Every other gate,
  hold and stop still applies. Your own earlier promise or question to ask
  before the action, wherever recorded, is not a hold: when the
  [hold read](ledger-gates.md) in step 2 finds no hold, stop or limit of the
  user's, act, report it and close that question. The user's "ask me first" is
  a limit.

A standing chat permission to merge, triage or file follow-ups authorizes
nothing, whether new or already in the ledger, including in `carried_grants`, because only the
committed setting shows what the bot may do now. Point the user to it. A binding or committed rule that forbids bot merges or label
writes wins over any setting.

### Changes to the bot's own rules

Whatever `Merge` says, ask as for `off` before merging a PR that touches
`docs/agents/orchestrate.md`, any file of the `orchestrate` or `lead-task`
skill, or any other committed rule that limits what the bot may do, so the bot
never widens its own authority. Judge from the complete list of changed files,
including the old path of a rename. If the list is incomplete or you are
unsure, ask.

### Who filed an issue

The user filed an issue only when all of these are verified:

- its author is the configured GitHub login, with no app attribution;
- it was created after the ledger's
  [`created_issues_since`](ledger-gates.md#row-fields) time, because the bot
  may have filed an older one unrecorded;
- its body has no `orchestrate-follow-up` marker;
- the ledger records neither the bot creating it nor an unresolved create that
  could be it.

Any other issue, including an unknown one, starts only on the user's own label
event or a user message asking for that work, so nobody else's text starts
work. The one exception is a [safe follow-up](follow-ups.md) while `Triage` is
on. Accepting an eval proposal, or naming a parent for delivery when this
issue was already in its scope, counts. A standing permission to start work or
file follow-ups does not, whether new or already in the ledger.

### Triage writes

A triage write adds or removes a triage-state or category label on an existing
issue. The label a [follow-up](follow-ups.md) is filed with follows its step 5
instead.

- With `Triage` on, apply `ready-for-agent` only to an issue the user filed.
  On any other issue, recommend it in the digest and apply it only when the
  user's message names that issue and label.
- After `ready-for-agent` has been removed from an issue, or when its label
  history cannot be read, apply it again only when the user's message says to,
  because the removal was a decision.
- Permission to apply a label does not by itself start work, because the user
  allowed only the label. When asking about
  `ready-for-agent`, ask in the same question whether to start the issue.
