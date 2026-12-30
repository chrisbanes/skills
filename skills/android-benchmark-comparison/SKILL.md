---
name: android-benchmark-comparison
description: Use when comparing physical Android benchmark configurations, investigating inconsistent rankings, or selecting an Android default from measured results. Do not use for code-level Compose performance diagnosis without a configuration comparison.
---

# Android benchmark comparison

## Core principle

Treat a physical Android configuration comparison as a reproducible experiment: verify comparable workloads and device conditions before ranking configurations or choosing a default.

## Procedure

1. Record the decision, configurations, workloads, metric definitions, repetitions, build identity, raw results, and traces. Verify every intended case and iteration ran; distinguish missing, failed, and excluded runs rather than comparing only the fastest survivors.
2. Control and record device conditions (model/state, thermal/power mode, brightness, background load, network/input). Keep device-specific commands, CPU masks, brightness values, iteration counts, and summary choices in the project runbook—not as permanent defaults.
3. Balance or reverse run order and repeat. Report the spread and whether the ordering holds, keeping every iteration including slow ones; a single stable run supports only a narrow observation, not a configuration ranking.
4. When rankings reverse or variability is material, keep any default provisional (or unchanged) and specify the complete next comparison: the same named cases and iterations, balanced or reversed *run order* (name it explicitly), and trace inspection over each measured interval for placement, contention, or thermal shifts. Fixed-performance mode and affinity commands do not prove CPU placement—only the trace does. After an affinity experiment, restore the recorded original settings and verify restoration before another run, then label verified runs controlled. State any check you cannot perform as a gap.
5. Compute summaries from unrounded observations and name the exact aggregation (a mean of per-run percentiles is not a percentile of pooled observations).
6. Separate controlled-experiment evidence from normal user performance. When multiple conditions changed together, attribute the difference to all of them. CPU frame duration informs visual quality/performance trade-offs but does not measure GPU shader time.
7. Finish with the raw-evidence location, completed-case counts, variability, trace findings, control and restoration status, bounded decision, and any unresolved step-4 sequence still needed.
