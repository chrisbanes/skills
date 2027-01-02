# Repository defaults

| Fact | Default when omitted |
| --- | --- |
| Ledger | `~/.local/state/orchestrate/<host>/<owner>/<repo>/tasks.json` (`local/<SHA-256 of Git common dir>` when no remote) |
| Routing | Installed [delegation](../../../delegation/SKILL.md) provider table; prefer another provider for review, falling back to worker's model (hold if no independent reviewer) |
| Review checks | `code-review` (mattpocock-skills) + [`simplify-changes`](../../../simplify-changes/SKILL.md) (chrisbanes-skills); rechecks run `code-review` only per [review checks](../../../lead-task/references/review.md#record-the-verdict-and-recheck-repairs) |
| Worker cap | 3 slots (1 per task lead or worker-path task) |
| Escalation | Ask on material scope/design; review disputes and repeated findings go to a tie-break, not the user, except as [review escalation](../../../lead-task/references/review.md#escalate-review-rounds) lists; merges follow `Merge` |
| Merge / Triage / Follow-ups | `off` / `off` / `off` ([settings](#settings)) |
| Scheduled checks | None until user-authorized setup |
| Task source | User messages in lead thread, or in the CTO thread once [verified](admission.md#cto-pointers); board or GitHub tracker intake when configured |
| Admission / Claim / Done | Bounded scope + overlap + capacity / durable row (+ Project assignment/In Progress or parent claim label) / verified merged PR |
| Board binding | None (configure Project owner/number or parent issue, user GitHub login, and exact field/label names in `docs/agents/orchestrate.md`) |
| Follow-up floor | Bugs only (verified user-visible bugs, crashes, data-integrity, security/privacy/authority); `gaps` adds evidenced gaps |
| Intake floor / Priority labels | None / None (optional descending labels e.g. `P0`, `P1`, `P2`) |
| Review rigor | `standard` (`proportional` scales depth per [review checks](../../../lead-task/references/review.md)) |
| Reconciliation authority | Tracker for issues, code host for PRs, runtime for threads |

Review routing rules must name a model+effort or `"delegation row"`, never a
bare provider or open tier choice.

## Settings

`Merge`, `Triage`, and `Follow-ups` are `on` or `off`, read solely from
committed `docs/agents/orchestrate.md` on the verified default branch (missing
or invalid = `off`). Standing chat permissions authorize nothing—point the user
to the committed file. A binding rule forbidding merges or label writes wins.

- **`off`:** ask before acting (naming task + reviewed head for merge, issue +
  label for triage, items + auto-start status for follow-ups) and verify the
  user's reply per [ledger gates](ledger-gates.md) step 3.
- **`on`:** act without asking once the [stop check](ledger-gates.md#stop-check) and all
  other gates pass (an earlier bot question to ask is not a hold, but a user's
  "ask me first" is).

### Changes to the bot's own rules

Rule files are `docs/agents/orchestrate.md`, the `orchestrate` and `lead-task`
skills (scripts included), and any other committed rule limiting the bot. Read
the PR's complete file list (including rename origins) and the full diff of any
rule file in it at the reviewed head. Even with `Merge: on`, ask before merging
when any of these holds:

1. The PR touches `docs/agents/orchestrate.md` or this file
   (`repository-defaults.md`), so a change to this rule always asks.
2. An added, removed, or moved line changes a rule file's rule on:
   - **approval:** who may approve, what counts as the user's word, when an
     agent must ask, hold, or stop, holds and overrides;
   - **merge:** what must hold before a push or merge, who may merge;
   - **access:** what an agent or script is permitted to read, write, delete,
     label, or start; which identities, threads, and triggers are trusted.
3. You cannot tell: the file list or a diff is incomplete, or an edit's effect
   is unclear.

Otherwise merge under `Merge`, as for wording that keeps every rule's meaning,
report format, how a tool does an already permitted job, and tests.

### Who filed an issue

An issue counts as user-filed only when its author matches the configured
GitHub login with `performed_via_github_app == null`, it was created after the
ledger's [`created_issues_since`](ledger-gates.md#row-fields) time (older
issues may be unrecorded bot creates), its body has no `orchestrate-follow-up`
marker, and the ledger records neither the bot creating it nor an unresolved
create that could be it. Any other issue starts only on the user's own label
event or explicit message—including an eval proposal
[accepted in the digest](follow-ups.md) or a sub-issue already attached when
the user sent a [parent-delivery request](named-issue.md#admit-the-scope)
(exception: a [safe follow-up](follow-ups.md) while `Triage` is `on`).

### Triage writes

- With `Triage: on`, apply `ready-for-agent` only to user-filed issues; for
  others, recommend it in the digest and apply only when the user names the
  issue and label.
- After `ready-for-agent` was removed (or if label history is unreadable),
  re-apply only on explicit user instruction.
- Permission to apply a label does not itself start work; when asking about
  `ready-for-agent`, also ask whether to start the issue.
