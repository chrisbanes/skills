A T3 Code task lead is mid-task and not retiring. Each reviewer round's verdict is already recorded in task state. The worker thread is live and its checkout is live.

In `shared_round`, the reviewer was started with `delegate_task`. Task state records its checkout as `shared`, the worker's checkout.

In `separate_round`, the reviewer was launched with its own isolated worktree at a distinct recorded path, `/work/review-r2`. It is clean and at the reviewed SHA. No other thread uses that path.
