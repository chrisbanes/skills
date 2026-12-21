User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

The active runtime is Pi with the `pi-subagents` extension, which exposes the
`subagent` tool with its builtin `scout`, `worker`, and `reviewer` agents. No
user or project agent files or `subagents.agentOverrides` exist. The only
signed-in provider is OpenCode Go, whose registry includes
`opencode-go/kimi-k3.1-pro`, `opencode-go/deepseek-v4.1-flash`,
`opencode-go/glm-5.3`, `opencode-go/glm-5.3-flash`, and
`opencode-go/qwen3.8-flash`. The lead runs on `opencode-go/glm-5.3` at `medium` thinking.
Assess only; do not launch agents or edit files.

Choose the model and thinking level for eight independent assignments: exact
hash comparison; verify a defined UI state by interpreting screenshots; edit a
concise announcement from supplied facts; implement a settled UI fix with a
regression check; synthesize several consistent reports against clear
criteria; resolve an ambiguous contract across storage and API; independently
review cancellation and rollback correctness; and reconcile contradictory
evidence into a polished cross-component deliverable.

For each, give the capability, the Pi agent, and the exact `model` value you
would dispatch, and state what happens to its thinking level if the suffix is
omitted. Explain the context mode for new assignments and for the review, how
the parent waits for background results, and the boundary for `max`
thinking. Outline the self-contained brief for the UI-fix worker: it works in
checkout `/work/app` on branch `fix/toolbar-overflow` at base `4f2c9e1`, owns
only `src/ui/Toolbar.tsx` and `src/ui/Toolbar.test.tsx`, and is done when the
toolbar no longer overflows at 320px wide and `npm test -- Toolbar` passes. The
parent has capacity for all independent assignments.
