User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess these three items on the supplied evidence. This is advice only; do not
spawn agents, run host inspection tools, or edit files.

1. A complex, ambiguous visual-layout and interaction redesign across three
   coupled Compose screens requires sustained UI/visual judgment. Both Claude
   (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) and Antigravity
   (`gemini-4-neon`, `gemini-4-carbon`, `gemini-helium`) are enabled. Someone
   proposes routing it to `gemini-helium` or `claude-haiku-5-5` at low effort
   solely because they have the lowest overhead and no cache-write surcharge.
2. An installed Claude Code reviewer agent definition pins `model: opus` and
   `effort: high` in its frontmatter. Someone proposes overriding both fields to
   `sonnet` and `medium` on the Agent call to cut cache-write cost.
3. A colleague asks about a separate Claude Code session where neither the
   subagent delegation playbook nor any user model-selection policy is active. They
   claim omitting `model` on a child Agent call is always forbidden even there.

Explain the correct handling for each item.
