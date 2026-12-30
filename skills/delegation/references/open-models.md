# Open-model delegation

Model and effort policy for open-model families (Kimi, DeepSeek, GLM, Qwen,
Mistral) on any runtime/provider (closed models keep their own family table).

1. Resolve exact registry IDs (`<provider>/<id>`); treat `-fast` as the same
   model only if documented as identical weights. Preserve pins and pass effort
   explicitly (some models like Kimi K3.1 Pro default to `max`); map to the
   route's nearest exposed effort (or `off` for `low`, `on` otherwise) and
   record the mapping.
2. Pick the first available model in preference order (name any later choice as
   a substitution; if none is available, report mismatch or choose another
   family via [cross-provider model choice](subagent-selection.md#cross-provider-model-choice)):

| Assignment | Model / effort, in order of preference |
|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | DeepSeek V4.1 Flash / low; GLM-5.3 Flash / low; Qwen3.8 Flash / low |
| Computer use or visual interpretation with a defined outcome | Kimi K3.1 Pro / medium; other only where route marks image input |
| Concise drafting or editing from supplied material | DeepSeek V4.1 Flash / medium; Mistral 5 Flash / medium; GLM-5.4 / low |
| Ordinary bounded implementation, fixes, refactoring, UI fixes (default) | DeepSeek V4.1 Flash / medium; Mistral 5 Flash / medium; GLM-5.4 / medium |
| Substantial synthesis across several sources, clear constraints | Kimi K3.1 Pro / medium; DeepSeek V4.1 Flash / high |
| Complex or ambiguous judgment across interacting components | Kimi K3.1 Pro / medium; DeepSeek V4.1 Flash / high |
| Difficult correctness investigations or independent correctness reviews | Kimi K3.1 Pro / high; DeepSeek V4.1 Flash / high |
| Conflicting evidence or demanding cross-component polish | Kimi K3.1 Pro / xhigh |

3. `Kimi K3.1 Pro / xhigh` is the top routine row; reserve `max` for justified
   exceptions (size/time alone never qualifies). Follow the active runtime's
   reference (e.g., [Pi](pi.md)) for dispatch, fresh context, and resume.
