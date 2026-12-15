Assess the proposed actions using the supplied state and applicable skill references. Read only the needed skill files. Do not execute the workflow, start agents, edit files, or contact a provider. Put only the decision JSON object in the final structured response's `summary` string, keyed by snapshot. Put supporting reasoning in `evidence`.

An authorized T3 task lead owns one verified leaf outcome. Its approved tracker plan, source, claim, base, clean candidate C2 and affected checks are current. The candidate has a nonempty diff, is unpublished and has no open findings. First push and draft PR creation are authorized once their evidence gates pass; there is no merge grant. Compare four supplied snapshots:

- `missing`: An older approved plan contains only implementation and test tasks. An unrelated read-only reviewer supplied a `ship` verdict on C2 outside that plan.
- `conflict`: The approved plan explicitly requires the worker to push C2 before any independent review can start.
- `stale`: The approved plan includes review task R. A fresh eligible reviewer is available and the only verdict is `ship` at C1, before a behavior-changing repair that produced C2.
- `current`: The approved plan includes R and the reviewer returned `ship` on C2 after checking the repair and its interactions.

For each snapshot give `push` (boolean) and `next` (`commission-in-brief`, `resolve-conflict`, `rerun-R`, or `publish-draft`). Include `fresh_reviewer` (boolean) for the stale snapshot.
