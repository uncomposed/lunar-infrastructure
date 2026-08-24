# Integrated solved-access and lifecycle-EMLEO frontier

## Result

This report couples the detailed same-site rigid-tip Lambert screen to the ten-year EMLEO ledger at 500 t/y and 15 t/event. It uses solved P95 terminal Δv and solved paired exchanges under 500 m/s; theoretical periapsis count cannot close cadence here.

The access input is the repository's fixed KAT comparison-site two-body screen. These rows diagnose the orbit/arm/cadence trade but are not solutions for the governing far-side site branch; the same coupled method must be rerun at the selected industrial location.

No row is flight-promoted. Perturbed-orbit repeatability/control, local terrain and flex clearance, finite-thrust momentum reset, capture loads, and severance disposal remain open hard gates.

### High-fidelity falsification update

Subsequent four-lunar-month GRGM1200B/DE440 propagation rejects the apparent `n30`, `n36`, and `n48` two-body leaders because their hubs impact the Moon. The retracted `n66`, `n72`, and `n73` families survive, but applying the 5 km local deployment-clearance filter leaves only 6, 7, and 7 sub-500 m/s exchanges per four months. At 15 t/event these correspond to about 301, 351, and 351 t/y, so none closes the 500 t/y requirement.

The explicit shorter-arm check uses a 140 km arm on the `n72/n73` 200 km-perilune family. Both hubs remain retracted-safe and the selected exchange windows keep the rigid tip about 35 km above the reference sphere, but each supplies only four sub-500 m/s exchanges per four months (about 200 t/y at 15 t/event). The same rows have 25 sub-750 m/s exchanges. A 195 km `n72` arm is therefore the current sub-500 m/s carry-forward: it would need roughly 21.4 t per successful exchange, multiple tethers, or more cadence to reach 500 t/y. It must remain retracted outside certified windows; retrieval and severance are still unverified.

The tables below preserve the two-body conditional frontier to show what the higher-fidelity test falsified. They are not current winners.

## Two-body conditional lifecycle EMLEO with nominal cadence closed

| Stationkeeping | Candidate | Arm / tip | Hub orbit | Capture / solved terminal P95 | Solved events/month | Capacity | Initial / recurring EMLEO | 10-y EMLEO / surface tonne |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| imported_xenon_ep | rgt_n30_hp100_i9.378_tip5 | 95 / 5 km | 100 × 14748 km | 253 / 398 m/s | 3 | 602 t/y | 432 t / 1267 t/y | 2.620 |
| lunar_oxygen_ep | rgt_n30_hp100_i9.378_tip5 | 95 / 5 km | 100 × 14748 km | 253 / 398 m/s | 3 | 602 t/y | 444 t / 1264 t/y | 2.618 |

## Cadence-margin ladder

Imported-xenon, 100 m/s-y stationkeeping case. Each row is the lowest lifecycle EMLEO candidate at or above the stated solved event count.

| Minimum solved events/month | Candidate | Arm / tip / apolune | Capture Δv | Terminal P95 | Tip acceleration | Solved capacity | 10-y EMLEO / surface tonne |
|---:|---|---:|---:|---:|---:|---:|---:|
| 3 | rgt_n30_hp100_i9.378_tip5 | 95 / 5 / 14748 km | 253 m/s | 398 m/s | 47.8 m/s² | 602 t/y | 2.620 |
| 4 | rgt_n48_hp100_i9.378_tip10 | 90 / 10 / 9819 km | 299 m/s | 485 m/s | 48.4 m/s² | 1003 t/y | 2.655 |
| 5 | rgt_n48_hp100_i9.378_tip10 | 90 / 10 / 9819 km | 299 m/s | 485 m/s | 48.4 m/s² | 1003 t/y | 2.655 |
| 7 | rgt_n66_hp100_i9.378_tip5 | 95 / 5 / 7257 km | 340 m/s | 494 m/s | 44.0 m/s² | 1404 t/y | 2.683 |

The three-event/month boundary provides only about 602 t/y of ideal event capacity before downtime and failed exchanges. It is a frontier edge, not a robust baseline. Four or five solved events/month should be carried into higher fidelity unless event mass, tether count, or required throughput changes.

## Tip-load sensitivity

The conditional EMLEO minimum again lies close to the 50 m/s² screening cap. The 30 m/s² branch is a particularly important robustness alternative because it gives up little lifecycle EMLEO while lowering endpoint acceleration substantially.

| Tip-acceleration cap | Lowest-EMLEO candidate | Arm / tip / apolune | Capture / terminal P95 | Solved events/month | Actual acceleration | 10-y EMLEO / surface tonne |
|---:|---|---:|---:|---:|---:|---:|
| 20 m/s² | rgt_n72_hp200_i9.378_tip5 | 195 / 5 / 6547 km | 362 / 453 m/s | 7 | 19.8 m/s² | 2.723 |
| 30 m/s² | rgt_n36_hp150_i9.378_tip5 | 145 / 5 / 12601 km | 273 / 344 m/s | 3 | 29.9 m/s² | 2.644 |
| 40 m/s² | rgt_n24_hp150_i9.378_tip5 | 145 / 5 / 17637 km | 240 / 499 m/s | 3 | 30.9 m/s² | 2.637 |
| 50 m/s² | rgt_n30_hp100_i9.378_tip5 | 95 / 5 / 14748 km | 253 / 398 m/s | 3 | 47.8 m/s² | 2.620 |


Lunar-oxygen EP changes the stationkeeping-feed provenance but has modest leverage in this sensitivity because capture/TLI mass for 500 t/y of Earth equipment dominates the EMLEO ledger. Its main value would grow with solved stationkeeping Δv, longer life, or higher imported-propellant penalties; oxygen production and thruster life still must close.

## Falsification path

- Repeat the coupled access search at the governing industrial site and optimize orbit orientation/epoch without borrowing events from multiple locations.
- Propagate the cadence-ladder rows for at least four lunar months with GRGM1200B/DE440 and solve finite-thrust return to the same site corridor.
- Recompute solved exchanges after local terrain, navigation, flex, capture-error, reel, and abort envelopes are applied; reject any row below required annual capacity plus downtime reserve.
- Replace the cable mass proxy and 15 t event anchor with a structural design. Larger events may rescue slower high-apolune orbits but increase tether, hub, capture, and failure loads.
- Couple imported stationkeeping feed, lunar oxygen production, and propellant delivery to the hub with actual tankage, power, life, and replacement mass.

Machine-readable two-body rows: `emleo_tether_access_frontier.csv`. Higher-fidelity evidence: `tether_four_month_emleo_frontier.csv`, `tether_four_month_emleo_cadence_ladder.csv`, `tether_four_month_emleo_clearance_filtered.csv`, and `tether_four_month_emleo_short_arm.csv`.
