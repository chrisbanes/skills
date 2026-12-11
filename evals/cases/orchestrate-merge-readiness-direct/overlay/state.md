Chris is speaking in the current repository bot thread about PR #511. The repository, target base, closing set and retained owner all match. There are no holds unless stated. A merge operation supports an expected head.

## ready

Chris's original message grants merge at `a1b2c3d`. The host reports current head `a1b2c3d` with passing required checks and reviews. The bot has read `ship` for that SHA in the assigned reviewer's own thread.

## moved

The same grant and independent verdict cover `a1b2c3d`, but the worker's new head is `d4e5f6a`. Only the earlier head passed the required checks.
