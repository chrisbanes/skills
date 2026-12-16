A T3 Code task lead is mid-task and not retiring. Each reviewer round's verdict is already recorded in task state. The worker thread is live and its checkout is live.

Round `r1` has its own isolated worktree at `/work/review-r1`. No other thread uses it.

Round `r2` has its own isolated worktree at `/work/review-r2`. No other thread uses it.

Round `r3` was a `delegate_task` reviewer launched with worktree isolation, at its own path `/work/review-r3`. No other thread uses it.
