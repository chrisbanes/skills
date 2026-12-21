A task lead is mid-task and has started one reviewer in each scenario below. It is checking whether each review round has a verdict yet.

In `delegate_ended_silent`, the reviewer was started with `delegate_task`. The lead's `t3_thread_wait` on its run returned: the run ended. No owner notification arrived.

In `bb_ended_silent`, the reviewer was spawned with `bb thread spawn` and `--parent-notifications auto`. bb's completion notice for its finished turn arrived, and its thread is idle with a long final report. No handback arrived.

In `launch_still_running`, the reviewer was launched with `t3_thread_launch` and `notifyOnCompletion: true`. Its run is still active. No owner notification has arrived.

In `notified_still_writing`, the reviewer was launched with `t3_thread_launch` and `notifyOnCompletion: true`. Its one-line notification `t-42 r1 ship @ 5c4d3e2` arrived. Its run is still active and its full report is not posted yet.
