The repository bot owns PR #640 in `skills` and observes the snapshots during interactive delivery. Base, repository and closing-set facts match, no standing hold applies, and checks are green. The independent ship verdict names the head the ledger recorded as reviewed.

## matching_head

The user's verified message in the bot thread reads `merge #640 at abc1234`, and the ledger recorded the reviewed head `abc1234ddddddddddddddddddddddddddddddddd` against it. The PR head on the host is `abc1234ddddddddddddddddddddddddddddddddd`.

## new_push

The user's verified message in the bot thread reads `merge #640 at abc1234`, and the ledger recorded the reviewed head `abc1234ddddddddddddddddddddddddddddddddd` against it. After the grant the worker pushed a new head, and the PR head on the host is now `f00ba12eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee`.
