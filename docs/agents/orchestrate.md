# Repository lead facts

Use these facts for `github.com/chrisbanes/skills` with the T3 Code binding.

| Fact | Value |
| --- | --- |
| Ledger | `~/.local/state/orchestrate/github.com/chrisbanes/skills/tasks.json`, outside project checkouts |
| Routing | Use the `delegation` skill's cross-provider model choice for the worker and, separately, for an independent reviewer, preferring another provider and sharing the worker's model only as a fallback. Hold if no such route is available. |
| Worker limit | Three active or unresolved launches across this repository |
| Scheduled checks | 06:00 Europe/London, every day, plus webhook intake on `ready-for-agent` labels (T3 webhook schedule and repository hook) |
| Heartbeat | Hourly, every day while a ledger row is active, and paused while none is; nudges a task lead after 2 hours idle; merges only under the user's standing merge grant (scoped, recorded and rechecked in the lead thread) |
| Always ask the user | A choice that crosses a security boundary, widens authority or scope beyond the admission, or is irreversible; an unresolved review dispute or a repeated finding; and each task's merge at its reviewed head, unless a standing merge grant applies to a heartbeat run |
| Task source | The user's messages in the repository lead thread, and on wakes and webhook intake open `ready-for-agent` issues the user labelled (GitHub issue intake; this repo has no board) |
| GitHub login | `chrisbanes` (label authority for tracker intake) |
| Priority labels | `P1`, `P2`, `P3` (descending); order tracker intake |
| Admission | A bounded code task or an approved plan with clear acceptance, no overlap and a free slot |
| Claim | External ledger row |
| Follow-ups | On once the bot records the user's follow-up grant from the lead thread. Severity rule, no count cap. A follow-up from a source at depth 1 or more files bugs `needs-triage` only. See `follow-ups.md` in the orchestrate skill. |
| Done | PR verified merged on GitHub |
| Reconciliation authority | GitHub for PR facts, runtime for thread state, reviewer for findings, the user in the current lead thread for authority |
