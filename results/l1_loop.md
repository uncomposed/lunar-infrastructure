# L1 compute and power loop screen

Lunar industry makes satellites, a mass driver sends them to Earth-Moon L1, and L1 returns power for the lunar night. This is a stock-and-flow screen of that loop. **It is not a trajectory, factory, cost, or schedule result.** Most inputs are authored planning values.

## Result

- **The loop beats Earth-built satellites on Earth-launched mass at the reference values:** 14.5 GW alive at year 30, against 2.1 GW if the same mass on the same dates carried finished satellites to LEO. It takes until year 4.5 to overtake.
- **Imported chips and parts set the ceiling.** With 5% of each satellite imported, 5,000 t/y cannot sustain more than 17.5 GW. The reference reaches 83% of that.
- **It assumes an extremely productive robot factory.** The reference doubles itself in about 0.7 years early on. That is close to Metzger et al.'s modeled growth and has never been demonstrated.
- **Beamed night power does not earn its place at the reference values.** It beats batteries and fission, but gives no gain over idling at night and building more daytime industry (14.3 against 14.5 GW).

| Night option | Compute, year 30 (GW) | Same-EMLEO Earth-built rival (GW) | Overtakes rival (year) | Best growth period (y) | Industry, year 30 (t) | EMLEO (t) | Limit at year 30 |
|---|---:|---:|---:|---:|---:|---:|---|
| idle | 14.5 | 2.1 | 4.5 | 3.9 | 101,134 | 375,523 | Earth imports |
| beam | 14.3 | 2.1 | 4.7 | 4.0 | 50,796 | 384,449 | Earth imports |
| fission | 12.6 | 2.0 | 6.5 | 5.7 | 47,848 | 363,553 | Earth imports |
| battery | 3.5 | 1.8 | 19.8 | 15.1 | 32,523 | 320,504 | Earth imports |

`Best growth period` is the time, counted from the seed, spent on the driver and industry before exporting compute. It is chosen with perfect foresight for year 30.

## Night power

Mass needed to recover the output one MW of industry loses in the dark:

| Option | Hardware (t/MW) | What it is |
|---|---:|---|
| idle | 98 | extra daytime industry and solar |
| beam | 111 | L1 satellites; existing solar panels receive |
| fission | 250 | surface reactors |
| battery | 1,427 | storage plus charging solar |

Beaming ties with idling on hardware mass at 17.6 t per orbital electric MW; the reference is 20. End-to-end efficiency is 18%. Heavier, less energy-hungry machinery favors beaming. Two effects are not credited and also favor it: equipment that is damaged by going cold, and beam satellites that sell power to compute or other sites when a site is sunlit.

## Chip and precision-part imports

| Satellite mass imported | Loop, year 30 (GW) | Loop / rival | Overtakes (year) |
|---:|---:|---:|---:|
| 1% | 43.2 | 22.7 | 11.3 |
| 2% | 29.2 | 14.6 | 7.3 |
| 5% | 14.5 | 7.0 | 4.5 |
| 10% | 7.9 | 3.7 | 3.8 |
| 20% | 4.1 | 1.9 | 4.3 |
| 30% | 2.8 | 1.3 | 6.7 |
| 50% | 1.7 | 0.8 | never |
| 100% | 0.9 | 0.4 | never |

## Factory productivity

Finished goods per tonne of industry per year. No lunar factory has demonstrated any of these rows.

| Output (t/t-y) | Early doubling time (y) | Loop, year 30 (GW) | Loop / rival | Overtakes (year) |
|---:|---:|---:|---:|---:|
| 0.05 | never | 0.8 | 0.39 | never |
| 0.1 | never | 0.9 | 0.43 | never |
| 0.2 | 16.0 | 3.8 | 2.02 | 25.5 |
| 0.3 | 7.1 | 8.1 | 4.21 | 19.0 |
| 0.5 | 3.4 | 11.1 | 5.48 | 12.2 |
| 1 | 1.5 | 13.2 | 6.34 | 7.2 |
| 2 | 0.7 | 14.5 | 6.99 | 4.5 |
| 5 | 0.3 | 15.9 | 7.51 | 2.1 |

## One-at-a-time sensitivity

