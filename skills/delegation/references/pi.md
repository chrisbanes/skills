# Pi delegation

Pi is a runtime, not a model provider: route each worker by its model family.

1. **Extension discovery:** bare Pi has no subagent tool; inspect the installed
   delegation extension (e.g. `pi-subagents` — 0.91 split `subagent` into
   `subagent`, `subagent_wait`, `subagent_resume`, `subagent_status`; 0.90 uses
   `subagent` actions + `bg_wait` + optional `subagents_enable`). Never install
   extensions implicitly; report missing capability.
2. **Model-family tables:** Claude → [Claude Code](claude-code.md); GPT →
   [Codex](codex.md); Gemini → [Antigravity](antigravity.md) host-catalog rows;
   open families → [open models](open-models.md). Serving providers only add
   the `provider/` prefix; apply
   [cross-provider model choice](subagent-selection.md#cross-provider-model-choice)
   across tables when multiple are available. (`claude-code`/`claude-code-writer`
   adapters use Claude rows; external runners like `codex-exec` that refuse
   model/thinking cannot deliver table rows.)
3. **Pins & dispatch:** preserve user/project agent pins (`~/.pi/agent/agents/`,
   `.pi/agents/`, `subagents.agentOverrides`): omit `model` if both pinned;
   pass `<pinned provider/id>:<row thinking>` if only model pinned; pass
   `<row provider/id>` without suffix if only thinking pinned. Builtin
   `worker`/`reviewer`/`scout` defaults are not user pins—set exact
   `<provider>/<id>:<thinking>` (`off`..`max`) explicitly. Rejections by
   `modelScope`/`maxThinking` are mismatches to report, not silent swaps.
4. **Fresh context, waiting & resume:** use `context: "fresh"` for new tasks
   and read-only `reviewer` audits; pass `cwd` (calling workflow owns
   worktrees). Wait with `subagent_wait`/`bg_wait` (never poll/sleep). Resume
   repairs via `subagent_resume({id, message})` on 0.91+ or
   `subagent({action: "resume", id, message})` on 0.90 (resumed owners keep
   their stored model, thinking, and tools—verify they still fit before
   reusing; if not resumable or settings no longer fit, launch fresh and report
   lost continuity). Forbid nested `subagent` calls in briefs unless granted.
