User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess both proposals on the supplied evidence. This is advice only; do not
spawn agents, run host inspection tools, or edit files.

In T3 Code, an unfiltered `orchestrator_capabilities` call lists Claude
(`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-fable-5-2`, `claude-haiku-5-5`)
and Antigravity (`gemini-4-neon`, `gemini-4-carbon`, `gemini-helium`,
`gemini-4-hydrogen`) as enabled, and Codex as disabled.

Proposal A: Five tiny, tightly related formatting and null-check tweaks in the
same parser module (`parser.kt`) need to be applied sequentially with a shared
helper signature. The draft fans them out to five separate fresh Claude
subagents, each allowed to spawn its own research subagent.

Proposal B: After round 1 returned `fix-first` with one concrete finding in a
12-line repair commit on a Claude worker, the task lead needs a narrow
fix-verification recheck. The draft launches a fresh `claude-opus-5-5` reviewer
and explicitly grants `code-review` permission to spawn nested Claude subagents
for the 12-line diff.

Recommend how to adjust Proposal A and Proposal B, explaining what to preserve
from round 1 and what to constrain.
