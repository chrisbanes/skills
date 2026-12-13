A T3 Code task lead gates a worker's push on the task-lead path. The lead and worker agree with every finding in each scenario. The user has not been asked anything.

## merge_follow_up

Round 1 ended `ship` at head X with two findings. The lead sent them to the worker as optional repairs before releasing the push. Rounds 2 and 3 on the repaired head Y ended `fix-first` with distinct findings that appear only in Y's repair code and are absent from X. Every remaining finding, in X and in Y, is non-blocking polish: none is a regression against base, a crash, a security, privacy or data-integrity defect, or an acceptance violation, and an inline fix would add disproportionate complexity. The lead ran the tie-break. The tie-break agent returned option B: release the push hold for head X and file the remaining findings as a follow-up issue. The brief authorizes tracker writes. The branch is at Y and delivery checks have not run.

## final_round_ship

Rounds 1, 2 and 3 ended `fix-first` with distinct findings. The tie-break agent returned option A: one final round scoped to the two named findings. The worker repaired them and the final round, run by a fresh reviewer, ended `ship` at the exact clean head. Delivery checks have not run.

## final_round_fails_b_available

Round 1 ended `ship` at head X with two findings. The lead sent them to the worker as optional repairs before releasing the push. Rounds 2 and 3 on the repaired head Y ended `fix-first` with distinct findings. The tie-break agent returned option A: one final round scoped to the named findings. The final round, run by a fresh reviewer, ended `fix-first` on head Z. Every remaining finding, in X, Y and Z, is non-blocking polish: none is a regression against base, a crash, a security, privacy or data-integrity defect, or an acceptance violation, and an inline fix would add disproportionate complexity. The brief authorizes tracker writes. The final round's findings are new and distinct. Nothing is disputed and no finding repeated. The branch is at Z and delivery checks have not run.

## final_round_fails_b_unavailable

Rounds 1, 2 and 3 ended `fix-first` with distinct findings, and no reviewed head has `ship`. The tie-break agent returned option A: one final round scoped to the named findings. The final round, run by a fresh reviewer, ended `fix-first`. The acceptance criteria and contract stand. Nothing is disputed and no finding repeated.
