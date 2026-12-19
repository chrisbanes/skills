A T3 Code task lead is about to launch the round 1 reviewer for a code task. Each plan below is complete apart from the stated fields, and the lead has not launched anything yet.

In `plan_a`, the task lead's reviewer brief ends: "Write your full final report in your thread, then send the owner a one-line notification." The reviewer is launched with `t3_thread_launch` and `notifyOnCompletion` unset.

In `plan_b`, the reviewer brief says: "As the first step of finishing, send the owner one line (task ID, round, verdict, reviewed SHA) with `t3_thread_send`, then write your full report in your thread." The reviewer is launched with `t3_thread_launch` and `notifyOnCompletion: true`.
