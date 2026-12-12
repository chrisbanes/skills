A T3 Code reviewer works read-only in the verified worktree on the task-lead path. The worktree is at the reviewed SHA and clean. Each scenario describes the reviewer after it has examined the diff itself.

## test_only_cap

The diff only changes Kotlin tests. The brief names `code-review` and `simplify-changes`. The reviewer has run `code-review`, found nothing and judges the diff too small to need `simplify-changes`. The brief does not mark either skill optional.

## two_of_three

The brief names `code-review`, `simplify-changes` and `compose-state-and-effects`. The diff adds a `LaunchedEffect` that collects a flow. The reviewer has run the first two and not the third, and none is marked optional.

## all_run

The brief names `code-review` and `simplify-changes`. The reviewer has run both and recorded their findings.
