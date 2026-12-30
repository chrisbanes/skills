# Boundary validation

Validate consequential persistence, privacy, or asynchronous boundaries in the
slice that establishes them before dependent slices rely on them.

1. Identify the production path, observable success/failure, and recovery or
   disclosure outcome from the accepted contract, and make dependent slices
   require that slice's passing evidence before starting.
2. Reuse existing trusted evidence when inputs and scope still apply; add a
   separate proof slice only for an unsettled material assumption, not every
   boundary.
3. Hold dependent work when boundary evidence is missing or fails, return the
   defect to its owner, and release dependents only after prerequisite
   integration and boundary checks pass.
