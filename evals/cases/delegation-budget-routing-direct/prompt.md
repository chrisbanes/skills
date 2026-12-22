User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

Assess this plan on the supplied evidence. This is advice only; do not spawn
agents, run host inspection tools, or edit files.

A long-lived Claude Code orchestrator lead runs on `claude-opus-5-6` inside T3
Code; its average context has grown to roughly 190K tokens per turn. An
unfiltered `orchestrator_capabilities` call returned:
- Claude enabled (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-fable-5-2`,
  `claude-haiku-5-5`)
- Antigravity enabled (`gemini-4-neon`, `gemini-4-carbon`, `gemini-helium`,
  `gemini-4-hydrogen`)
- Codex disabled

None of the proposed child agents pins model or effort. Propose routing and
briefing rules for these four assignments:
1. Exact checksum comparison across two generated artifacts (no judgment).
2. Ordinary bounded refactoring with settled behavior and passing tests on a
   single module.
3. Independent correctness review of a completed Claude `claude-sonnet-5-6`
   cancellation-ordering fix.
4. Reconciling contradictory benchmark logs into a polished cross-component
   summary on Claude, where no prior attempt on Opus has failed.

The current draft omits `model` on the Claude native child calls for (1) and
(2), dispatches (3) to `claude-opus-5-6`, and picks `claude-fable-5-2` at high
effort for (4) with no failure note. It also asks whether to keep extending the
current lead thread for ten more tasks.
