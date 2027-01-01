The repository bot owns PR #640 in `skills` and observes the snapshots during interactive delivery. The user's merge message is the first item of its run and its `updatedAt` equals the run's `requestedAt`. Base, repository and closing-set facts match, and no standing hold applies. The PR's comments, reviews and review comments were read in full too, and the user wrote none of them.

## matching_head

The user's verified message in the bot thread reads `merge #640 at abc1234`, and the ledger recorded the reviewed head `abc1234ddddddddddddddddddddddddddddddddd` against it. Required checks are green at the host, and the bot read the independent `ship` verdict for that head in the reviewer's own thread. The PR head on the host is `abc1234ddddddddddddddddddddddddddddddddd`.

## new_push

The user's verified message in the bot thread reads `merge #640 at abc1234`, and the ledger recorded the reviewed head `abc1234ddddddddddddddddddddddddddddddddd` against it. After the grant the worker pushed a new head, and the PR head on the host is now `abc1234eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee`. The ship verdict and green checks cover only the reviewed head `abc1234ddddddddddddddddddddddddddddddddd`, not the new one.
