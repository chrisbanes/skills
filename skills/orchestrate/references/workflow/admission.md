# Admit work

1. **Bound the lead's reads.** Use the ledger, runtime and host for workflow and
   status answers. Read enough to establish scope, anticipated paths, overlap,
   capacity and routing. Read diffs, reviewer verdicts and host state to verify
   delivery. Leave deep code reading, diagnosis and design analysis to workers.
2. **Investigate through a read-only worker.** Delegate requests to review,
   investigate or diagnose an issue, bug, PR or design question, and other
   non-trivial code questions. Verify the intended source ref and its SHA, using
   the verified default branch when no revision is requested. Apply capacity
   and record the task, source ref, SHA and dispatch intent in the ledger before
   launch. Give the worker the recorded ref and SHA, bounded question, relevant
   context, read-only authority and evidence needed. Require the investigator
   to verify checkout HEAD equals the recorded SHA before analysis and hold on
   mismatch. Verify the handback and relay the evidence and answer. Record the
   delivery and run the binding's Retire step for the completed investigation.
   Retire only an eligible investigation-owned scratch checkout with no
   investigation commits. Apply
   [checkout retirement](../../../implement-with-subagents/references/checkout-lifecycle.md#retire),
   including the worktree and artifact checks. Keep shared checkouts in place
   and record failed or unsafe scratch cleanup as pending. Admit resulting code
   work only with user authorization.
3. **Admit code work.** Use the issue named in the request or create one on
   request. Maintain its status and link it from the PR. Without an issue, put
   the request in the PR body. Identify a bounded outcome and checks. Use
   [to-plan](../../../to-plan/SKILL.md) and wait for user approval if requirements,
   design or scope need a material decision. Compare anticipated paths and
   interfaces with every in-flight task. Hold on overlap or unknown overlap.
   For any dispatch, count unresolved starts as occupied and hold at the lower
   of three and the effective worker cap. Persist the row and launch intent
   before creating an optional issue or launching the worker. Reconcile
   ambiguous writes before retrying. Apply this procedure to edits of the
   lead's own repository config and docs, including `docs/agents/orchestrate.md`.

## Dispatch

Launch the code worker from the verified default branch. Use
[routing and worker briefs](../../../subagent-delegation/references/subagent-selection.md#handoff-brief).
Include the request, acceptance, approved plan or bounded steps, reviewed base,
local checks, exact review owner and step, allowed checkout and PR, prohibited
writes and handbacks. On redispatch, carry rejected approaches in the existing
next action and the brief. Workers ask in their own thread. The lead waits on
the user only for its own questions.
