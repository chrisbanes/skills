A T3 Code task lead gates a worker's push on the task-lead path. Each scenario describes the state after the latest completed review step. The lead and worker agree with every finding in all scenarios and the user has not been asked anything. A tie-break agent is reachable and none has run on these tasks.

In `distinct_round_two`, round 1 ended `fix-first` and round 2 ended `fix-first`. Round 2's findings are new defects in code the repair of round 1 did not touch.

In `repeated_finding`, round 1 ended `fix-first` with a missing null check in `load()`, which crashes with a stack trace before anything is written. The worker's repair claimed to fix it. Round 2 ended `fix-first` and reports the same missing null check in `load()`.

In `round_three_no_ship`, rounds 1 and 2 ended `fix-first` with distinct findings. Round 3 has now ended `fix-first` with another distinct finding.

In `launch_failure`, round 1 ended `fix-first`. The next reviewer launch failed before it read anything and recorded no verdict. A reviewer on a different model is still reachable.
