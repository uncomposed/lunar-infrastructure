# DARE-like periapsis-continuation search: initial findings

## Outcome

This bounded search found **no simple high-apolune continuation** of the DARE-like element seed that retains frequent Moon-fixed periapsis revisit. The branch meets its predeclared stopping rule and should not be extended to 3,000–5,000 km apolune in its present form.

This is evidence against simple element continuation, not a proof that no differentially corrected or undiscovered family exists. The experiment used constructed element seeds rather than the published DARE Cartesian state and did not optimize a stationkeeping controller.

## Experiment and audit trail

All cases began at 50 km periapsis altitude and epoch 2039-01-01 TDB. The observable was the great-circle distance between the initial Moon-fixed periapsis point and **every subsequent detected periapsis**, rather than final-state closure after a lunar month.

1. Screen 24 longitudes and five near-equatorial inclinations for four revolutions with GRGM1200B degree 10.
2. Propagate the four best seeds at each apolune for 30 revolutions with degree 20.
3. Validate the promoted seed for 30 days with GRGM1200B degree 50, DE440 Earth and Sun perturbations, and DE440 lunar orientation.
4. At each apolune, validate a separate literature-oriented control at periapsis longitude 180° and inclination 1.5°.
5. Compute direct impulsive capture/departure at the 50 km periapsis from a common lunar arrival/departure condition of \(v_\infty=0.8\) km/s.

The executable search is [run_periapsis_continuation.py](../scripts/run_periapsis_continuation.py). Machine-readable results are in [periapsis_continuation_validation.csv](periapsis_continuation_validation.csv), the complete coarse grid is in [periapsis_continuation_screen.csv](periapsis_continuation_screen.csv), and configuration plus file hashes are in [periapsis_continuation_manifest.json](periapsis_continuation_manifest.json).

## Literature-oriented control results

| Apolune altitude (km) | Period (h) | Periapses in 30 d | Maximum miss (km) | P95 miss (km) | Minimum trajectory altitude (km) | Capture/departure per leg (m/s) | Saving vs. 50×125 km (m/s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 125 | 1.943 | 369 | 154 | 152 | 49.8 | 802 | 0 |
| 250 | 2.044 | 352 | 5,419 | 4,994 | 49.6 | 776 | 26 |
| 500 | 2.250 | 319 | 5,428 | 5,138 | 48.9 | 729 | 73 |
| 750 | 2.463 | 292 | 5,432 | 5,152 | 48.1 | 688 | 114 |
| 1,000 | 2.682 | 268 | 5,430 | 5,158 | 47.8 | 653 | 149 |
| 1,500 | 3.139 | 229 | 5,431 | 5,159 | 50.0 | 595 | 207 |
| 2,000 | 3.619 | 198 | 5,429 | 5,148 | 50.0 | 549 | 253 |

The lunar half-circumference is about 5,458 km. Maximum misses near 5,430 km therefore mean that the periapsis point circulated nearly to the antipode, not merely that a narrow frozen island became somewhat wider.

## What the experiment falsified

### 1. Raising apolune does not preserve the DARE element orientation

The 125 km control remained in a bounded neighborhood, although its 154 km maximum miss does not satisfy the provisional 50 km footprint gate. At the very next continuation level, 250 km, periapsis circulated across almost the entire Moon. The 500 and 750 km levels continued the same failure trend, satisfying the three-step stopping rule.

### 2. Useful capture savings begin after revisit has already failed

The first tested case to save at least about 100 m/s per direct capture/departure leg was the 750 km apolune case. It had a 5,432 km maximum miss and 5,152 km P95 miss. The desired transfer benefit and every-periapsis site revisit did not overlap anywhere in this ladder.

### 3. Short-horizon, low-degree targeting produces false positives

At 125 km, the degree-10 four-revolution screen selected a seed with only a 2.1 km maximum miss. The same seed reached a 2,474 km maximum miss in the degree-50 30-day validation. A separately tested one-revolution position corrector could force its first return to numerical zero yet dispersed by tens of degrees over a month. Neither is evidence of a passive frozen orbit.

### 4. Monthly closure can hide failure at intermediate periapses

Some high-apolune cases finished the 30-day interval comparatively near the initial point even though their maximum and P95 misses were near a lunar half-circumference. Final-state or monthly repeat-ground-track error is therefore not an acceptable proxy for the requested every-periapsis revisit.

### 5. Stationkeeping remains unquantified

No annual stationkeeping number is reported because uncontrolled miss cannot be converted honestly into propellant without a targeting law and burn ledger. Since these candidates already fail the passive recurrence gate, building a controller for them would optimize a rejected branch. A future corrected family would still need per-burn impulses, burn timing, missed-event behavior, and annualized 50th/95th-percentile totals.

## Probability update

These are revised engineering priors, not statistical confidence intervals:

| Success definition | Prior before search | Updated prior | Interpretation |
|---|---:|---:|---|
| A modest, locally corrected DARE descendant with somewhat higher apolune and useful locking | 50–70% | **30–50%** | Still plausible because the exact published state and a long-horizon differential corrector were not tested, but simple element continuation failed immediately. |
| At least about 100 m/s capture saving per leg, periapsis within tens of kilometres every revolution, and under about 10 m/s/year stationkeeping | 20–35% | **10–20%** | The 100 m/s saving threshold was reached only after periapsis began full longitude circulation. |
| Periapsis below 200 km, apolune above 5,000 km, same point every orbit, and near-zero stationkeeping | 5–15% | **2–8%** | The mechanism appears to break well below the regime needed for a transformative capture reduction. |

For the exact simple continuation tested here—raise apolune while retaining the DARE element orientation or a nearby coarse-grid seed—the empirical result is **zero successful levels out of six above the baseline**, so its remaining likelihood is low enough to stop.

## Recommended next decision

Do not spend more computation extending this equatorial element ladder. If the every-periapsis requirement is firm, the next defensible work is:

1. obtain or reconstruct the exact DARE full Cartesian initial condition and validate it at the paper's epoch/force-model assumptions;
2. run a long-horizon, multi-event corrector only in the local 125–250 km apolune neighborhood;
3. require the corrected seed to survive degree escalation, epoch sweeps, and a real stationkeeping burn ledger before continuing upward;
4. in parallel mission trades, retain LRO-like polar quasi-frozen orbits as the flight-proven frequent-access comparator and NRHO/ELFO families as low-transfer-cost comparators, without relabeling their access as same-point every-periapsis revisit.

The most likely outcome is now a trade boundary rather than a single orbit that excels at all three objectives: low lunar orbit for high periapsis cadence and surface locking, versus high eccentricity for low capture/departure.
