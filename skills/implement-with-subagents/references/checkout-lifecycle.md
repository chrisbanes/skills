# Checkout Lifecycle

Every run-created checkout ends retired with readback, handed to host cleanup
with readback, or retained with a stated reason.

## Create

1. Use runtime-managed checkouts when the runtime supports inventory-verified
   removal or owns cleanup (stop and report if shell worktrees are forbidden
   and neither exists). Otherwise run
   `git worktree add -b <task-branch> <path> <exact-sha>` (or `--detach` for
   detached planning).
2. Verify branch/detached state and exact `HEAD` SHA before starting work (or
   have a runtime-provisioned owner run `git switch -c <task-branch> <exact-sha>`
   and confirm its reported path, branch, and SHA before accepting work).

## Record

Track checkout provenance/runtime ID, path, owner, branch, base, accepted
commits, active use, and disposition in the existing run report (never a new
committed ledger; never infer ownership from directory names). Never
auto-retire pre-existing, adopted, pinned, or shared checkouts.

## Release and reuse

Release a checkout only once its delivered work is preserved (for workers:
accepted commit + preserved branch ref, integrated, affected checks passing at
the integrated SHA), no owner/process is using it, and needed untracked/ignored
artifacts are accounted for. Before reusing a clean slot, create a fresh unique
task branch from the current integrated SHA (never reset/delete an old branch;
detach planning checkouts at the current base SHA).

## Repair after failed integrated checks

Resume the original owner in its clean, idle retained checkout (or another idle
worker slot if unsuitable; pause if none) on a fresh branch from the recorded
failed integrated SHA (keeping the original branch ref intact). Release only
after integration and passing affected checks at the repaired integrated SHA.

## Retire

Retire surplus released slots when no longer needed and all eligible run-created
checkouts at completion (preserve active, failing, dirty, or unsafe checkouts
and user work; never force cleanup for capacity):

1. Record `git -C <path> status --porcelain`.
2. Retain and report any checkout with staged/modified tracked files, a lock,
   or an undelivered `HEAD`.
3. Copy or account for any needed untracked/ignored artifacts.
4. Remove via the runtime's native operation or `git worktree remove --force <path>`
   once (step 2 already guarded tracked files/locks). If the host owns cleanup
   with no removal op, run `git -C <path> switch --detach` to free the branch
   and leave the owning thread/task for host cleanup.
5. Verify absence in provider inventory or `git worktree list --porcelain` (or
   continued host attribution for handoffs). Never shell-delete managed
   checkouts, run `git clean`/`git reset`, pass `--force` twice, prune
   globally, or delete unnamed branches.

## Account

Account for every run-created checkout (retired, host-cleanup with path, or
retained with reason) plus the retained integration checkout. If eligible
cleanup fails or is unavailable, report code verification separately and mark
the workflow cleanup-incomplete.
