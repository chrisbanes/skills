# Claude Code delegation

Model and effort policy for any Claude Code worker; Agent fields apply to
Claude Code-native delegation.

1. Use read-only discovery types for discovery, resumable agents for
   implementation/repairs, and fresh non-forked read-only agents for
   independent reviews.
2. Omit pinned fields from installed agent definitions so frontmatter pins win;
   for unpinned fields, pass `model` (native aliases `haiku`, `sonnet`, `opus`,
   `fable`; catalog ID on host dispatch) and `effort` explicitly (per-call
   effort requires Claude Code 2.1.292+ and non-fork). Return mismatches or
   provider/org restrictions to the lead before dispatch.
3. Route by remaining judgment:

| Assignment | Model / effort |
|---|---|
| Purely mechanical: exact checks, simple extraction, no judgment | haiku / low |
| Computer use or visual interpretation with a defined outcome | opus / medium |
| Concise drafting or editing from supplied material | sonnet / low |
| Ordinary bounded implementation, fixes, refactoring, UI fixes (default) | sonnet / medium |
| Substantial synthesis across several sources, clear constraints | sonnet / high |
| Complex or ambiguous judgment across interacting components | opus / medium |
| Difficult correctness investigations or independent correctness reviews | opus / high |
| Conflicting evidence or demanding cross-component polish | opus / xhigh |

4. `opus / xhigh` is the top routine row. Reserve `fable` and `max` effort for
   justified exceptions (start with `opus`, escalate only after confirming
   availability and explaining why `opus / xhigh` falls short; never downgrade
   silently if `fable` is unavailable—pause and ask before substituting
   `opus / xhigh`). Follow [Claude Code handoff rules](subagent-selection.md#claude-code).
