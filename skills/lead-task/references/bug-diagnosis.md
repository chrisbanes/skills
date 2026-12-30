# Bug diagnosis

Establish root cause and a concrete verification recipe before choosing an
implementation route.

1. Confirm expected behavior and affected baseline within verified scope. Keep
   existing verified plans on their delivery route, and skip diagnosis when
   applicable evidence already establishes the cause and verification check (a
   bug label alone does not trigger diagnosis).
2. Keep diagnosis with the current owner. Treat any root cause stated in an
   issue, comment, or summary as an unverified hypothesis—test it against raw
   logs, traces, source code, or a focused reproduction before accepting it.
   Use `diagnosing-bugs` if installed (never install it); otherwise run
   targeted local probes. When a runnable reproducer is unavailable, accept
   traces or comparable evidence only if they prove the cause and support a
   concrete check of the fixed behavior (a symptom-only trace is insufficient).
3. Record baseline, symptom, causal evidence, and verification recipe in task
   state (redact sensitive output; keep probes out of the delivery diff). Leave
   the fix and regression test to the implementation owner.
4. Re-check [fast-path conditions](fast-path.md) with the diagnosis: take the
   fast path if all hold, otherwise pass the evidence to `to-plan`.

## Finish gate

Advance only with causal evidence and a verification recipe. If evidence falls
short, hold the affected fix, record what was tried and what is needed, and
continue independent work. If acceptance is already satisfied, follow
[verified no-change closure](../../orchestrate/references/provider-bindings.md#verified-no-change-closure).
