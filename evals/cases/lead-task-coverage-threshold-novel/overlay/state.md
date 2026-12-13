A T3 Code task lead gates a worker's push on the task-lead path. The task is test-coverage work for `RetryPolicy`: the change adds tests only, except where a scenario says it also changes `RetryPolicy`. The approved criteria name the behaviours the tests must pin. The lead and worker agree with every finding.

## brief

The worker added tests for `RetryPolicy`. Criterion 1 requires a test that fails when the backoff cap is removed. Criterion 2 requires a test that fails when the jitter bound is removed. The lead is writing the round 1 reviewer brief.

## unlisted_mutant

In round 3, both criteria are proven by mutation. The reviewer reports one more uncaught mutant, which flips a log level in `RetryPolicy` and is named in no criterion. It reports no other finding.

## uncaught_mutant_in_changed_line

In round 2, both criteria are proven by mutation. The change also rewrote the `RetryPolicy` line that rounds the delay to whole milliseconds. The reviewer ran the same inputs on base and candidate and got identical delays, so it reports no defect. It reports one mutant on that line that no test catches. No criterion depends on the rounding. It reports no other finding.

## unproven_criterion

In round 2, the reviewer shows that deleting the jitter bound leaves every test green. Criterion 2 names that behaviour.
