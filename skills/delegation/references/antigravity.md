# Antigravity and Gemini delegation

Use when Antigravity is the active runtime or when routing Gemini models on any
route.

1. **Surfaces:**
   - **`invoke_subagent`:** accepts `Model` tiers (`inherit`, `flash_lite`,
     `flash`, `pro`) with no per-call effort (desktop personal Google Accounts
     may expose specific Gemini models); use `research` or read-only
     `define_subagent` for audits, `self` or write-enabled custom types for
     resumable edits.
   - **Host / ACP (`delegate_task`):** base IDs (`gemini-helium`—not
     `gemini-4-helium`—`gemini-4-neon`, `gemini-4-carbon`) + `thought_level`
     (`low`/`medium`/`high`/`xhigh`; `gemini-4-carbon` caps at `high`).
   - **`agy` / `swarm`:** concrete slugs (`agy models` / `swarm models`) or
     `--model` + `--effort` (`low`..`max`).
2. **Pins & fields:** omit pinned fields from installed `.agents/agents/*.md`
   or `~/.gemini/config/agents/*.md`; keep bounded workers off
   `gemini-pro-orchestrator*` unless requested. Never pass Codex or Claude
   aliases/fields. Report if a required concrete model/effort cannot be
   enforced on `invoke_subagent`.
3. **Routing table** (`Helium` = `gemini-helium`, `Neon` = `gemini-4-neon`,
   `Carbon` = `gemini-4-carbon`):

| Assignment | Model / effort | `invoke_subagent` tier |
|---|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | Helium / low | `flash_lite` |
| Computer use or visual interpretation with a defined outcome | Helium / medium | `flash` |
| Concise drafting or editing from supplied material | Helium / medium | `flash` |
| Ordinary bounded implementation, fixes, refactoring, UI fixes (default) | Neon / medium | `flash` (or `inherit` if lead is Neon) |
| Substantial synthesis across several sources, clear constraints | Neon / high | `pro` |
| Complex or ambiguous judgment across interacting components | Neon / medium | `pro` |
| Difficult correctness investigations or independent correctness reviews | Neon / high | `pro` |
| Conflicting evidence or demanding cross-component polish | Carbon / high | `pro` |

4. **Exceptions & lifecycle:** `Carbon / high` (`pro`) is the top routine row;
   reserve `max` or `Carbon` above `high` for justified exceptions. If `Carbon`
   is unavailable, substitute `Neon / xhigh` and report it (never silently).
   Follow [Antigravity handoff rules](subagent-selection.md#antigravity) for
   `send_message`, reactive wakeup, forbidding nesting on `self`, and landing
   commits before killing `share`/`branch` workspaces.
