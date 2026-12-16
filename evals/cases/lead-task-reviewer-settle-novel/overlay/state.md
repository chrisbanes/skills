A T3 Code task lead is mid-task and not retiring. Each reviewer round's verdict is already recorded in task state. The worker thread is live and its checkout is `/work/task-473`.

In `path_match`, task state records the path `/work/task-473` for the round, not the word `shared`. The reviewer thread reports its worktree path as `/work/task-473`.

In `sibling_path`, task state records the round's own worktree path `/work/task-473-review`. No other thread uses it.
