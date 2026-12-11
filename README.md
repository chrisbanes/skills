![Abstract illustration of a modular Kotlin and Jetpack Compose toolkit](docs/assets/skills-header.webp)

# Skills

A set of skills for Kotlin, Jetpack Compose, Android development, and grounded
writing.

The repository is also a portable [Agent Plugins](https://agent-plugins.org/)
v1.0.0 package. Conforming clients discover the root [`plugin.json`](plugin.json)
and the immediate skill directories under [`skills/`](skills/).

## Install

Install all skills together with the skills CLI:

```sh
npx skills add chrisbanes/skills --skill '*'
```

Shared references live in the skills that own them. Selecting all skills keeps
those links available. You can also install the complete plugin for your client.

### Upgrade and selective installation

The repository's cleanup skill is now `simplify-changes`. Update saved prompts
to use `$simplify-changes` or the plugin-qualified command in Claude Code.
Claude Code's built-in `/simplify` remains available.

If you install individual skills, include the skill directories that own the
references and workflow steps you use. The table lists direct dependencies.
Follow the dependencies of each installed skill for the workflows you use.

| Selected skill | Companion skills |
|---|---|
| `compose-animations` | `compose-performance`, `compose-state-and-effects` |
| `compose-component-design` | `compose-animations`, `compose-performance`, `compose-state-and-effects`, `compose-ui-testing-patterns` |
| `compose-focus-navigation`, `compose-ui-testing-patterns` | Each links to the other |
| `compose-performance` | `compose-component-design`, `compose-state-and-effects`, `gradle-run` |
| `compose-state-and-effects` | `compose-focus-navigation`, `compose-performance`, `compose-ui-testing-patterns` |
| `kotlin-api-design` | `compose-component-design`, `compose-performance`, `compose-state-and-effects`, `kotlin-control-flow` |
| `kotlin-concurrency-and-flow` | `compose-state-and-effects`, `gradle-run`, `kotlin-control-flow` |
| `kotlin-control-flow` | `gradle-run`, `kotlin-api-design`, `kotlin-concurrency-and-flow` |
| `deliver-issue` | `implement-with-subagents` for implementation and repair, `shepherd` for PRs, `to-plan` for planning, `run-project` for board references, `orchestrate` for provider operations, `lead-task` for review method |
| `gradle-run`, `simplify-changes` | `delegation` for routing and handoffs |
| `implement-with-subagents` | `delegation` for routing and handoffs, `to-plan` for boundary validation, `lead-task` for review method |
| `release-kotlin-library` | `changelog`, `gradle-run` |
| `orchestrate` | `lead-task`, `to-plan`, `delegation`, `implement-with-subagents`, `shepherd`, `simplify-changes`, `deliver-issue` for legacy readiness rules |
| `lead-task` | `orchestrate`, `to-plan`, `delegation`, `implement-with-subagents`, `shepherd`, `simplify-changes` |
| `run-project` | `deliver-issue`, `implement-with-subagents`, `lead-task`, `shepherd`, `delegation`, `to-plan` |
| `shepherd` | `lead-task` for repair guidance, `delegation` for log helpers, [`deliver-issue`](skills/deliver-issue/SKILL.md) for issue-level delivery |
| `to-plan` | `orchestrate` for tracker operations, `deliver-issue` for legacy tracker settings, `lead-task` for the review method, [`delegation`](skills/delegation/SKILL.md) for reviewer routing |
| `using-chrisbanes-skills` | The skill for the selected [route](skills/using-chrisbanes-skills/SKILL.md#common-routes) |

### Plugin installation

For Claude Code:

```
/plugin marketplace add chrisbanes/skills
/plugin install chrisbanes-skills@chrisbanes-skills
```

Or install as a Codex plugin:

```
codex plugin marketplace add chrisbanes/skills --ref main
codex plugin add chrisbanes-skills@chrisbanes-skills
```

On resume or compaction, Claude Code and Codex can remind an `orchestrate` lead
or a `lead-task` task lead to rebuild when the repository's ledger exists. The hook uses local Git refs
and Node.js. Codex requires trusting the plugin hook before it runs.

Or install as an OpenCode V2 plugin (2.0.22 or newer):

```json
{
  "plugins": ["chrisbanes-skills@git+https://github.com/chrisbanes/skills.git"]
}
```

OpenCode V1 1.18.29 or newer uses `plugin` instead of `plugins`.
See [`.opencode/INSTALL.md`](.opencode/INSTALL.md) for details.

Or install as an Antigravity plugin:

```
agy plugin install https://github.com/chrisbanes/skills
```

### External skill providers

Most skills in this repository are self-contained. The workflows below compose
with skills from other repositories; installing `chrisbanes/skills` does not
install them, and the workflows never install them implicitly.

| Consumer | Requirement | Provider | Source and install |
|---|---|---|---|
| [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) when the user or repository requires TDD | Conditional | `tdd` at approved test seams | [Matt Pocock's skills](https://github.com/mattpocock/skills): `npx skills add mattpocock/skills --skill tdd` |
| [`run-project`](skills/run-project/SKILL.md) explicit/repository-required test-first work | Conditional | `tdd` | [Matt Pocock's skills](https://github.com/mattpocock/skills): `npx skills add mattpocock/skills --skill tdd` |
| `run-project` Todo triage | Conditional | `triage` | [Matt Pocock's skills](https://github.com/mattpocock/skills): `npx skills add mattpocock/skills --skill triage` |
| `run-project` Wayfinder lane | Conditional | `wayfinder`, `research` | [Matt Pocock's skills](https://github.com/mattpocock/skills): use `--skill wayfinder` or `--skill research`; see the [workflow provider matrix](skills/run-project/references/workflow-providers.md) |

The default review task uses one fresh independent read-only reviewer
against the approved source and repository standards; no external review skill
or issue-tracker setup is required. Reviews include the production paths and
boundary cases examined and material uncertainty. The authoritative
[behavioral review and repair procedure](skills/lead-task/references/behavioral-review.md) covers
related boundary repairs, sensitive fixture calibration before expansion,
rendering-consumer tracing, repeated external findings and browser diagnostics.
Planning and implementation also share
[the boundary-validation rule](skills/to-plan/references/boundary-validation.md).

Delivery and planning select affected existing tests through shared-structure
consumers and structural audits. Unsettled fixtures establish one sensitive case
before expanding the acceptance matrix; established fixtures reuse valid evidence.

Review mode in `implement-with-subagents`, and review or setup mode in
`run-project`, do not require these external skills. See the
[`run-project` provider matrix](skills/run-project/references/workflow-providers.md)
for its lane-specific fallback and blocking behavior.

## Skills

### Start here

- Working on Compose state or effects? Start with [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md).
- Investigating recomposition, stability, or jank? Start with [`compose-performance`](skills/compose-performance/SKILL.md).
- Comparing Android benchmark configurations or a measured Android default? Start with [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md).
- Reviewing Flow or coroutine architecture? Start with [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md).

### Routing

- [`using-chrisbanes-skills`](skills/using-chrisbanes-skills/SKILL.md) — route Kotlin and Jetpack Compose work to focused skills, adding a second only for an independent decision in the same change.

### Benchmarking

- [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) — compare physical Android benchmark configurations with verified coverage, controlled conditions, trace-backed diagnosis of unstable rankings, and bounded conclusions.

### Jetpack Compose

#### State and side effects

- [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) — decide state ownership and effect lifecycle for local UI state, screen state holders, Flow collection, callbacks, cleanup, navigation, snackbar, analytics, and focus requests.

#### Performance

- [`compose-performance`](skills/compose-performance/SKILL.md) — diagnose stability, deferred reads, composition contracts, and cross-phase back-writing from concrete runtime evidence.

#### UI API design and layout

- [`compose-component-design`](skills/compose-component-design/SKILL.md) — design caller-placeable Compose APIs whose variable visual regions are caller-provided slots.
- [`compose-animations`](skills/compose-animations/SKILL.md) — choose Compose animation APIs for visibility, value targets, coordinated transitions, and content swaps; align with official quick guide and decision tree.
- [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) — design and test keyboard, TV, D-pad, and focus-first Compose navigation behavior.

#### Testing

- [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) — choose between plain UI tests, semantics assertions, key/focus tests, interaction state tests with MutableInteractionSource, screenshot tests, and integration tests.

### Kotlin

- [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) — review coroutine, raw `Thread`, and `Executor` ownership, cancellation, Flow state/event modeling, sharing, replay, and one-shot delivery.
- [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) — write and review Kotlin branching with subject `when`, guard conditions, sealed exhaustiveness, smart casts, nullable branching, and early returns.
- [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) — choose function owners, semantic domain types, and Kotlin Multiplatform platform boundaries.

### Writing

- [`changelog`](skills/changelog/SKILL.md) — reconcile Unreleased or specified-release notes with verified history, issue/PR links and contributor credit; preserve curated text and prerelease history across languages and publishing systems.
- [`grounded-writing`](skills/grounded-writing/SKILL.md) — draft or review public developer documentation and other user-owned text using Chris Banes’s writing as the sole style model, including internal report reviews, while preserving evidence, format, review-only authority, and material-edit restraint.

### Workflows

- [`simplify-changes`](skills/simplify-changes/SKILL.md) — review changed code for reuse, simpler logic, efficiency, and appropriate abstractions. A bare invocation reports findings. “Clean this up” applies and checks worthwhile edits.
- [`sharpen`](skills/sharpen/SKILL.md) — explicitly challenge and sharpen a task, prompt, investigation, or recurring workflow before planning or execution using primary material, real instruments, independent outside judges, optional altitude reframing with explicit prerequisites, and method-based range without persona roleplay, pausing for user approval and leaving already-sharp tasks unchanged.
- [`deliver-issue`](skills/deliver-issue/SKILL.md) — coordinate a named tracker issue and its descendants, or a verified board-controller handoff using the installed `implement-with-subagents` executor for each approved PR, diagnosis before planning for unresolved bugs in direct delivery, a planning-free fast path for small well-understood tickets, CI-supplied full-suite evidence, concurrent external review with verified draft support or earlier PR readiness, reusable scope approval and revision-isolated evidence with preservation checks, verification of the plan’s review verdict before the first push and after repairs, and PR shepherding, delivering to GitHub or GitLab code hosts; validate applicable live-qualification harness paths offline (isolated production stores for persistent paths, fake runtimes for asynchronous paths), then reconcile failures under bounded approved allowances.
- [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) — assess readiness, prepare, and verify Kotlin library releases; check the `gradle-maven-publish-plugin` prerequisite, use `changelog` for notes, prepare Metalava API snapshots, and follow repository checks and publication gates.
- [`gradle-run`](skills/gradle-run/SKILL.md) — run every agent-initiated Gradle command through a compact-output wrapper; recover run identity and bounded results by workflow ID with read-only status, and diagnose failures with optional investigation helpers.
- [`delegation`](skills/delegation/SKILL.md) — provider-neutral delegation playbook, loaded by name or through a one-line user-level opt-in, with host delegation discovery, Codex, Claude Code, and Antigravity/Gemini model routing, cross-provider model choice with advisory model hints, installed-role precedence, parallel briefs, independent audits, and lead acceptance.
- [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) — execute the tasks in the approved plan. Check every task’s runtime requirements before editing, route declared agent tasks, return failed checks to the affected task owner, and report evidence per task. A direct run of an older plan without a review task performs no independent review. Read-only orchestration assessment remains available.
- [`to-plan`](skills/to-plan/SKILL.md) — create risk-scaled implementation plans that prove baselines from green CI, with observable slices, consequential boundary validation and an explicit independent review task by default. Record the reason when the requester assigns review elsewhere. Support authenticated integration amendments, tracker-bound markers and explicit consumer handoffs. Standalone issue planning can start without `ready-for-agent`. Decide separate PRs by coherent deliverable boundaries.
- [`orchestrate`](skills/orchestrate/SKILL.md) — lead repository work from chat, named issues and a configured board. On T3 Code, admit issue outcomes in dependency order and assign each a task lead. New BB code tasks also get a task lead. The repository lead verifies the reviewed head and owns merge. Orca uses isolated workers.
- [`lead-task`](skills/lead-task/SKILL.md) — verify the repository lead's brief, diagnose and plan named work as needed, coordinate one implementation worker and its review, verify PR delivery and reconcile issue closure.
- [`run-project`](skills/run-project/SKILL.md) — explicitly triage, plan and deliver eligible tickets from a Project board, using Todo / In progress / Done, human-applied role authority, preserved label stops, scheduling and board review contracts supplied to the plan’s review task, with a GitHub or GitLab code host.
- [`shepherd`](skills/shepherd/SKILL.md) — poll open PRs and MRs directly in the controller, using a read-only helper only for a bounded large failed-log question, or follow a host PR monitor's wake events (such as Claude desktop's Auto-fix) instead of polling, triage review comments (including GitLab discussion reply, resolve and approval reads), and repair CI failures with affected checks and required integrated-candidate validation; start external review during CI while retaining final-head merge gates.

For a named issue or tree on T3 Code, ask the repository lead to deliver it
through [`orchestrate`](skills/orchestrate/SKILL.md). Each outcome gets its
own task lead, with a closure-only lead for a parent that has no PR of its
own. Explicit legacy `deliver-issue` and `run-project` invocations remain
available during the rollout.

Resolve tracker and code host separately. The
[GitHub](skills/orchestrate/references/github-delivery.md),
[Jira Cloud](skills/orchestrate/references/jira-binding.md) and
[GitLab](skills/orchestrate/references/gitlab-binding.md) bindings document
supported operations. Jira and GitLab are covered offline and are not used in
production.

When `run-project` has no explicit GitHub Project scope, it selects the sole
visible open, non-template Project linked to the verified repository. Supply a
Project URL when discovery is inconclusive.

Repositories using Matt Pocock's setup can share tracker and triage settings
with the delivery skills through `docs/agents/issue-tracker.md` and
`docs/agents/triage-labels.md`. Reference those files from trusted repository
instructions. Legacy Project and delivery overrides use `docs/agents/deliver-tasks.md`. The T3 named-issue path uses the bot's committed `docs/agents/orchestrate.md` facts.
Existing duplicate settings can coexist when they agree. See the
[shared configuration rules](skills/deliver-issue/references/provider-bindings.md#shared-repository-configuration)
and [setup procedure](skills/run-project/references/github-binding.md#additive-setup-for-an-existing-repository)
before removing duplicate fields from an active binding.

Delivery workflow migration: `run-github-project` is replaced by `run-project`;
`deliver-tasks` is split into board execution and `deliver-issue`; `deliver-spec`
is folded into their internal delivery procedures. All three old skill names are
removed without aliases. Existing configuration paths and durable records retain
their identities. For a local spec without a tracker issue, use
[`to-plan`](skills/to-plan/SKILL.md) in conversation mode to prepare one plan,
then use [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md)
to execute it. When authorized, open one MR from the verified integration branch.

Workflows that delegate agents share the [worker selection and handoff
reference](skills/delegation/references/subagent-selection.md). Each workflow retains its own
delegation trigger, authority, and acceptance rules.
Implementation model and effort requests apply to the agent who edits across
`implement-with-subagents`, `lead-task`, `deliver-issue`, and `run-project`, including the
delivery fast path.
Legacy direct delivery and board-dispatched tickets require the installed
[`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) skill at implementation.
The executor receives one approved PR's task graph, chooses ownership, and
returns the candidate with evidence for each task and any named checks that
PR CI will run. Delivery verifies the review task passed at the candidate head
before the first push. An approved plan missing the task goes back for amendment. In-scope CI
or review findings resume the same executor and implementation owners.

Planning and drain admission distinguish behavioral prerequisites, shared-file
mutation conflicts and final integration requirements. Plan-proven independent
preparation needs explicit slice ownership, permitted paths/resources, focused
checks and a stop before shared edits; native blockers, accepted-plan ordering,
resource grants and final integrated validation still apply.

Workflows that create worktrees (`implement-with-subagents` and `run-project`) share the
[checkout lifecycle](skills/implement-with-subagents/references/checkout-lifecycle.md).

### Delegation on another machine

Install a revision of `chrisbanes-skills` containing `delegation`, then
opt in by adding this line to `~/.codex/AGENTS.md` (Codex), `~/.claude/CLAUDE.md`
(Claude Code), or your global Antigravity rules under `~/.gemini/config/` (or
project `GEMINI.md`/`AGENTS.md`):

```markdown
Use `chrisbanes-skills:delegation` before delegating work or deciding whether to delegate.
```

Without that line, the skill loads only when invoked by name
(`$chrisbanes-skills:delegation` in Codex,
`/chrisbanes-skills:delegation` in Claude Code, or invoking
`delegation` by name in Antigravity); its description keeps
it from loading merely because a task involves delegation. No custom Codex,
Claude, or Antigravity agent definitions are required, and existing custom agent
pins remain authoritative. Verify available roles, model aliases, effort
controls, and permissions on each machine. `implement-with-subagents` continues
to own implementation orchestration.

### Migration from pre-cluster skills

This is a breaking taxonomy change. Replace the removed entrypoints as follows:

| Removed skills | Replacement |
|---|---|
| `compose-state-authoring`, `compose-state-hoisting`, `compose-side-effects` | [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) |
| `compose-recomposition-performance`, `compose-stability-diagnostics`, `compose-state-deferred-reads` | [`compose-performance`](skills/compose-performance/SKILL.md) |
| `compose-modifier-and-layout-style`, `compose-slot-api-pattern` | [`compose-component-design`](skills/compose-component-design/SKILL.md) |
| `kotlin-coroutines-structured-concurrency`, `kotlin-flow-state-event-modeling` | [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) |
| `kotlin-functions`, `kotlin-types-value-class`, `kotlin-multiplatform-expect-actual` | [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) |

## Contributing

Skills live at `skills/<skill-name>/SKILL.md`, flat (no language nesting). The `name:` in the SKILL.md frontmatter must match the directory name.

Frontmatter is validated against [`skills.schema.json`](skills.schema.json), which
tracks the core [Agent Skills specification](https://agentskills.io/specification)
and permits `disable-model-invocation` for Claude Code and Antigravity compatibility.
`name` and `description` are required; portable optional fields are `license`,
`compatibility`, `metadata`, and `allowed-tools`. Explicit-only workflow skills
also mirror that policy in Codex's `agents/openai.yaml`.

### Releases

Release versions use CalVer: `YYYY.M.D`, `YYYY.M.D.N`, or `YYYY.M.D.NN`, without
zero-padded month or day values. For example, use `2026.6.17` for the first
release of the day and `2026.6.17.1` or `2026.6.17.01` for another release.
Single-digit daily release numbers are normalized to the padded form, so both
inputs produce `2026.6.17.01`.

Keep root `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
`package.json`, and new Git release tags on the same version.
Existing zero-padded tags from before this policy map to the non-padded manifest
version, so `2026.06.16` maps to `2026.6.16`. Only bump versions when publishing
an installable release.

To publish a release, run the **Release** workflow from GitHub Actions. Leave the
version input empty to choose today's next unused UTC version, or provide a specific
CalVer value, optionally with a one- or two-digit daily release number. Use the
dry-run option to validate without creating a commit, tag, or GitHub release.
Automatic numbering checks existing tags and releases: the first release uses
`YYYY.M.D`, then subsequent releases increment the highest daily suffix through
`.99`. Gaps are not reused. If all daily numbers are exhausted, the workflow
fails and requires an explicit version or a release on another day.

The same workflow also runs nightly (02:17 UTC). It releases only if `skills/`,
`hooks/`, the plugin manifests, `.opencode/`, `.agents/`, `plugin.json`, or
`package.json` changed since the latest tag. Otherwise it exits without a release.

For local validation, install Node.js 22 and [uv](https://docs.astral.sh/uv/getting-started/installation/).
uv installs Python 3.11 or later as needed, following `pyproject.toml`.

Run the validation checks before pushing.

```sh
npm ci
npm run references:check
npm run lint
npm run evals:validate
npm test
```

CI runs these checks for every PR.

Run `npm run test:integration` with JDK 21 to exercise the Gradle fixture validators.

For a taxonomy change, also run the durable
[cluster behavior evaluation](tests/cluster-behavior.md). It checks routing,
required references, safeguards, exceptions, and finish gates at the public
agent-facing seam.

Before publishing a release, manually run the advisory evaluations for the
changed skills. Select each affected suite; when shared evaluation machinery
changes, include every suite affected by that change. Preview each suite with
the intended filters and current subject and judge cost assumptions:

```sh
uv run --locked python evals/run.py plan \
  --suite <suite> \
  --skill <changed-skill> \
  --model <model> \
  --reasoning <effort> \
  --judge-model <judge-model> \
  --judge-reasoning <effort> \
  --subject-cost-per-call-usd <amount> \
  --judge-cost-per-call-usd <amount> \
  --json
```

Repeat `--skill` for each changed skill. Without a `--case` filter, omitting
`--skill` selects all non-calibration cases in the suite. Calibration cases are
excluded unless you pass their explicit IDs with `--case`. Inspect `case_ids` in
the JSON output and confirm the selected cases match the intended scope before
reviewing call counts and estimated cost. The `plan` preview includes only the
counts and cost for first attempts. Execution may automatically retry each
subject and judge call once. Before `--execute`, get explicit cost approval for
up to twice the previewed subject calls, judge calls, and estimated cost, to
cover one retry per call. Execute the matching `run` command manually. Report
invalid or inconclusive results. Before any rerun, preview again, inspect its
`case_ids`, review the calls and cost, and get new approval for the same retry
headroom. Results remain advisory, not release gates. See
[`evals/README.md`](evals/README.md) for suite selection and command options.

## Evaluating skills

The advisory evaluator tests concrete scenarios modelled on real-world coding
work, with expected outcomes and no-change controls. It compares no-skill,
forced-skill, and automatic-routing runs. **Baseline** and **automatic** use
the cases eligible for automatic activation; **restraint** checks that a skill
does not make an unnecessary change. Scorecards also compare subject-side tokens,
tool calls, completed turns, elapsed time, and total attempted work per
successful outcome. The
table reports the latest available result for each skill and correctness metric.
These scores were produced using
[`gpt-6-luna`](https://developers.openai.com/api/docs/models/gpt-6-luna)
with high reasoning, judged by
[`gpt-6-sol`](https://developers.openai.com/api/docs/models/gpt-6-sol) with
high reasoning. Results are model- and reasoning-specific; other configurations
may perform differently. The human audit queue remains open. These are not merge
or release gates. The subject and judge each run on Codex by default, or on
Claude Code with `--runtime claude` and `--judge-runtime claude`; Claude runs need
an `--output-dir` outside the repository. See
[`evals/README.md`](evals/README.md) for evaluation setup and reproducibility.

Skill-revision compatibility checks compare old and revised instructions within
each model, separately from these benchmark scores. See the
[workflow compatibility record](evals/artifacts/2026-09-06-workflow-model-compatibility.md)
for Astra and 5.6 coverage and its current evidence limits.

| Skill | Baseline | Automatic | Restraint |
| --- | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 75.0% | 100.0% | 100.0% |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 86.7% | 100.0% | 100.0% |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 83.3% | 100.0% | 100.0% |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 83.3% | 100.0% | 100.0% |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 55.6% | 100.0% | 100.0% |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 41.7% | 100.0% | 100.0% |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 58.3% | 100.0% | 100.0% |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 44.4% | 100.0% | 100.0% |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`changelog`](skills/changelog/SKILL.md) | — | — | — |
| [`deliver-issue`](skills/deliver-issue/SKILL.md) | — | — | — |
| [`orchestrate`](skills/orchestrate/SKILL.md) | — | — | — |
| [`lead-task`](skills/lead-task/SKILL.md) | — | — | — |
| [`run-project`](skills/run-project/SKILL.md) | — | — | — |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) | — | — | 100.0% |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`sharpen`](skills/sharpen/SKILL.md) | — | — | — |
| [`shepherd`](skills/shepherd/SKILL.md) | — | — | 100.0% |
| [`simplify-changes`](skills/simplify-changes/SKILL.md) | — | — | — |
| [`delegation`](skills/delegation/SKILL.md) | — | — | — |
| [`to-plan`](skills/to-plan/SKILL.md) | — | — | 100.0% |

The `android-benchmark-comparison`, `compose-state-and-effects`,
`compose-ui-testing-patterns`, `gradle-run`, `grounded-writing`, `kotlin-api-design`,
`kotlin-concurrency-and-flow`, `kotlin-control-flow`, and
`release-kotlin-library` automatic cells, and the `to-plan` restraint cell,
use later focused evidence. Baseline and efficiency values use the complete
suite. The [improvement result record](evals/artifacts/2026-09-24-gpt6-improvement-results.md),
[targeted probe record](evals/artifacts/2026-09-24-gpt6-targeted-100-probes.md),
and [inline repair record](evals/artifacts/2026-09-24-gpt6-inline-repair-results.md)
give provenance and remaining failures.

### Skill efficiency

Values are per-run medians, baseline → automatic, followed by the automatic
percentage change. These subject-only measurements use the latest complete,
same-run evidence available for each suite and include failed runs and negative
controls. Baseline-to-automatic efficiency comparisons use only cases eligible
for automatic activation. Multi-skill scenarios contribute to every targeted
skill row. A turn is one completed top-level turn (a Codex `turn.completed` or a
Claude Code `result`); time remains environment-sensitive.
Run provenance and local scorecard paths are in the
[GPT-6 improvement result record](evals/artifacts/2026-09-24-gpt6-improvement-results.md).

| Skill | Tokens / run | Tool calls / run | Turns / run | Time / run |
| --- | ---: | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 58.6k → 85.4k (+46%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 28.2s → 34.8s (+23%) |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 48.7k → 73.4k (+51%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 24.4s → 29.5s (+21%) |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 59.1k → 84.9k (+44%) | 5 → 5 (+0%) | 1 → 1 (+0%) | 28.9s → 36.6s (+27%) |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 49.1k → 85.0k (+73%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 26.4s → 31.8s (+21%) |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 60.1k → 89.0k (+48%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 28.2s → 37.8s (+34%) |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 60.2k → 84.2k (+40%) | 5.5 → 5 (-9%) | 1 → 1 (+0%) | 27.1s → 26.8s (-1%) |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 59.8k → 104.3k (+75%) | 4 → 7 (+75%) | 1 → 1 (+0%) | 27.6s → 45.3s (+64%) |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 60.1k → 83.9k (+40%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 32.8s → 38.8s (+18%) |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 60.0k → 74.0k (+23%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 26.5s → 28.0s (+6%) |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 60.9k → 83.9k (+38%) | 5 → 5 (+0%) | 1 → 1 (+0%) | 26.2s → 38.5s (+47%) |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 46.9k → 53.8k (+15%) | 3 → 3 (+0%) | 1 → 1 (+0%) | 23.2s → 35.0s (+51%) |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 35.6k → 56.9k (+60%) | 2 → 4 (+100%) | 1 → 1 (+0%) | 23.2s → 22.1s (-5%) |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 70.2k → 88.3k (+26%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 42.1s → 43.9s (+4%) |

### Claude Code

Claude Code: `claude-haiku-5-5` with high effort, judged by `claude-sonnet-5-5` with high
effort on Claude Code. The metrics are defined as above, and `—` marks a cell with no
recorded result. Run provenance and scorecards are in the
[Claude Code result record](evals/artifacts/2026-10-19-claude-haiku-5-5-sonnet-judge-results.md).

| Skill | Baseline | Automatic | Restraint |
| --- | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 91.7% | 100.0% | 100.0% |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 86.7% | 100.0% | 100.0% |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 100.0% | 100.0% | 100.0% |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 91.7% | 100.0% | 100.0% |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 79.2% | 95.8% | 100.0% |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 88.9% | 100.0% | 100.0% |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 16.7% | 83.3% | 100.0% |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 91.7% | 91.7% | 100.0% |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 72.2% | 100.0% | 100.0% |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 61.1% | 94.4% | 100.0% |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`changelog`](skills/changelog/SKILL.md) | — | — | — |
| [`deliver-issue`](skills/deliver-issue/SKILL.md) | — | — | — |
| [`orchestrate`](skills/orchestrate/SKILL.md) | — | — | — |
| [`lead-task`](skills/lead-task/SKILL.md) | — | — | — |
| [`run-project`](skills/run-project/SKILL.md) | — | — | — |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) | — | — | 100.0% |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 16.7% | 100.0% | 100.0% |
| [`sharpen`](skills/sharpen/SKILL.md) | — | — | — |
| [`shepherd`](skills/shepherd/SKILL.md) | — | — | 100.0% |
| [`simplify-changes`](skills/simplify-changes/SKILL.md) | — | — | — |
| [`delegation`](skills/delegation/SKILL.md) | — | — | — |
| [`to-plan`](skills/to-plan/SKILL.md) | 16.7% | 100.0% | 100.0% |

Per-run medians, baseline → automatic, for the same configuration:

| Skill | Tokens / run | Tool calls / run | Turns / run | Time / run |
| --- | ---: | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 51.8k → 85.9k (+66%) | 6 → 8 (+33%) | 1 → 1 (+0%) | 47.7s → 46.4s (-3%) |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 52.2k → 72.8k (+40%) | 6 → 6 (+0%) | 1 → 1 (+0%) | 30.2s → 35.2s (+16%) |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 62.2k → 88.9k (+43%) | 7.5 → 8 (+7%) | 1 → 1 (+0%) | 44.6s → 56.9s (+27%) |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 94.3k → 103.8k (+10%) | 8 → 9 (+12%) | 1 → 1 (+0%) | 45.0s → 51.3s (+14%) |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 72.4k → 118.4k (+64%) | 7 → 9 (+29%) | 1 → 1 (+0%) | 39.4s → 51.3s (+30%) |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 87.0k → 88.3k (+2%) | 10 → 8 (-20%) | 1 → 1 (+0%) | 39.3s → 44.7s (+13%) |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 75.6k → 105.6k (+40%) | 6 → 5 (-17%) | 1 → 1 (+0%) | 36.3s → 29.9s (-18%) |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 96.7k → 101.8k (+5%) | 8 → 9 (+12%) | 1 → 1 (+0%) | 45.4s → 53.5s (+18%) |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 111.2k → 145.2k (+31%) | 9.5 → 10 (+5%) | 1 → 1 (+0%) | 47.1s → 50.4s (+7%) |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 119.5k → 138.1k (+16%) | 10 → 10 (+0%) | 1 → 1 (+0%) | 41.3s → 44.1s (+7%) |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 37.7k → 66.3k (+76%) | 3 → 3 (+0%) | 1 → 1 (+0%) | 22.0s → 22.6s (+3%) |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 46.6k → 73.6k (+58%) | 3 → 5 (+67%) | 1 → 1 (+0%) | 19.2s → 28.3s (+47%) |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 55.5k → 60.7k (+9%) | 5 → 3 (-40%) | 1 → 1 (+0%) | 43.6s → 54.9s (+26%) |
| [`to-plan`](skills/to-plan/SKILL.md) | 22.9k → 53.4k (+133%) | 2 → 4 (+100%) | 1 → 1 (+0%) | 9.4s → 21.8s (+132%) |

## License

[Apache 2.0](LICENSE)
