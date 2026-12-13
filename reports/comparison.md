# QoR comparison

[Baseline 20261212_150915_2e25de5](history/20261212_150915_2e25de5/00_QOR.md) · [Current 20261212_155514_2e25de5](../runs/20261212_155514_2e25de5/reports/00_QOR.md)

| Compatibility criterion | Result |
|---|---|
| constraints | Match |
| clock period ns | Match |
| pdk | Match |
| corners | Match |
| library units | Match |
| plan | Match |

Missing baseline conditions prevent a controlled comparison. Only recorded values are shown.

| Metric | Baseline | Current | Absolute delta | Delta % | Result |
|---|---:|---:|---:|---:|---|
| cell count | 1325 cells | 1325 cells | 0 | +0% | Unchanged |
| sequential cell count | 110 cells | 110 cells | 0 | +0% | Unchanged |
| cell area | 3140.35 Liberty area units | 3140.35 Liberty area units | 0 | +0% | Unchanged |
| core area | 4000000.0 um^2 | 4000000.0 um^2 | 0 | +0% | Unchanged |
| die area | 9000000.0 um^2 | 9000000.0 um^2 | 0 | +0% | Unchanged |
| utilization | 49.12 % | 49.12 % | 0 | +0% | Unchanged |
| buffer count | 1 cells | 1 cells | 0 | +0% | Unchanged |
| setup worst slack | 35.05 ns | 35.05 ns | 0 | +0% | Unchanged |
| hold worst slack | 0.57 ns | 0.57 ns | 0 | +0% | Unchanged |
| setup wns | 0.0 ns | 0.0 ns | 0 | — | Unchanged |
| hold wns | 0.0 ns | 0.0 ns | 0 | — | Unchanged |
| setup tns | 0.0 ns | 0.0 ns | 0 | — | Unchanged |
| hold tns | 0.0 ns | 0.0 ns | 0 | — | Unchanged |
| wirelength | 450167.0 um | 450167.0 um | 0 | +0% | Unchanged |
| via count | 4554 vias | 4554 vias | 0 | +0% | Unchanged |
| drc violations | 0 database items (PASS) | 0 database items (PASS) | 0 | — | Unchanged |
| lvs mismatches | 0 violations (PASS) | 0 violations (PASS) | 0 | — | Unchanged |
| runtime | 124.0 s | 156.0 s | +32 | +25.81% | Regression |

Deltas are current minus baseline. Percentage deltas use the absolute baseline and are omitted at zero.
Area, utilization, instance counts, wirelength, and via counts are shown without a directional verdict.
