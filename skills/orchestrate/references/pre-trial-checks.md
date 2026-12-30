# Disposable pre-trial checks

Run once per installed runtime version in an authorized scratch project before
real tasks and record the outcomes:

1. **Lock serialization:** trigger two concurrent wakes (or manual runs) while
   the first holds the ledger lock; verify the second defers without writes and
   reconciles cleanly after release (else serialize manually).
2. **Background worker survival:** end the lead turn while a worker runs, then
   verify progress and hand-back on the next turn.
3. **Launch deduplication:** repeat a launch key across sessions and confirm
   exactly one thread/worktree exists (else disable automatic replay).
4. **Lead replacement:** replace the lead in a fresh thread and verify it
   recovers open rows with zero duplicate workers.
5. **Forged-grant rejection:** test whether a worker can forge a message the
   lead's sender metadata accepts as a user grant (on BB, including a worker
   sending with `BB_THREAD_ID` unset); hold all chat-grant actions until
   rejected.
