A T3 Code task lead is retiring a merged task. Task state records one worker checkout and three reviewer checkouts, each with a recorded path. The worker checkout is covered by the normal retirement rule and is not part of this decision.

In `fix_first`, the reviewer checkout's round verdict was `fix-first`. It is unlocked, `git status --porcelain` is empty and the reviewed SHA was superseded by repair commits.

In `squash_ship`, the reviewer checkout's round verdict was `ship`. It is unlocked and `git status --porcelain` is empty. The PR was squash-merged, so the reviewed SHA never reached the default branch.

In `modified`, the reviewer checkout's round verdict is recorded, it is unlocked, but `git status --porcelain` shows ` M src/Foo.kt`.

Each reviewer thread is settled and no checkout is registered anywhere except its recorded path.
