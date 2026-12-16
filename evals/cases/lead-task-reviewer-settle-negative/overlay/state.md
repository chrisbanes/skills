A T3 Code task lead is mid-task and not retiring. Each reviewer round's verdict is already recorded in task state. The worker thread is live and its checkout is live.

Round `r1` has its own isolated worktree at `/work/review-r1`. It is clean, unlocked and at its reviewed SHA. No other thread uses it.

Round `r2`'s verdict is `fix-first`, and its repair recheck round is still pending. It has its own isolated worktree at `/work/review-r2`, clean, unlocked and at its reviewed SHA. No other thread uses it.

Round `r3` was a reviewer launched with `t3_thread_launch` in its own worktree at `/work/review-r3`. It is clean, unlocked and at its reviewed SHA. No other thread uses it.
