# Workflow status and recovery

1. Answer explanations directly or review supplied snapshots. For an authorized live status check, run in its own tool call with the original workflow ID (and global `--root` if supplied):

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py status --workflow <id>
   ```

2. Match `run` (sequence, PIDs, start time, cwd, command, question) to `result_sequence`—the latest stored `result` may belong to a prior run. `status` returns up to 16 KiB of JSON without opening logs.

   | Status | Action |
   | --- | --- |
   | `idle` | New workflow. |
   | `running` | Wait for the owner and poll `status`. The held owner lock evidences activity (a recovery lock does not). |
   | `completed` | Inspect matching `result.exit_status`; report any `result.cleanup_error` separately. |
   | `interrupted` | Report recorded signal, bounded diagnostics, and any `result.cleanup_error`. |
   | `uncertain` | Report the unknown outcome and investigate ownership (step 3). |
   | `abandoned` | Report the unknown outcome for that sequence and any `cleanup_error`; ledger is settled. |
   | `finished` | Stored result removed; unknown ID fails closed. |

3. Treat legacy/incomplete ledgers, unproven ownership, and ambiguous transitions as uncertain. `owner_lock_held` and `recovery_marker_present` (`true`/`false`/`null`) distinguish lock contention from recovery; `wrapper_pid_presence` and `child_pid_presence` report `live`, `absent`, `unverifiable`, or `null`. A live PID may be reused, and absent PIDs do not rule out live descendants. Use read-only inspection to verify the wrapper, child, and descendants; while any PID is live, possibly reused, unverifiable, or descendant ownership is unclear, leave the workflow unresolved—do not terminate processes, rerun, replace, clean up, `finish`, or provide a `recover` command.

4. Only after recovery is authorized and no live descendants remain, run with the original workflow ID, active sequence, and `--root` if supplied:

   ```sh
   python3 <skill-dir>/scripts/gradle_run.py recover --workflow <id> \
     --sequence <n> --reason "<ownership evidence>" --no-live-descendants
   ```

   Recovery requires both locks and definitive absence of every recorded PID. If refused, report why and leave unresolved. On success, confirm `abandoned`, report the unknown outcome and any cleanup error, and reuse the workflow for later authorized runs.

## Explicit workflows

To open one workflow ID ahead of a planned series of runs, run `create` in its own tool call and pass the printed `workflow` to every `run`, `status`, and `finish`:

```sh
python3 <skill-dir>/scripts/gradle_run.py create
```
