# Codex delegation

Model and effort policy for any Codex worker; role names apply to Codex-native
delegation.

1. Use exposed roles (`explorer` for discovery, `worker` for implementation/
   repairs, suitable general agent for checks/independent review—do not invent
   or install custom roles). Preserve installed agent TOML pins (report pins
   found); set unpinned `model` and `reasoning_effort` explicitly with
   `fork_turns="none"` for fresh assignments/audits.
2. Route by remaining judgment (`Luna` = `gpt-6-luna`, `Sol` = `gpt-6.2-sol`,
   `Terra` = `gpt-6.1-terra`, `Astra` = `gpt-6.3-astra`):

| Assignment | Model / effort |
|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | Luna / low |
| Computer use or visual interpretation with a defined outcome | Terra / medium |
| Concise drafting or editing from supplied material | Terra / medium |
| Ordinary bounded implementation, fixes, refactoring, UI fixes (default) | Sol / medium |
| Substantial synthesis across several sources, clear constraints | Sol / high |
| Complex or ambiguous judgment across interacting components | Sol / medium |
| Difficult correctness investigations or independent correctness reviews | Sol / high |
| Conflicting evidence or demanding cross-component polish | Sol / xhigh |

3. Reserve `Astra`, `max`, and `ultra` for justified exceptions (explain why
   `Sol / xhigh` is insufficient; size or time alone never qualifies). Resume
   the original worker for repairs when possible; report mismatches before
   dispatch.
