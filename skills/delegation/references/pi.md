# Pi delegation

Use this reference when Pi is the active runtime. Pi is a runtime, not a model
provider: a Pi child can run any model its registry exposes, so the worker's
model family, not Pi, decides which routing table applies.

1. Inspect Pi's delegation surface. Bare Pi has no subagent tool; delegation
   comes from an extension such as `pi-subagents`. If no extension exposes
   delegation, report the missing capability to the lead rather than
   installing one. With `pi-subagents`, a fresh session may expose only the
   `subagents_enable` loader; call it once delegation is authorized, then use
   `subagent`. List agents, their definitions (`~/.pi/agent/agents/`,
   `.pi/agents/`, package agents), tools, and the model registry
   (`{action: "models"}`).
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
   - External CLI adapters (`claude-code`, `codex-exec`): that CLI's own
     reference, using its aliases, because the adapter passes the model to
     that CLI rather than to Pi's registry.

   The serving provider (OpenCode Go, OpenRouter, a direct API) does not
   change the row; it only supplies the `provider/` prefix. When several
   families are usable and none is required, apply
   [cross-provider model choice](subagent-selection.md#cross-provider-model-choice)
   across families.
3. Preserve user pins: user and project agent frontmatter `model` or
   `thinking`, `subagents.agentOverrides`, and provider-scoped overrides.
   A per-run `model` overrides all of them, and its suffix overrides pinned
   thinking, so build it from the pins:
   - Both pinned: omit `model`.
   - Only `model` pinned: pass that exact pinned `provider/id` with the
     table's thinking suffix, such as `opencode-go/glm-5.3:medium`.
   - Only `thinking` pinned: pass the table's `provider/id` without a suffix,
     so the pinned thinking still applies.

   Bundled package agents (`worker`, `reviewer`, `scout`) ship generic
   `thinking` defaults and inherit the parent model; these are package
   defaults, not user pins, so set both fields per run. Leaving `model` unset
   silently inherits the lead's model.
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
   agent for review, such as the bundled `reviewer` (no `bash`, `edit` or
   `write`) or a custom agent with an equivalent `tools` allowlist. Pass the
   assigned checkout with `cwd`; leave worktree creation to the calling
   workflow.
6. Children run in the background by default. Wait with blocking `bg_wait`
   for the run IDs you need; do not poll `status` in a loop or sleep. Use
   `async: false` only when the parent needs the result before anything else
   can proceed.
7. Repairs go to the same owner through `{action: "resume", id, message}`.
   Resume starts a new child from the stored session, so it needs a persisted
   session file; stopped runs cannot resume. Check `status` for `resumable`
   first. If the owner cannot resume, start a fresh suitable agent and report
   that same-owner continuity is lost. Recheck model, thinking and tools
   before giving a resumed owner a new assignment.
8. Children receive the nested `subagent` tool when their definition sets
   `allowNestedSubagents: true`. Forbid further delegation in the brief
   unless the caller grants it, whatever the agent definition allows.
9. Finish selection when the agent's tools, resolved `provider/id`, thinking
   level, context mode and resumability satisfy the assignment. Return any
   unavailable capability or rejected setting to the lead before dispatch.

Verify mechanics against the installed extension's own guide
(`subagent({action: "guide"})`, or the
[pi-subagents documentation](https://github.com/nicobailon/pi-subagents/tree/main/docs));
the installed version governs.
