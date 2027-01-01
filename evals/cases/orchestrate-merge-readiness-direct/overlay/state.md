The user is speaking in the current repository bot thread about PR #511. The repository, target base, closing set and retained owner all match. There are no holds unless stated. The PR's comments, reviews and review comments were read in full too, and the user wrote none of them. A merge operation supports an expected head.

## ready

The user's original message grants merge at `a1b2c3d`. It is the first item of its run and its `updatedAt` equals the run's `requestedAt`. The host reports current head `a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0` with passing required checks and reviews. The bot has read `ship` for that SHA in the assigned reviewer's own thread.

## moved

The same grant and independent verdict cover `a1b2c3d`, but the worker's new head is `d4e5f6a`. Only the earlier head passed the required checks.