| Parameter | Value | Idle (GW) | Beam (GW) | Beam / idle | Loop / rival |
|---|---:|---:|---:|---:|---:|
| `earth_imports_t_per_year` | 500 | 1.47 | 1.40 | 0.95 | 6.9 |
| `earth_imports_t_per_year` | 20000 | 58.21 | 57.17 | 0.98 | 7.0 |
| `seed_industry_t` | 1000 | 14.51 | 14.25 | 0.98 | 7.0 |
| `seed_industry_t` | 20000 | 14.66 | 14.25 | 0.97 | 7.0 |
| `output_t_per_industry_t_year` | 0.5 | 8.53 | 11.05 | 1.30 | 5.5 |
| `output_t_per_industry_t_year` | 5 | 15.91 | 14.97 | 0.94 | 7.5 |
| `manufacturing_kwh_per_kg` | 25 | 14.68 | 15.09 | 1.03 | 7.1 |
| `manufacturing_kwh_per_kg` | 200 | 13.81 | 10.11 | 0.73 | 6.7 |
| `industry_import_fraction` | 0.02 | 16.52 | 15.19 | 0.92 | 7.7 |
| `industry_import_fraction` | 0.3 | 11.20 | 12.44 | 1.11 | 6.1 |
| `industry_life_years` | 7 | 12.12 | 11.78 | 0.97 | 6.0 |
| `industry_life_years` | 25 | 15.55 | 15.32 | 0.99 | 7.4 |
| `sunlit_fraction` | 0.4 | 13.96 | 14.23 | 1.02 | 6.7 |
| `sunlit_fraction` | 0.8 | 15.54 | 14.39 | 0.93 | 7.4 |
| `beam_orbital_t_per_mw_electric` | 10 | 14.52 | 15.01 | 1.03 | 7.1 |
| `beam_orbital_t_per_mw_electric` | 40 | 14.52 | 12.90 | 0.89 | 7.0 |
| `laser_efficiency` | 0.25 | 14.52 | 13.44 | 0.93 | 7.0 |
| `laser_efficiency` | 0.6 | 14.52 | 14.75 | 1.02 | 7.0 |
| `night_hardware_import_fraction` | 0.05 | 14.52 | 14.93 | 1.03 | 7.1 |
| `night_hardware_import_fraction` | 0.3 | 14.52 | 12.21 | 0.84 | 7.0 |
| `driver_mass_t` | 1000 | 14.60 | 14.31 | 0.98 | 7.0 |
| `driver_mass_t` | 20000 | 14.45 | 14.20 | 0.98 | 7.0 |
| `l1_insertion_and_correction_dv_m_s` | 50 | 14.63 | 14.39 | 0.98 | 7.0 |
| `l1_insertion_and_correction_dv_m_s` | 700 | 13.92 | 13.57 | 0.97 | 6.8 |
| `compute_t_per_mw` | 10 | 58.09 | 57.20 | 0.98 | 7.0 |
| `compute_t_per_mw` | 59 | 9.85 | 9.70 | 0.98 | 7.0 |
| `compute_import_fraction` | 0.01 | 43.24 | 41.28 | 0.95 | 22.7 |
| `compute_import_fraction` | 0.3 | 2.81 | 2.78 | 0.99 | 1.3 |
| `compute_life_years` | 4 | 8.49 | 8.37 | 0.99 | 7.1 |
| `compute_life_years` | 12 | 22.62 | 22.20 | 0.98 | 6.8 |

## All parameters at once

500 draws, log-uniform over the ranges above. These are shares of an authored box, **not probabilities**. The box holds no failing factory (output starts at 0.5 t/t-y, chip imports stop at 30%), so the first line shows the box is one-sided, not that the loop is safe.

- Loop holds more compute than the Earth-built rival at year 30: 100%.
- Beam ahead of idle by any margin: 19%; by more than 10%: 9%. Idle ahead by more than 10%: 54%.

## Physical checks

| Check | Value |
|---|---:|
| L1 distance from Moon center | 58,019 km |
| Launch-speed energy floor to L1 | 2.323 km/s |
| Packet payload after 150 m/s and 5% hardware | 88.6% |
| Peak launch mass | 94,321 t/y (258 one-tonne shots/day) |
| Driver average / peak power | 10 / 783 MW |
| Industry running load at year 30 (idle case) | 1,154 MW |
| Laser spot from L1 (1 m aperture, first null) | 147 m |
| Earth launches implied by imports | about 125 per year at 100 t |

Driver power is checked here but is not deducted from industry output; it is small beside the manufacturing load.

## Open gates

- **Site conflict.** L1 sees only the near side. The repository's baseline driver is on the far side, which would need an L2 station or a near-side site.
- The launch speed is an energy floor. No fixed-rail trajectory to L1, insertion solution, or navigation dispersion has been solved; 150 m/s is a guess.
- No factory exists. Output per tonne, energy per kilogram and import fractions are the core of the result and are all unproven.
- Industry is one average tonne. Chips, solar cells, smelting and robots are not separated.
- Compute is mass per MW only: no radiation, communications, demand, or chip-generation value.
- The rival spends the same EMLEO. The screen says nothing about cost, and a cheap uncapped Earth launch market could still win.
- Fleet capital scales linearly from a 500 t/y lifecycle row to 5,000 t/y.
- Export energy, eclipse, station keeping, laser safety and dual-use risk are not modeled.

## Stopping rules

- Give beamed power no credit unless a design beats 17.6 t per orbital MW, or cold-night damage or multi-site use is shown to change the comparison.
- Drop the lunar-manufacture case if the imported share of a satellite cannot fall below the break-even in the chip table.
- Reject any run whose import ledger does not close.

Inputs and provenance are in the manifest and [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-loop`.
