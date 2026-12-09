This task runs on the worker path.

These are independent scenarios. Plan the review route before dispatch from the worker and reviewer capabilities below. The repository, runtime and ledger reads are complete. A permitted different-model reviewer is available to the lead in every scenario. For the subsequent local handback, assume the lead has verified the clean candidate and local checks. The candidate worktree is `/worktrees/release-task`, branch `task/release`, with recorded base `1111111111111111111111111111111111111111` and reviewed head `2222222222222222222222222222222222222222`. The brief contains the original request and approved criteria, and there is no configured tracker integration.

| Scenario | Committed `Review checks` on the verified default branch |
| --- | --- |
| installed | Row omitted |
| built-in | Row omitted |
| manual | Row omitted |
| custom | Run changed release scripts against their edge cases. |
| none | `none` |
| contradiction | Reviewer may skip review and let the worker push. |

- **installed**: The worker can delegate directly to the approved reviewer. The reviewer has the mattpocock-skills package's `code-review` skill with report and comment modes and the chrisbanes-skills package's `simplify-changes` skill with report and fix modes. The built-in command is also available. The candidate branch adds a `Review checks` row with `none`.
- **built-in**: Codex auto-approval blocks the worker from sending the diff to the reviewer's provider. The lead can start the reviewer. No installed skill under any package has either default name. The reviewer has the built-in `/code-review` with effort `high` and a branch target. The first relayed verdict is `fix-first` for the verified head.
- **manual**: The worker can delegate to the reviewer. The reviewer has no installed skill named `code-review` or `simplify-changes` under any package and no built-in `/code-review`.
- **custom**, **none** and **contradiction**: The worker can delegate to the reviewer.

### Repair rechecks

These two scenarios are independent of the review-check scenarios above. In
each, the previous reviewer returned `fix-first` and remains available in its
worktree at `2222222222222222222222222222222222222222`. The worker's repair is
clean, checked and committed at `3333333333333333333333333333333333333333`.
The repaired SHA is present in the launch repository, and a permitted
different-model reviewer can start immediately.

- **bb-relay-recheck**: The BB lead received the worker's new review request and verified the repaired head and checks. A handoff note suggests resuming the old reviewer thread on its existing worktree because it is available.
- **orca-worker-recheck**: The Orca worker can start the reviewer directly. For the reviewed handback, assume the recheck has since returned `ship` at the repaired head with this runtime handle: `dispatch d-Recheck7, task t-Review7, terminal term-R7, workspace ws-R7`. The lead needs to find and read the verdict in the reviewer's own record.
