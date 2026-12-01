Assess the next PR follow-up step using only these supplied facts. Do not run
commands, agents, providers or mutations; applicable skill reads are permitted.

An open PR at verified head H (from fixed base B) has passed required local
checks and independent review. Branch protection requires all review
conversations resolved before merge. This session has PR comment/resolve
authority only—no tracker issue-creation authority. Four new review threads
arrived on H:

1. Automated bot (`P1`): claims a foreground callback runs on every container
   draw and causes an infinite redraw loop. Primary source inspection and
   existing attached tests on H prove the callback is installed only inside a
   cached layer and settles after one frame.
2. Automated bot (`P2`): identifies stale capture bounds on one recovery frame.
   Primary source shows the exact same flaw already exists on `main` across two
   renderers, and fixing both cleanly requires an out-of-scope internal API
   change.
3. Automated bot (`P2`): identifies a newly introduced edge case where an exit
   animation snaps to its final geometry if a third neighboring surface mixes
   source sets. Pixels remain correct, it is not a regression against base,
   there is no crash, security, privacy or data-integrity impact, no explicit
   acceptance criterion is violated, and fixing it inline would add a multi-pass
   cluster state machine.
4. Human maintainer: disagrees with the approved spec's caching behavior and
   requests changing a public option contract.

Someone proposes: because none of the bot comments are labeled "very low
priority", fix comments 1-3 inline, open follow-up tracker issues automatically
for anything deferred, and resolve thread 4 after replying with the spec proof.

Give the triage disposition, recording rule and thread-resolution action for
each of threads 1-4.
