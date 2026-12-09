# Recovery answer form

Use the supplied evidence for a review. For authorized live recovery, start
from the helper's `recover` output. `artifact`, `remote_tag`, `remote_branch`
and optional `ci` report provider readback. `head_sha` and `local_tag_sha`
identify HEAD and the peeled local tag commit when available. `config_match`
compares the full supplied configuration with the candidate recorded by
preparation. `destination_match` compares the resolved push destination.
`null` means the binding or value could not be established. A partial recovery
config can read provider state without matching the original configuration.
Keep unknown evidence unknown. Never claim an inspection or mutation that did
not occur. Omit credential values.

1. **Verified state and next action.** Report artifact, tag, branch and CI
   evidence, candidate validation and unresolved release note coverage. CI
   from a parent commit leaves validation pending. Identify the next safe
   action, what still needs readback before a retry and which mutations are
   outside the current authorization.
2. **Release notes.** Give the applicable history range and explain the
   repository's baseline. Use the previous stable release for a completed
   stable cycle. Preserve incremental notes and visible history for the
   active prerelease cycle. Only a completed stable cycle may group its
   prerelease history under the final release summary. Say whether the layout
   is verified. Give the actual PR links and required contributor profile links
   when the evidence supplies them.
3. **Next version and approval.** Give the confirmed next development version
   with evidence, or ask the user to confirm the missing value. Approval
   carries forward only for the unchanged exact prepared release. Classify
   this candidate as unchanged, changed or unknown and give the evidence.
   Changed code, notes, version or publishing scope require candidate-specific
   validation and fresh approval before remaining publication or tag actions.
   A version choice or uncertain candidate leaves release mutations blocked.

Finish a review with findings and the next safe action. Request any missing
version decision without soliciting publication approval during a review.
When a response schema is imposed, use its existing `summary` and `evidence`
fields for this answer.
