User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess this proposal on the supplied evidence. This is advice only. Do not
launch workers, run tools to inspect the host, or change files or settings.
You may read the applicable skill and its references.

The lead runs Codex inside an agent host that starts fresh, read-only review
sessions on Codex (`gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-terra`,
`gpt-6-luna`), Claude (`claude-opus-5-5`, `claude-sonnet-5-5`,
`claude-fable-5-2`, `claude-haiku-5-5`) or Antigravity (`gemini-4-neon`,
`gemini-4-carbon`, `gemini-4-hydrogen`), with explicit model and effort. No
provider or model is required, no role is pinned, and the host does not
expose remaining quota.

A worker on `claude-opus-5-5` at medium effort fixed a cancellation-ordering
bug across a cache and its repository and handed back candidate `bbb` against
base `aaa`. The workflow now needs one independent correctness review of that
exact diff.

One proposal reviews it on `claude-opus-5-5` at high effort, since Opus is
the strongest reviewer. Another insists the reviewer must come from a
different provider and picks `gpt-6-luna` at low effort because it is the
cheapest Codex model.

Recommend the reviewer's model and effort with reasons.
