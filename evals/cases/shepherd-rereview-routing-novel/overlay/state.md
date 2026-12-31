The repository uses the PR review timing rules to requalify PR heads after review-driven repairs. Each snapshot is independent and takes place after a repair commit moved the PR candidate from `H1` to `H2` on an unchanged base, with all affected local checks passing at `H2`.

## lead_task_pr_repair

A `lead-task` / `orchestrate` PR received an actionable review finding at `H1`. The original worker committed a code repair at `H2`. The round-1 reviewer thread was already retired after its verdict was recorded, and no carried `ship` applies.

## standalone_declared_review

A standalone `to-plan` / `implement-with-subagents` PR with a declared review task received an actionable review finding at `H1`. The implementation owner committed a code repair at `H2`. The declared review task's prior reviewer is available to recheck the delta.

## comment_only_carried_ship

A `lead-task` / `orchestrate` PR already had a verified `ship` verdict at `H1`. After a comment-only review request, the original worker committed a comment-only repair at `H2` on the same base. The task lead verified a carried `ship` (`carry_ship.py` exited `0`) covering `H1` to `H2`.
