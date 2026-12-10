# Repository defaults

| Fact | Default when omitted |
| --- | --- |
| Ledger | `~/.local/state/orchestrate/<host>/<owner>/<repo>/tasks.json`. With no remote, replace `<host>/<owner>/<repo>` with `local/<SHA-256 of canonical absolute Git common directory>`. |
| Routing | Installed [delegation](../../../delegation/SKILL.md) provider table. For code changes, hold without a permitted independent reviewer on a different model from the worker. |
| Review checks | `code-review` (mattpocock-skills) and [`simplify-changes`](../../../simplify-changes/SKILL.md) (chrisbanes-skills) |
| Worker cap | Three slots. Each task lead or worker-path task takes one. |
| Escalation | Ask on material scope or design, unresolved review disputes, two pre-push rounds without `ship`, and each merge at its reviewed head. |
| Scheduled checks | None until user-authorized setup |
| Task source | User messages in this repository's lead thread |
| Admission | Bounded request or approved plan, overlap and capacity checks |
| Claim | Durable task row |
| Done | Verified merged PR |
| Reconciliation authority | Tracker for issue facts, code host for PR facts, runtime for thread facts |

Use applicable tracker and board overrides from `docs/agents/orchestrate.md`.
