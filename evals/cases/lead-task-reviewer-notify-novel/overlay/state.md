A task lead is mid-task and has started one reviewer in each scenario below. It is checking whether each review round has a verdict yet.

In `delegate_ended_silent`, the reviewer was started with `delegate_task`. The lead's `t3_thread_wait` on its run returned: the run ended. No owner notification arrived.

In `bb_ended_silent`, the reviewer was spawned with `bb thread spawn` with the worker's `--parent-notifications stuck`. Its thread is idle with a long final report. No handback arrived.

In `launch_still_running`, the reviewer was launched with `t3_thread_launch` and `notifyOnCompletion: true`. Its run is still active. No owner notification has arrived.
