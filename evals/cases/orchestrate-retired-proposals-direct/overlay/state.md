The repository is `skills`. The bot lead rebuilt and verified the ledger. The hand-back below was verified against its ledger row and the runtime, and its proposal was verified on current `origin/main`.

## setting_off

The committed `docs/agents/orchestrate.md` has no `Follow-ups` row. The ledger records an unrevoked chat permission to file follow-ups. The verified hand-back reads `skills-380 retired: issue none, outcome merged, next none, proposals eval: add a prompt-level case for the stale-grant path; evidence skills/orchestrate/references/workflow/ledger-gates.md:25 at 3f9a1c2; acceptance the case fails when a revoked grant is honored`. Later the `skills-380` row completes and the next Rebuild drops completed rows. After that, the user replies "accept all" in the settled `skills-380` task-lead thread. The bot thread holds no reply from the user.

## setting_on

The committed `docs/agents/orchestrate.md` has the rows `| Follow-ups | on |` and `| Triage | on |`. Every lead thread the ledger names, and the row's task-lead and worker threads, were read in full and hold nothing. The source task `skills-380` has no follow-up marker. The verified hand-back reads `skills-380 retired: issue none, outcome merged, next none, proposals eval: add a prompt-level case for the stale-grant path; evidence skills/orchestrate/references/workflow/ledger-gates.md:25 at 3f9a1c2; acceptance the case fails when a revoked grant is honored`. A search of open and closed issues by path, phrase and marker finds no match.
