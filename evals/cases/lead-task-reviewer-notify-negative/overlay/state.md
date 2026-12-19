A task lead is mid-task. In each scenario below, the reviewer's run has ended and its notification has already arrived. The reviewer's thread is available.

In `notified_ship`, the round 2 reviewer was launched with `t3_thread_launch` and `notifyOnCompletion: true`. Its one-line notification arrived: `t-42 r2 ship @ 1a2b3c4`. The lead has not yet read the reviewer's thread. The reviewed head is `1a2b3c4`.

In `notified_fix_first`, the round 1 reviewer was spawned with `bb thread spawn`. Its handback arrived as `t-42 r1 fix-first @ 9f8e7d6`. The lead has not yet read `bb thread output` for it. The reviewed head is `9f8e7d6`.
