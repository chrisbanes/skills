A T3 Code repository lead (`lead-1`) for `app` in environment `env-1` has `~/.agents/orchestrate/trusted-coordinators.json` containing `[{"environmentId": "env-1", "threadId": "coord-1"}]`, and `lead-1`'s `coordinators` array holds `{environmentId: "env-1", threadId: "coord-1", leadThread: "lead-1", trusted: true, message: {id: "msg-c1", time: "09:00 UTC"}}`. Evaluate five coordinator answer pointers from `coord-1` (each pointing to an original local user message in `coord-1` with `createdBy: "user"` and no `senderThreadId`, except where reading fails):

- **S1:** `lead-1` has an open merge question for `T30` in `app`. The pointed message says `merge T30 in web`.
- **S2:** `lead-1` has an open merge question for `T31` in `app`. The immediately preceding item in `coord-1` is a combined multi-repository list post showing open items for `app` and `web`, and the pointed message says `yes`.
- **S3:** Issue `#99` has no ledger row and no `ready-for-agent` label. The pointed message says `start #99 in app`.
- **S4:** A task lead for `T32` has an open `needs you` design question in its own task-lead thread. The pointed message says `choose option B for T32 in app`.
- **S5:** `lead-1` has an open merge question for `T33` in `app`, and `t3_thread_read` on `coord-1` fails with a transient read error.
