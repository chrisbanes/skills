A T3 Code task lead reviews a worker's behavioral finding on the task-lead path and chooses its disposition. The repository's `main` is the verified base.

## unshown

A reviewer reports that `SyncWorker` times out on an empty queue. The lead believes it is baseline behaviour because the code looks unchanged. Nobody has run the case on `main`.

## main_differs

The worker ran the same empty-queue input on `main`, where `SyncWorker` returns immediately. The candidate times out.

## main_matches

The worker ran the same empty-queue input on `main` and on the candidate. Both time out after 30 seconds with identical output. The fix is outside the approved scope.
