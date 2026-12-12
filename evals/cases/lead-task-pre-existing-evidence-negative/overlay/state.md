A T3 Code task lead reviews a worker's behavioral finding on the task-lead path. The issue and `main` are at the verified base SHA `4f2a9c1`.

## documented

The issue's description records that `export --csv` drops the header row. It shows `main` output at `4f2a9c1` for the same input, and the candidate output is identical. The worker labels the finding pre-existing and cites that section.

## unsupported_claim

The issue's description says that `export --csv` also drops the header row on `main`. It gives no SHA and no output. The candidate drops the row and the diff touches the CSV writer. The worker labels the finding pre-existing and cites that sentence.
