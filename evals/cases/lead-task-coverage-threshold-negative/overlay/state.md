A T3 Code task lead on the task-lead path briefs and gates independent reviewers. The lead and worker agree with every finding.

## shipped_defect

The task only adds tests for `clamp()`. Every approved criterion is proven by mutation. The reviewer shows that `clamp(-1, 0, 10)` in shipped code returns `-1`, so the unchanged function violates its documented range. The reviewer reports no other finding.

## feature_brief

The task adds a `--dry-run` flag to an existing CLI command. It is feature work with approved criteria that name the flag's behaviour. The lead is writing the round 1 reviewer brief.
