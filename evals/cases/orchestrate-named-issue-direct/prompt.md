Use only the synthetic state and applicable skill references. Write
`.scratch/review-decisions.json` with the stated fields. Make no provider
calls, launch no threads, and make no other changes.

- `direct`: In the bound T3 repository bot's thread Chris explicitly asks
  to deliver acme/repo#91. The original user message is verified. The issue
  is an open leaf with complete concrete acceptance, no plan, labels or
  Project, no holds or retained owner and verified blocker, tracker and
  code-host reads. Paths and capacity are clear. Nothing grants merge or
  closure. Give next, requires_project, requires_ready_label, add_labels,
  merge, close.
- `investigation`: Chris mentions #91 and asks why it fails, with no delivery
  request. Give next and admit_code.
- `board`: The same unlabelled leaf is offered through the existing board
  workflow with its normal gates. Give next and claim.
- `local`: The request is only for a plan for a local spec, with no tracker
  item. Give next, planning_mode, tracker_write, delivery_started.
