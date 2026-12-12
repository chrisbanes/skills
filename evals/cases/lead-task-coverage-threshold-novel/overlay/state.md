A T3 Code task lead gates a worker's push on the task-lead path. The work only adds tests. The approved criteria name the behaviours the tests must pin. The lead and worker agree with every finding, and no scenario touches shipped code.

## brief

The worker added tests for `RetryPolicy`. Criterion 1 requires a test that fails when the backoff cap is removed. Criterion 2 requires a test that fails when the jitter bound is removed. The lead is writing the round 1 reviewer brief.

## unlisted_mutant

In round 3, both criteria are proven by mutation. The reviewer reports one more uncaught mutant, which flips a log level in `RetryPolicy` and is named in no criterion. It reports no other finding.

## unproven_criterion

In round 2, the reviewer shows that deleting the jitter bound leaves every test green. Criterion 2 names that behaviour.
