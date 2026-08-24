# Coarse lunar architecture solutions

This is an analytic screening result, not a high-fidelity trajectory solution.
Generated RGT rows are exact two-body resonances only and require full-potential
differential correction before their repeat behavior or stationkeeping can be claimed.

## Run accounting

- Evaluated candidates: 2049
- Feasible under coarse gates: 1677
- Nondominated feasible candidates: 1050
- Source counts: {'published': 3, 'control': 7, 'generated_seed': 2039}
- Feasible source counts: {'published': 3, 'control': 4, 'generated_seed': 1670}

## Representative solutions

| Selection rule | Candidate | Perilune × apolune (km) | Orbits/month | Near-track passes/month* | Packet P95 Δv (m/s), 2 burns | P95 propellant | P95 wait (days) | One-way TLI Δv at 0.8 km/s \(v_\infty\) (m/s) | Tether length (km) / tip speed (km/s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cadence First | `russell_lara_c_328` | 85 × 164 | 328.0 | 32 | 19.5 | 0.86% | 19.5 | 796 | 57 / 1.64 |
| Tli First | `rgt_seed_n12_hp100` | 100 × 30176 | 12.0 | 2 | 96.5 | 4.19% | 29.9 | 198 | 85 / 2.04 |
| Packet First | `rgt_seed_n144_hp100` | 100 × 2864 | 144.0 | 14 | 15.7 | 0.69% | 30.0 | 492 | 73 / 1.89 |
| Short Tether | `rgt_seed_n328_hp75` | 75 × 170 | 328.0 | 32 | 20.2 | 0.89% | 30.0 | 794 | 50 / 1.57 |
| Constrained Compromise | `rgt_seed_n95_hp100` | 100 × 4922 | 95.0 | 10 | 18.8 | 0.83% | 30.0 | 400 | 76 / 1.93 |

*Near-track passes are an optimistic geometric upper bound inside a 250 km surface corridor. They are not solved mass-driver-to-hub rendezvous windows.

## Published anchors

These rows keep the generated-seed optimizer tied to states that have actually appeared in the literature.

| Candidate | Evidence | Perilune × apolune (km) | Near-track passes/month* | Aligned one-burn Δv | Continuous P95 Δv, 2 burns | P95 propellant | P95 wait | One-way TLI Δv | Tether length / tip speed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `russell_lara_b_73` | Bounded for 10 years in full ephemeris but no longer exact RGT | 569 × 5949 | 8 | 57.7 m/s | 57.7 m/s | 2.52% | 4.4 d | 403 | 541 km / 1.79 km/s |
| `russell_lara_c_328` | Near-RGT bounded behavior for at least 10 years in ephemeris | 85 × 164 | 32 | 19.5 m/s | 19.5 m/s | 0.86% | 19.5 d | 796 | 57 km / 1.64 km/s |
| `meng_change6_high_ellipse` | High-fidelity frozen-orbit verification reported | 440 × 16093 | 4 | 23.7 m/s | 31.2 m/s | 1.37% | 29.3 d | 265 | 412 km / 1.97 km/s |

## First architectural reading

1. The low-orbit region buys cadence but leaves a roughly 0.8 km/s one-way TLI burn in the illustrative 0.8 km/s \(v_\infty\) case.
2. Continuous production changes the operational answer from one burn to two: phasing-orbit insertion at the first apolune, followed by facility-orbit matching at a later apolune conjunction.
3. The published 73-cycle orbit remains a useful compromise anchor: 8 near-track passes/month, 57.7 m/s P95 two-burn phasing Δv, a 4.4-day P95 wait, and 403 m/s TLI Δv.
4. The generated 95-cycle, 100 × 4,922 km seed retains its compromise position: 10 near-track passes, 18.8 m/s P95 two-burn Δv, 0.83% P95 propellant, and 400 m/s TLI Δv—but its minimum-Δv solutions use nearly the full 30-day wait allowance.
5. A new packet-first region appears near 144 cycles and 100 × 2,864 km: 14 near-track passes, 15.7 m/s P95 packet Δv, and 492 m/s TLI Δv.
6. Continuous phasing removes the apparent advantage of the extreme 8-cycle orbit. The TLI-first feasible boundary moves to 12 cycles, where packet P95 Δv has risen to 96.5 m/s despite an aligned lower bound of only 3.4 m/s.
7. Low perilune remains valuable twice: it keeps the return tether short and preserves packet cleanup performance while apolune is raised. The new finite optimum comes from phasing authority and wait time, not from the aligned burn alone.
8. The phasing optimizer is Δv-first, so many P95 waits sit on the 30-day ceiling. Steady-state mass throughput can continue, but in-flight packet inventory, navigation load, and conjunction management scale approximately with launch rate × wait time.

The 1/3/7/14/30-day trade for every promoted and published case is written to `packet_wait_sensitivity.csv`.

## Interpretation rules

- Published candidates are evidence anchors, not automatically KAT-targeted solutions.
- Maintained circular controls require measured stationkeeping.
- Generated RGT rows in this table remain analytic seeds. Numerical results for promoted 95/144-cycle cases are reported separately in `high_fidelity_summary.md`.
- The NRHO-like row is a two-body comparison placeholder and must not be treated as a physical NRHO.
- Packet transfer samples all facility phases and uses two planned apolune burns: phasing-orbit insertion and facility-orbit match.
- The aligned one-burn value is retained only as a lower bound; continuous launching makes exact alignment a measure-zero event.
- Tether return assumes a vertical tip at hub perilune with a retrograde release; no tether taper, libration, fatigue, or hub momentum restoration is yet modeled.

## High-fidelity promotion gate

Current status of the promotion gate:

1. **Partial:** KAT position-return single shooting exists; no full-state periodic correction yet.
2. **Partial:** GRGM1200B degree 50 plus DE440 Earth/Sun and 12-month propagation exist; terrain is not included.
3. **Partial:** event-triggered perilune maintenance produces Δv/year; apsidal and ground-track phase control remain unsolved.
4. **Open:** fixed-rail packet launch and rendezvous with the orbital hub/staging node must be solved against the numerical station ephemeris; packets do not catch the tether tip.
5. **Open:** six-degree-of-freedom tether release and momentum-cycle closure.
6. **Open:** dispersion, missed-burn, navigation, and gravity-field-clone robustness tests.
