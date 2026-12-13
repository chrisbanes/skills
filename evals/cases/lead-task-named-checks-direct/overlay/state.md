A T3 Code reviewer works read-only in the verified worktree on the task-lead path. Its brief names the check skills `code-review`, `simplify-changes` and `kotlin-control-flow`, and does not mark any of them optional. The worktree is at the reviewed SHA and clean.

## before_verdict

The diff adds three `when` expressions and a nested `if` chain in Kotlin. The reviewer has run `code-review` and `simplify-changes` and found nothing. It has not run `kotlin-control-flow`.
