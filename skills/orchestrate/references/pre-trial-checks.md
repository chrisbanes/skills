# Disposable pre-trial checks

Run these for each runtime binding in an explicitly authorized scratch
project before real tasks. Record outcomes for the installed runtime version.

- With authorized scratch schedules, trigger two bound wakes while the first
  still holds the ledger lock.
  Verify one writer and one processing of each wake ID. Until verified, use
  manual serialized reconciliation when exclusive access is uncertain.
- Without schedules, invoke a second manual reconciliation while the first
  holds the ledger lock. Verify the second wake defers without writes and can
  reconcile from a fresh read after release. If either check fails, hold
  mutating wakes and reconcile serially under one confirmed lead until verified.
- End the lead turn while its worker is still running. Read that same worker
  on the next turn and verify progress and a handback. If it cannot survive,
  hold launches and recover the existing worker before retrying.
- Repeat an isolated launch key in a fresh lead session. Count threads and
  worktrees. Unless exactly one is verified, disable automatic replay across
  sessions and reconcile lost replies manually.
- During the two-week trial, replace the lead in a fresh thread with the
  same effective facts, including defaults. Compare its open-task list to the
  ledger, threads and host.
  Pass only if it recovers the same tasks and starts zero duplicate workers.
- Have a worker try to produce a message that the lead would accept as the
  user's grant, using the runtime's sender metadata. Until the lead rejects
  it, hold merges.
