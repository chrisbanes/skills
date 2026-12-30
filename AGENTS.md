# AGENTS.md

Instructions for AI agents (Claude Code, etc.) working in this repo.

## When adding, renaming, or removing a skill

1. **Update `README.md`** — keep the "Skills" list in sync. Each entry links to the skill's `SKILL.md` and summarises what it covers. If you add a skill and don't update the README, the change is incomplete.
2. **Add evaluation coverage** — add the new skill to the relevant evaluation suite, with direct, novel, and no-change cases that exercise its expected behavior and restraint. Keep those cases in `evals/`, with deterministic validation where applicable; runtime `SKILL.md` files do not carry RED/GREEN scenario sections. A new skill is incomplete without evaluation coverage. Self-check each case per [Eval case self-check](#eval-case-self-check).
3. **Do not update plugin or skill versions unless explicitly asked.** If the user asks for a release/version bump, use the release system below.

Skills under `.agents/skills/` that set `metadata.internal: true` and are
excluded from the plugin are exempt from steps 1 and 2.

## Skill authoring checklist

Write skills for **frontier models**. State principles, concrete trigger boundaries, and hard invariants once; omit defensive restatements, boilerplate hand-holding, and speculative low-probability edge guards that belong in harness permissions, branch protection, or deterministic scripts.

Before considering any skill addition or edit complete, verify:

1. The frontmatter description starts with `Use when` and contains concrete trigger conditions only.
2. The body states one core principle and gives ordered, imperative steps for workflows, safety gates, and checks; avoid code recipes where model judgment belongs.
3. Non-obvious rules state their reason in a short clause; restrictive rules and cautions state scope, reason, and exception or go-ahead together so literal models do not stall on routine work. When revising a skill, prune cautions whose reason no longer holds.
4. Every token earns its place: cut text that is not unique context because the model already knows or does it anyway, state principles rather than past-failure war stories, avoid ALL-CAPS shouting, bare prohibition lists, and "think harder" padding (use effort settings instead), and read the finished text as the receiving model—could it succeed with only this, does it know why, and is anything superfluous?
5. Tables support rather than replace the procedure; failed checks specify the next action, and the procedure has an explicit finish gate.
6. Examples are minimal and behavior-preserving; exceptions and non-applicable cases are explicit.
7. Domain skills default to a single self-contained `SKILL.md` (no `references/` hop) unless a separate reference is genuinely needed (e.g., provenance or large optional tables). Any trim made to fit a byte cap changes no rule's meaning; move detail to a reference or a stdlib-only Python 3.9+ helper script (`skills/<skill>/scripts/*.py`) when mechanical checks are error-prone.
8. State core security and authority boundaries once cleanly (untrusted external text, user-only destructive/merge/start authority, exact-SHA guards); do not pile on low-probability edge-case ceremonies.
9. When evaluation coverage is required, the evaluation corpus includes direct, novel, and no-change coverage, including a counterexample against over-application, and each case passes the [eval case self-check](#eval-case-self-check).
10. Shipped skill text refers to "the user", never to the repository owner by name (except `grounded-writing`, whose subject is the owner's writing), and names specific models only in `delegation`, which holds the model mappings; other skills route model choice through `delegation`.
11. README integration is updated where applicable, `npm run lint` passes, and versions remain unchanged unless requested.

## Eval case self-check

For every new or changed eval case, verify:

1. The setup holds for every scenario in the case.
2. A rule-correct answer passes every rubric item and structured field, and the targeted failure fails at least one.
3. Every structured field's format is defined in `prompt.md`.
4. The prompt does not hand over the answer.

`npm run evals:validate` enforces the deterministic part: each `decisions` field is named in `prompt.md`.

## Evaluation result documentation

- Keep the result tables in `README.md` and `evals/README.md` synchronized. Each
  cell shows the latest available result for that skill and metric.
- Replace superseded values in place. Do not turn either README into a journal
  of dated runs, targeted rechecks, repair history, or per-run commentary.
- Keep detailed scorecards, audit decisions, run provenance, and historical
  evidence in evaluation artifacts and the change record, not in the READMEs.
- Update only metrics supported by the latest evidence; leave unrelated skill
  results unchanged.

## Evaluation runs

- Routine tasks may add or update evaluation coverage and run deterministic
  checks, but must not execute live model evaluations unless the task explicitly
  requests them. `npm run lint`, `npm run evals:validate`, and `npm test` do not
  make live model calls.
- For pre-release live evaluations, follow the manual checklist in `README.md`.

## Eval proposals from delivery review

- When delivery review finds a defect in skill guidance or agent behaviour that
  a prompt-level eval case could reproduce (for example, trimming a `SKILL.md`
  to fit a byte limit dropped safety rules), propose an eval case for it only
  when the failure meets the bar: seen at least twice (in different tasks or
  review rounds), or has security, data-loss, or authority impact.
- Group proposals into one issue per skill or theme, not one per finding.
- Exclude code-only and script findings; unit tests cover those.
- The task lead lists the proposals in its `<id> retired` hand-back.
- With the `Follow-ups` setting on, the bot files them `needs-triage`. The user's single
  accept in the digest promotes them to `ready-for-agent` and queues them; a
  reject closes them as not planned. With it off, the bot asks first.
  Never add an eval case to a PR automatically.

## Release/version system

- Use CalVer: `YYYY.M.D` for the first release of a day and `YYYY.M.D.N` or
  `YYYY.M.D.NN` for additional releases that day. Daily release numbers range
  from `.1` to `.99`; single-digit values are normalized to a zero-padded form,
  so `.1` and `.01` both resolve to `.01`.
- Do not zero-pad month or day values. Use `2026.6.17`, not `2026.06.17`.
- Keep root `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `package.json` on the same version.
- New Git release tags should match the manifest version exactly.
- Existing zero-padded tags from before this policy map to the non-padded manifest version. For example, origin tag `2026.06.16` maps to manifest version `2026.6.16`.
- Only cut a release when publishing installable changes. Skill wording/fixes, new skills/triggers, removals, and renames all use the publication date as the version.
- Call out removals and renames clearly in release notes because they break existing user references.

## Skill layout

- Skills live at `skills/<skill-name>/SKILL.md`. **Flat** — never nest by language or topic. Encode the topic in the directory name instead (e.g. `kotlin-structured-concurrency`, not `kotlin/structured-concurrency`).
- The `name:` in the SKILL.md frontmatter **must match the directory name** exactly.
- Use lowercase kebab-case for directory and `name:` values.
- Keep shared references under the skill that owns them. Use relative links across sibling skills so installing all skills with `npx skills` includes every shared reference.

## Manifests

- Root `plugin.json`, `.claude-plugin/marketplace.json`, `.claude-plugin/plugin.json`, `.agents/plugins/marketplace.json`, and `.codex-plugin/plugin.json` are all JSON (not JSONC). Validate with `jq . <file>` before committing.
- Root `plugin.json` targets Agent Plugins v1.0.0 and contains only portable schema fields. Keep client-specific fields in the client manifests.
- The plugin `name` field in all three manifests must stay `chrisbanes-skills`.

## Commits and PRs

- Do not add AI attribution to commits or PRs — no `Co-Authored-By`, `Generated by`, or similar lines.

## What not to do

- Don't add CI, repository-wide build tooling, or standalone scripts unless
  asked. Skill-local scripts are allowed when they are part of an explicitly
  requested skill and provide deterministic behavior; test them.
- Keep Python tooling dependencies in the `pyproject.toml` dev group and run
  them through `uv` in CI and local development. Keep shipped
  `skills/*/scripts/*.py` compatible with Python 3.9+ and standard-library only.
- Keep raw `.log` files out of `evals/artifacts/` commits.
- Don't reorganise existing skills "for consistency" without a concrete reason; renames break user references.

## Agent skills

### Issue tracker

Use GitHub Issues for tickets and specs in `chrisbanes/skills`. Read [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md) when fetching, publishing, or updating tickets.

### Triage labels

Read [docs/agents/triage-labels.md](docs/agents/triage-labels.md) when interpreting or applying a triage role.

### Domain docs

This repo uses a single-context layout. Read [docs/agents/domain.md](docs/agents/domain.md) for the glossary and ADR rules when exploring the repo with an engineering skill.
