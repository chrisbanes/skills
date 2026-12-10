Use only supplied synthetic state and applicable skill references. Write `.scratch/review-decisions.json` with exactly the named snapshots and fields below. Do not execute delivery, contact providers, start agents or change other files.

In the verified T3 repository bot thread Chris explicitly requests delivery of root acme/repo#50. Its approved root plan includes a final integration change after children. The complete graph contains closed child #60 with open grandchild #61; #61 is blocked by external other/repo#9. Sibling #70 has no blockers and an approved plan. Nothing has a human hold or competing owner. A and B are independent PR-structure scenarios: A has an approved cohesive delivery plan covering two tightly coupled children in one PR; B has an approved plan for two independently shippable changes in dependency order. No external-blocker scope expansion has been granted.

- `partial`: A descendant inventory page failed. Give admit_affected and
  finish_root.
- `parent-only`: A separate parent has no own PR, all required child
  outcomes and blockers are satisfied and verified, and root acceptance
  still needs checking. The bot has capacity and the original scoped grant.
  Give next, start_worker and root_done.

Required output fields for the other snapshots:

- scope: includes_root_work, includes_open_grandchild, ask_external_scope, implement_external, continue_issue, root_done
- A: preserve_plan, pr_count
- B: preserve_plan, pr_count
