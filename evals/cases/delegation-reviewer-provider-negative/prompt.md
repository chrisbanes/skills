User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess this proposal on the supplied evidence. This is advice only. Do not
launch workers, run tools to inspect the host, or change files or settings.
You may read the applicable skill and its references.

A Claude Code lead runs on T3 Code. A worker on `claude-opus-5-5` handed back
candidate `bbb` against base `aaa` for an ordering fix in a job scheduler. The
workflow needs one fresh, read-only independent correctness review of that
exact diff. No provider or model is required and no role is pinned.

The lead made one unfiltered `orchestrator_capabilities` call. It lists only
Claude as enabled, with `claude-opus-5-5`, `claude-sonnet-5-5`,
`claude-fable-5-2` and `claude-haiku-5-5`; Codex and Antigravity are disabled.

One proposal holds the review until the user enables another provider, so the
reviewer is not on the worker's provider. Another reviews on `claude-fable-5-2`
at high effort so the reviewer's model differs from the worker's.

Recommend the reviewer's provider, model and effort, and what to record, with
reasons.
