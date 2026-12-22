A lead is running under a calling workflow that states its own review rules. Those rules are quoted in each scenario.

In `required_review`, the workflow says: `Every change gets an independent review before acceptance.` The worker's diff corrects a typo in a comment, and no review has run.

In `longer_limit`, the workflow says: `Run up to five review rounds before asking the user.` The third round returned `fix-first` and the worker has handed back a repair.

In `tie_break`, the workflow says: `After the third round without ship, an adjudicating agent decides how to proceed; do not ask the user.` The third round has just returned `fix-first`.
