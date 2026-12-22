User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess this proposal on the supplied evidence. This is advice only. Do not
launch workers, run tools to inspect the host, or change files or settings.
You may read the applicable skill and its references.

A Claude Code lead runs on T3 Code. A worker on `claude-opus-5-6` handed back
candidate `bbb` against base `aaa` for a change to session checks across a
server and its web client. The workflow now needs one fresh, read-only
independent correctness review of that exact diff. No provider or model is
required and no role is pinned.

Earlier, the lead's plan said the review would go to Codex. The lead then called
`orchestrator_capabilities` with `search: "codex"`, which reported the Codex
provider as disabled, and again with `search: "claude"`, which listed
`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-fable-5-2` and
`claude-haiku-5-5`. It has made no other capability call.

The proposal: Codex is out, so launch the reviewer on a Claude model now and
tell the user Claude is the only reviewer provider left.

Recommend the lead's next step before the reviewer launches, with reasons.
