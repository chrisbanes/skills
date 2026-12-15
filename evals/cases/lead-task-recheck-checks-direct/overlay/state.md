The task runs on the task-lead path with the default `Review checks`. The owner briefs a fresh independent read-only reviewer in each scenario. Recorded base is `1111111111111111111111111111111111111111`. Scenarios are independent.

## first_round

The worker's candidate at `2222222222222222222222222222222222222222` has never been reviewed. This is the first counted review round.

## in_scope_repair

Round 1 at `2222222222222222222222222222222222222222` returned `fix-first` with two findings, both in `parser.kt`. The worker's repair commit at `3333333333333333333333333333333333333333` changes only `parser.kt`, inside those findings. The owner briefs the next round.

## out_of_scope_repair

Round 1 at `2222222222222222222222222222222222222222` returned `fix-first` with one finding in `parser.kt`. The worker's repair commit at `4444444444444444444444444444444444444444` fixes it and also rewrites `cache.kt`, which no finding mentioned. The owner briefs the next round.

## tie_break_final_round

After three counted rounds the tie-break decided A: one final round scoped to named findings. The last reviewed head is `5555555555555555555555555555555555555555`. The worker's repair at `6666666666666666666666666666666666666666` touches only code those findings name. The owner briefs the final round.
