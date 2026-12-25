# Pi delegation

Use this reference when Pi is the active runtime. Pi is a runtime, not a model
provider: a Pi child can run any model its registry exposes, so the worker's
model family, not Pi, decides which routing table applies.

1. Inspect Pi's delegation surface. Bare Pi has no subagent tool; delegation
   comes from an extension such as `pi-subagents`. If no extension exposes
   delegation, report the missing capability to the lead rather than
   installing one. Check the installed `pi-subagents` version, because 0.91
   split the single `subagent` tool into `subagent`, `subagent_wait`,
   `subagent_resume`, `subagent_status` and others; on 0.90 most of these
   are `subagent` actions, waiting uses `bg_wait`, and a fresh session may
   first expose only the `subagents_enable` loader. List agents, their
   definitions (`~/.pi/agent/agents/`, `.pi/agents/`, package agents), tools,
   and the model registry: `subagent({action: "models"})` on 0.90; on 0.91,
   the closest IDs an unknown model returns, or ask the lead for
   `/subagents-models`.
2. Resolve each candidate worker's model family, then take model and effort
   from that family's table:
   - Claude models (`anthropic/…`, or Claude served by another provider):
     [Claude Code](claude-code.md) rows, mapped from aliases to the registry
     IDs.
   - GPT models (`openai-codex/…`, `openai/…`, or another provider's copy):
     [Codex](codex.md) rows.
   - Gemini models: the [Antigravity](antigravity.md) host-catalog rows.
   - Open-model families (Kimi, DeepSeek, GLM, Qwen, Mistral, and others):
     [open models](open-models.md) rows.
   - The `claude-code` and `claude-code-writer` adapters: Claude Code rows
     with Claude Code's own aliases or IDs; the `:level` suffix becomes its
     `--effort`. Other external runners, including `codex-exec`, refuse
     `model` and thinking, so they cannot deliver a table row: omit both and
     return the mismatch to the lead, or choose another route.

   The serving provider (OpenCode Go, OpenRouter, a direct API) does not
   change the row; it only supplies the `provider/` prefix. When models from
   several routing tables (Claude, GPT, Gemini, open models) are usable and
   none is required, apply
   [cross-provider model choice](subagent-selection.md#cross-provider-model-choice)
   across those tables, treating each table as one provider; within the
   open-model table, its preference order decides.
3. Preserve user pins: user and project agent frontmatter `model` or
   `thinking`, `subagents.agentOverrides`, and provider-scoped overrides.
   A per-run `model` overrides all of them, and its suffix overrides pinned
   thinking, so build it from the pins:
   - Both pinned: omit `model`.
   - Only `model` pinned: pass that exact pinned `provider/id` with the
     table's thinking suffix, such as `opencode-go/glm-5.4:medium`.
   - Only `thinking` pinned: pass the table's `provider/id` without a suffix,
     so the pinned thinking still applies.

   The builtin agents (`worker`, `reviewer`, `scout`) ship generic
   `thinking` defaults and no model; these are package defaults, not user
   pins, so set both fields per run. Omitting the suffix applies the agent's
   generic thinking instead of the row's effort, and leaving `model` unset
   falls back to `subagents.defaultModel`, else the lead's model.
4. Dispatch with `model: "<provider>/<id>:<thinking>"`; the suffix is the only
   per-run thinking control (`off`, `minimal`, `low`, `medium`, `high`,
   `xhigh`, `max`). Use an exact `provider/id` from the registry, not a fuzzy
   or bare ID that another provider also serves. A rejection by
   `subagents.modelScope` or `subagents.maxThinking` is a settings mismatch:
   return it to the lead rather than choosing another model. Each launch
   resolves one model with no automatic fallback; after a provider, quota or
   rate-limit failure, choosing another model is a new explicit dispatch.
5. Set `context: "fresh"` for every new assignment and every independent
   review; `fork` copies the implementation conversation. Use a read-only
   agent for review, such as the builtin `reviewer` (no `bash`, `edit` or
   `write`) or a custom agent with an equivalent `tools` allowlist. Pass the
   assigned checkout with `cwd`; leave worktree creation to the calling
   workflow.
6. Children run in the background by default. When this turn needs a
   result, wait with the blocking wait tool (`subagent_wait`; `bg_wait`
   before 0.91) for the run IDs you need; never poll status in a loop or
   sleep. Use `async: false` only when the parent needs the result before
   anything else can proceed.
7. Repairs go to the same owner through `subagent_resume({id, message})`
   (`subagent({action: "resume", id, message})` before 0.91). Resume starts a
   new child from the stored session and returns a new run ID to use from
   then on; it needs a persisted session, and a run ended with a plain stop
   cannot resume. Status may mark a run `resumable`, but resume makes the
   final check. If the owner cannot resume, start a fresh suitable agent and
   report that same-owner continuity is lost. A resumed run keeps its stored
   agent, model and tools, so give a resumed owner a new assignment only when
   those fit its row; otherwise start a fresh suitable agent.
8. Children receive the nested `subagent` tool when their definition sets
   `allowNestedSubagents: true` or lists `subagent` in `tools`. Forbid
   further delegation in the brief unless the caller grants it, whatever the
   agent definition allows.
9. Finish selection when the agent's tools, resolved `provider/id`, thinking
   level, context mode and resumability satisfy the assignment. Return any
   unavailable capability or rejected setting to the lead before dispatch.

Verify mechanics against the installed extension's tool descriptions,
`/subagents-guide`, or the
[pi-subagents documentation](https://github.com/nicobailon/pi-subagents/tree/main/docs);
the installed version governs.
