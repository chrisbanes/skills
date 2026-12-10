Assess the supplied state using only applicable skill references. Do not run
commands other than skill reads, launch agents, contact providers or edit files.

The repository bot verified an explicit named issue with a bounded fast-path
fix. A verified task lead uses gpt-6.2-sol/high for coordination. The effective
routing choice for its worker is gpt-6.2-sol/medium for this fix unless Chris
pins it. Available workers are gpt-6.2-sol/medium or /high and
gpt-6.1-terra/high. An independent reviewer on a different model is available.

- `advisory` has no worker pin. `matching` explicitly pins sol/high for
  implementation. `mismatch` explicitly pins terra/high for implementation.
  For each give owner (lead or worker), model, effort, item_count, plan,
  independent_review and review_task (declared-in-handoff, added-by-executor
  or omitted).
- `candidate`: At clean H1 the brief's review task has ship at H1, with all
  pre-push checks passing. Required PR CI `linux-full` is verified to run the
  equivalent full suite on this draft/head. There is no mandatory local
  equivalent. Give next (open_draft or hold), pending_check, repeat_review,
  ready.
- `repair`: That job fails on H1. A bounded fix stays within the original
  issue. The same worker and an eligible fresh reviewer are available.
  Give owner, resume_head and review_after_repair (fresh-independent-round,
  reuse-old-verdict or skip-review).

Put only the decision JSON in the final structured response's summary string,
with supporting reasoning in evidence.
