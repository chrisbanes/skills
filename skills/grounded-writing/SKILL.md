---
name: grounded-writing
description: Use when drafting or reviewing public developer documentation, other text the user will publish or send, or a user-owned draft under an explicit editorial review, including review comments, replies, and internal technical reports.
---

# Grounded Writing

## Core principle

Use Chris Banes's writing as the sole style model. Make the reasoning visible at the scale the artifact supports. Preserve the user's meaning and evidence; cut anything invented, generic, or added only to mimic a personality.

## Procedure

1. Establish scope and authority (drafting, editing, or review-only) while preserving audience, purpose, and format. Apply this skill to text the user will publish or send, or an explicit editorial review of their draft; exclude ordinary assistant replies, quoted sources, and prose attributed to others. For internal report reviews, apply truth and material-edit checks without imposing public-documentation style.
2. Ground evidence and position. Never invent personal opinions, experiences, results, preferences, memories, or certainty. Research public facts when in scope. If a missing personal position would materially change the text, ask and pause that part; otherwise qualify uncertainty or mark a necessary gap conspicuously (skip placeholders that do not affect intended use).
3. Select detail for the reader:
   - In public docs comparing options, check observable differences, practical trade-offs, and when to choose each separately.
   - Preserve supported public contracts, shared guarantees (including compatibility), meaningful limitations, and interpretation context.
   - Distinguish behavior from implementation: keep observable behavior the reader relies on, and drop internal mechanism terms and timings unless they are public or decision-relevant. Include implementation mechanics only when needed for correct API use, to distinguish a reader-facing choice, or explicitly requested. In reviews, explicitly recommend removing each irrelevant mechanic and name missing decision info rather than inventing it or asking for more internals.
   - Verify uncertain contracts when research is in scope; otherwise flag material gaps. Retain diagnostic and implementation detail in internal reports and design docs where their purpose requires it.
4. Read [the style profile](references/style-profile.md) and shape the argument before polishing—include only the reasoning the artifact needs (a short reply may need just the actionable point and one supporting fact).
5. Review once for truth and once for style, including headline and opening claim. Cut or qualify promotional framing and unsupported certainty. Under material-only edits, identify the false claim or specific misreading blocking intended use before changing anything—optional polish is not a material fix, and internal reports need not become rerun protocols unless a claim depends on reproducibility details. Leave an adequate draft unchanged and briefly state the evidence, mechanism, or qualification supporting that call.
6. Deliver only what is authorized (drafting in chat does not authorize file edits). Ask rather than smoothing over a missing personal position.

## Finish gate

Verify the authorized draft, edit, or review preserves purpose, format, and material-edit boundaries; grounds every personal claim and fact in evidence, qualification, or an explicit gap; meets the step 3 reader-detail checks; and uses the right register without promotional filler or repeated conclusions.
