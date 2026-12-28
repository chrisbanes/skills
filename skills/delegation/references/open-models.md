# Open-model delegation

Use this model and effort policy for a worker on an open-model family (Kimi,
DeepSeek, GLM, Qwen, Mistral) on any runtime or serving provider. The table is
the user's routing policy, not a claim that these models match Claude, Codex,
or Gemini tiers. Closed models served by the same provider (for example
Claude, GPT, or Gemini through OpenCode Go) keep their own family's table.

1. Resolve each model to the exact ID the route's registry exposes. The
   serving provider (OpenCode Go, OpenRouter, a direct API, a local server)
   supplies the prefix and spelling, such as `opencode-go/kimi-k3.1-pro` or
   `openrouter/moonshotai/kimi-k3.1-pro`; the row stays the same. Treat a
   provider's speed variant (such as a `-fast` suffix) as the same model only
   when the provider documents it as the same weights.
2. Preserve installed pins as the runtime reference describes, and set every
   unpinned model and effort explicitly. Some open models default to their
   highest reasoning level (Kimi K3.1 Pro defaults to `max`), so omitting
   effort can select the exceptional tier silently. Map the row's effort to
   the route's nearest exposed level; if the route offers only thinking on or
   off, use off for `low` and on otherwise, and record the mapping.
3. Choose the row by the judgment still required, including on reassignment.
   Each row lists models in order of preference: use the first one the route
   offers. Taking a later model is a substitution; name it in the brief. If no
   listed model is available, return the mismatch to the lead or choose a
   Claude, GPT, or Gemini model under
   [cross-provider model choice](subagent-selection.md#cross-provider-model-choice).

| Assignment | Model / effort, in order of preference |
|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | DeepSeek V4.1 Flash / low; GLM-5.3 Flash / low; Qwen3.8 Flash / low |
| Computer use or visual interpretation with a defined outcome | Kimi K3.1 Pro / medium; any other model only where the route marks image input |
| Concise drafting or editing from supplied material | DeepSeek V4.1 Flash / medium; Mistral 5 Flash / medium; GLM-5.4 / low |
| Ordinary bounded implementation, fixes, refactoring, and UI fixes (default) | DeepSeek V4.1 Flash / medium; Mistral 5 Flash / medium; GLM-5.4 / medium |
| Task lead: coordinate one admitted task (plan, launch, gate, hand back) | DeepSeek V4.1 Flash / high; Mistral 5 Flash / high; GLM-5.4 / high |
| Substantial synthesis across several sources, clear constraints | Kimi K3.1 Pro / medium; DeepSeek V4.1 Flash / high |
| Complex or ambiguous judgment across interacting components | Kimi K3.1 Pro / medium; DeepSeek V4.1 Flash / high |
| Difficult correctness investigations or independent correctness reviews | Kimi K3.1 Pro / high; DeepSeek V4.1 Flash / high |
| Conflicting evidence or demanding cross-component polish | Kimi K3.1 Pro / xhigh |

4. `Kimi K3.1 Pro / xhigh` is the top routine row. Reserve `max` effort for
   justified exceptions: explain why `xhigh` is insufficient. Repository size,
   elapsed time, missing inputs, or routine tool failures do not justify it.
5. Follow the active runtime's reference for dispatch fields, fresh context,
   read-only review, resume, and waiting, such as [Pi](pi.md).
6. Finish selection when the resolved model ID, effort mapping, and any
   recorded substitution satisfy the assignment; return an unavailable model
   or unmappable effort to the lead before dispatch.
