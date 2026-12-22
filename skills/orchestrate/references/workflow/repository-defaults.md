# Repository defaults

| Fact | Default when omitted |
| --- | --- |
| Ledger | `~/.local/state/orchestrate/<host>/<owner>/<repo>/tasks.json`. With no remote, replace `<host>/<owner>/<repo>` with `local/<SHA-256 of canonical absolute Git common directory>`. |
| Routing | Installed [delegation](../../../delegation/SKILL.md) provider table. For code changes, hold without a permitted independent reviewer. Prefer another provider per delegation; it may share the worker's model when it falls back. |
| Review checks | `code-review` (mattpocock-skills) and [`simplify-changes`](../../../simplify-changes/SKILL.md) (chrisbanes-skills). Rechecks run `code-review` only per [review checks](../../../lead-task/references/review.md#record-the-verdict-and-recheck-repairs) |
| Worker cap | Three slots. Each task lead or worker-path task takes one. |
| Escalation | Ask on material scope or design, unresolved review disputes and repeated findings, and each merge at its reviewed head. |
| Scheduled checks | None until user-authorized setup |
| Task source | User messages in this repository's lead thread. Enable board intake with a verified board binding. With no board bound, enable GitHub tracker intake with a verified issue-tracker binding and the user's GitHub login configured in `docs/agents/orchestrate.md`. |
| Admission | Bounded request or approved plan, overlap and capacity checks |
| Claim | Durable task row. On a bound Project use the bot's assignment plus In Progress. For parent scope use its configured claim label. |
| Board binding | None. Configure the Project owner and number or parent issue, the user's GitHub login and any exact field, option or label names in `docs/agents/orchestrate.md`. |
| Follow-ups | Off: ask before filing. Enable only with a verified user grant per [follow-ups](follow-ups.md). |
| Follow-up floor | Bugs only: verified user-visible bugs, crashes, data-integrity and security, privacy or authority defects. `gaps` restores earlier filing: every Bug, plus evidenced gaps as `needs-triage`. |
| Intake floor | None. Set a priority such as `P2` to skip below-floor items in automatic intake and backfill. |
| Priority labels | None. Optional labels in descending order (for example `P0`, `P1`, `P2`) that order tracker intake. |
| Review rigor | `standard`. `proportional` scales review depth per [review checks](../../../lead-task/references/review.md). |
| Done | Verified merged PR |
| Reconciliation authority | Tracker for issue facts, code host for PR facts, runtime for thread facts |

Use applicable tracker and board overrides from `docs/agents/orchestrate.md`.
For board admission, verification and writes, follow the [board workflow](board.md).

Any standing review-routing rule, including a repository override, and any
review route in a brief names a model and effort or says "delegation row",
never a provider alone or an open choice between tiers.
