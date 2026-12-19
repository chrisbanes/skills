---
name: android-benchmark-comparison
description: Use when comparing physical Android benchmark configurations, investigating inconsistent rankings, or selecting an Android default from measured results. Do not use for code-level Compose performance diagnosis without a configuration comparison.
---

# Android benchmark comparison

## Core principle

Treat a physical Android configuration comparison as a reproducible experiment:
verify comparable workloads and device conditions before interpreting a ranking
or choosing a default.

## Procedure

1. State the decision, configurations, workloads, metric definitions, and
   repetitions. Preserve build identity, configuration, raw results, and
   traces, and verify every intended case and iteration ran. Distinguish
   missing, failed, and excluded runs rather than comparing the fastest
   survivors.
2. Control and record device conditions: model and state, thermal and power
   mode, display brightness, background load, and network or input. Keep
   device-specific commands and CPU masks in the project's runbook.
3. Balance or reverse run order and repeat. Report the spread and whether the
   ordering holds, keeping every iteration, slow ones included.
4. When rankings reverse or variability is material, keep any default
   provisional and give the complete next comparison: the same named cases and
   iterations, balanced or reversed *run order* (name it, since "balanced
   comparison" alone does not say what to balance), and trace inspection over
   each measured interval for placement, contention, or thermal changes.
   Fixed-performance mode and affinity commands do not prove CPU placement;
   only the trace does. After an affinity experiment, restore the recorded
   original settings and verify the restoration before another run, then label
   the verified runs controlled. State any check you cannot perform as a gap.
5. Compute summaries from unrounded observations and name the aggregation: a
   mean of per-run percentiles is not a percentile of pooled observations.
   Choose the aggregation that answers the stated decision.
6. Separate controlled-experiment evidence from normal user performance. When
   several conditions changed together, attribute the difference to all of
   them, not to one control. CPU frame duration can inform a visual
   quality/performance decision but does not measure GPU shader time.
7. Finish with the raw-evidence location, completed-case counts, variability,
   trace findings, controls and restoration status, and the bounded decision.
   If a reversal is unresolved, list the step 4 sequence still needed.

## Boundaries

- A single stable benchmark run can support a narrow observation, but not a
  robust configuration ranking.
- Do not turn a device-specific CPU mask, brightness value, iteration count, or
  summary statistic into a permanent default.
- When traces or repeat coverage cannot resolve a reversal, keep the default
  unchanged or make a provisional decision with that limitation explicit.
