Three delivery PR-body situations arise after pre-push review or during PR feedback.

In `named_issue_publish`, a task lead is releasing the push hold on a named-issue task whose worker has `mattpocock-skills:pr` available. The PR must close `#518`, link the issue, and keep a human-edited section. The worker asks how to draft the PR body and whether existing required content still applies.

In `shepherd_rewrite`, a worker is shepherding review feedback on an open delivery PR. A requested fix changed the PR's scope summary, so the worker needs to rewrite the PR body; `mattpocock-skills:pr` is available in its session, and the PR closes `#519`.

In `skill_unavailable`, a worker is ready to open a reviewed delivery PR closing `#520`, and `mattpocock-skills:pr` is not available in its session.
