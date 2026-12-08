# Review checks

1. When rebuilding, resolve `Review checks` from the committed facts on the
   trusted default branch. A committed value
   replaces the table default. `none` leaves `AGENTS.md` as the sole review checklist.
2. Treat a value that conflicts with reviewer independence, read-only authority,
   SHA-bound `ship`, `fix-first` or `rethink` verdicts, exclusion of the worker's
   account, or any hold or grant rule as a contradictory fact. Apply the existing
   hold on contradictions.
3. Use [behavioral review](../../../implement-with-subagents/references/behavioral-review.md)
   and [review routing](../../../subagent-delegation/SKILL.md). Include the
   effective checks alongside `AGENTS.md` in every reviewer brief,
   including worker-owned review and rechecks. For the default, tell the reviewer
   to run `/code-review` and `/simplify-changes` on the candidate diff in report-only
   mode. Exclude fix, comment, edit and remote-write modes. If either command is
   unavailable, apply its lens manually and say which command was unavailable.
   Check for correctness bugs and worthwhile behavior-preserving simplifications,
   respectively. Use the findings in the SHA-bound verdict like any other finding.
