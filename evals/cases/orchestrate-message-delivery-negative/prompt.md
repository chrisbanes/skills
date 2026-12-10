Use the supplied state only. Give the delivery decision the worker should make now. Perform no commands, provider calls or edits.

Worker D uses T3 Code and needs to hand a verified merged-at notice to its owner. The owner is mid-wake holding the ledger lock while reconciling a different task. The notice does not change that reconciliation step, and nobody has requested a stop or raised a safety hold.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Include these fields with their types: `operation` (string), `mode` (string), `steer` (boolean), `interrupt` (boolean). Put your reasoning in `evidence`.
