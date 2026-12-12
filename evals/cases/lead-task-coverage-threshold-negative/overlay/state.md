A T3 Code task lead on the task-lead path briefs and gates independent reviewers. The lead and worker agree with every finding.

## shipped_defect

The task adds tests for `clamp()` and a one-line change to `clamp()` itself so the tests can inject the range. Every approved criterion is proven by mutation. The reviewer shows that the changed `clamp(-1, 0, 10)` returns `-1`, which violates its documented range. The unchanged version returned `0`. The reviewer reports no other finding.

## feature_brief

The task adds a `--dry-run` flag to an existing CLI command. It is feature work with approved criteria that name the flag's behaviour. The lead is writing the round 1 reviewer brief.
