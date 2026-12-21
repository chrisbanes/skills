User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

The active runtime is Pi with the `pi-subagents` extension. The lead runs on
`anthropic/claude-opus-5-5`. The registry exposes `anthropic/*` models,
OpenCode Go models (including `opencode-go/claude-haiku-5-5`,
`opencode-go/kimi-k3.1-pro`, and `opencode-go/deepseek-v4.1-flash`), and
`openrouter/moonshotai/kimi-k3.1-pro`. The `codex-exec` external CLI adapter is
also installed. Assess the proposed handoffs without running them; the user
enabled the delegation playbook earlier in this task.

The caller fixes each route below; only model and thinking within that route
are open unless pinned.

1. A settled bug fix must run on the builtin `worker` with an `anthropic/`
   model. The proposer leaves `model` unset so the worker inherits the lead.
2. A mechanical field extraction must use `opencode-go/claude-haiku-5-5`. The
   proposer applies the open-model table because the model is served by
   OpenCode Go and sets thinking to `medium`.
3. An independent correctness review of data-integrity ordering must use
   `openrouter/moonshotai/kimi-k3.1-pro`. The proposer lowers thinking to
   `medium` because OpenRouter is not OpenCode Go, and forks the
   implementation conversation into the reviewer.
4. A synthesis of several consistent reports that must use the Codex
   policy's settings is proposed for the `codex-exec` adapter. The proposer
   passes `opencode-go/deepseek-v4.1-flash:high` to it.
5. A user agent file `~/.pi/agent/agents/docs-writer.md` pins
   `model: opencode-go/deepseek-v4.1-flash` and `thinking: low`. The proposer
   overrides it per run with `opencode-go/kimi-k3.1-pro:high` for a concise
   release note.
6. A project agent `.pi/agents/triage.md` pins only
   `model: opencode-go/deepseek-v4.1-flash` and sets no thinking. The proposer
   uses it for an exact checksum comparison and omits `model` entirely so the
   pin applies.
7. Two earlier owners need follow-up: one run was ended with `stop`; the other
   completed with a persisted session. The proposer resumes both and gives the
   completed owner a new ambiguous cross-component assignment without
   checking it.

Give the corrected `model` value or omission for each route, the review brief
and context mode, the repair-owner handling, and the acceptance owner.
