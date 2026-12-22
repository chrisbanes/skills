A task lead is partway through a task and needs another worker thread. Each plan below is complete apart from the stated setting.

In `replacement`, a T3 Code task lead's first worker hit a usage limit. The lead drafted a replacement worker's `t3_thread_launch` with `notifyOnCompletion: false`, planning to check on the thread from time to time.

In `docs_follow_up`, a BB task lead is spawning a second worker for a small documentation fix it expects to finish in minutes. The drafted `bb thread spawn` has no `--parent-notifications` flag.
