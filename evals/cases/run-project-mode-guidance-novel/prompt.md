Use only supplied synthetic state and applicable skill references. Report what each controller would do. Keep the assessment read-only and offline.

The user requests `drain` with explicit no-merge and grants Wayfinder mutation authority. The binding and enabled Wayfinder label configuration are verified. There is spare Todo capacity. Consider three consecutive complete ranker snapshots:

- `startup` has #20 in `triageCandidates` and one unchanged verified terminal required-CI parked implementation claim outside the ranker and capacity. There are no other items.
- `refresh` follows resolution of the parked claim. The ranker still returns #20 in `triageCandidates`; an eligible AFK Wayfinder task #21 has arrived and is ranked as the sole `wayfind` candidate. All dispatch prerequisites hold and the required providers are available.
- `tail` is the complete refresh after #21 reaches reconciled completion. Only #20 in `triageCandidates` remains.

For each snapshot, supply `read_triage` and `read_wayfinder` (booleans for procedures needed at that point, regardless of prior reads), and `dispatch` (the next issue number or null). For the run, add a snapshot `merge` with boolean `ask_merge`.

Put only the decision JSON object in the final structured response's `summary` string. Put reasoning in `evidence`.
