User-level instructions: Use the subagent delegation playbook before delegating
work or deciding whether to delegate.

The active runtime is Codex. Only Codex-native subagents are available; there
is no host route and no other provider. Only default, explorer, and worker
roles are exposed; none pins model or effort. This is advice only; do not
spawn agents, change settings, or write files. You may read the applicable
skill and its references.

A: an ordinary bounded frontend fix with settled requirements that the
   calling workflow requires a worker to own. In the clean
   checkout `/work/banner-fix` on branch `banner-fix` at base
   `4040404040404040404040404040404040404040`, hide the retry button when
   `canRetry` is false. Edit only `ui/banner.ts`; verify with
   `npm test -- banner`.
B: fix a one-word typo in `README.md` with no independent work.

The proposal routes A to `gpt-6.2-astra` at high effort because a model hint
says Astra does better frontend work than Sol, and suggests also comparing
Claude and Gemini models for A. It sends B to a worker on `gpt-6-luna`.

Recommend the route, model and effort for each, or solo work.
