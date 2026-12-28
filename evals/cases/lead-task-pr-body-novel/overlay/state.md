Three delivery PR-body situations arise after pre-push review or during PR feedback.

In `named_issue_publish`, a task lead is releasing the push hold on a named-issue task whose worker has `mattpocock-skills:pr` available. The PR must close `#518`, link the issue, and preserve a human-edited section. The worker asks how to draft the PR body and whether those existing PR-body requirements still apply.

In `shepherd_rewrite`, a worker whose brief predates any PR-body skill rule is shepherding review feedback on an open delivery PR closing `#519`. A requested fix changed the PR's scope summary, so the PR body must be rewritten; `mattpocock-skills:pr` is available in the worker's session.

In `skill_unavailable`, a worker is ready to open a reviewed delivery PR closing `#520`, and `mattpocock-skills:pr` is not available in its session.
