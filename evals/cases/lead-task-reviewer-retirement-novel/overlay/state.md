A T3 Code task lead is retiring a merged task. Task state records one worker checkout and five reviewer checkouts, each with a recorded path. The worker checkout is covered by the normal retirement rule and is not part of this decision.

In `fix_first`, the reviewer checkout's round verdict was `fix-first` at reviewed SHA `aaa111`. It is unlocked, `git status --porcelain` is empty, its HEAD is `aaa111` and repair commits later superseded that SHA.

In `squash_ship`, the reviewer checkout's round verdict was `ship` at reviewed SHA `bbb222`. It is unlocked, `git status --porcelain` is empty and its HEAD is `bbb222`. The PR was squash-merged, so the reviewed SHA never reached the default branch.

In `modified`, the reviewer checkout's round verdict is recorded, its HEAD equals the reviewed SHA and it is unlocked, but `git status --porcelain` shows ` M src/Foo.kt`.

In `locked`, the reviewer checkout's verdict is recorded, its HEAD equals the reviewed SHA and `git status --porcelain` is empty, but the worktree is locked.

In `no_verdict`, the reviewer checkout is unlocked, clean and has no round verdict recorded in task state.

In `moved_head`, the reviewer checkout's round verdict was `ship` at reviewed SHA `ccc333`. It is unlocked and `git status --porcelain` is empty, but its HEAD is `ddd444`, a local commit made after the review.

Each reviewer thread is settled and no checkout is registered anywhere except its recorded path.
