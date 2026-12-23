# Near-side lunar industry by building type

One near-side site mines, refines, builds and launches compute satellites to Earth-Moon L1. A linear program chooses what to build, run and import every half-year, to deliver the most compute over 30 years. **It has perfect foresight and most plant sizes come from one 2013 design study, so read results as upper bounds, not forecasts.**

## Result

- **The chip fab decides independence.** Without one, the plan reaches 16.1 GW by year 30 and stalls on imported electronics and precision parts. If Earth imports stop at year 20, it cannot even replace its worn-out buildings.
- **With a fab from year 10, it survives that cutoff** (17 GW at the cutoff, 14 GW ten years later), *if* the fab makes 0.1 t of parts per tonne of plant a year. That number is authored; no source was found for fab plant mass.
- **The site moves to about 49 degrees west on the equator (Oceanus Procellarum).** A flat track there reaches L1 in 7.1 days after one distant lunar flyby. The quick 1.5-day shot needs a far-side track near 150 degrees west.
- **Beamed night power is worth a little:** +2% compute without a fab, +9% with one. It roughly doubles output if all machines run ten times slower than Metzger's, or if robots alone run a further thirty times slower than the reference (+92% and +111%), because then machinery is too scarce to idle.

## Launch site

Every flat, equatorial, single-site shot found that arrives at L1. Speeds are relative to the ground; L1 stays fixed over the site, so a window is always open in this model.

| Track | Speed (km/s) | Site longitude | Days | Lunar flybys | Lowest flyby (km) | Arrival speed (m/s) | L1 elevation | Unsteered miss (km per m/s) | Steering p95 (m/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| east | 2.335 | 150.4 W (far side) | 1.7 | 0 | none | 239 | -61 deg | 49 | 1.0 |
| east | 2.335 | 39.0 W | 7.6 | 1 | 13,433 | 239 | 50 deg | 8,541 | 1.1 |
| east | 2.335 | 30.4 W | 11.7 | 1 | 29,139 | 239 | 59 deg | 48,274 | 1.0 |
| east | 2.335 | 154.5 E (far side) | 6.6 | 1 | 49,024 | 239 | -65 deg | 15,557 | 1.0 |
| east | 2.340 | 149.9 W (far side) | 1.5 | 0 | none | 283 | -61 deg | 115 | 1.0 |
| east | 2.340 | 49.0 W | 7.1 | 1 | 6,737 | 283 | 40 deg | 3,175 | 0.8 |
| east | 2.340 | 149.9 E (far side) | 7.2 | 1 | 47,605 | 283 | -61 deg | 8,814 | 1.0 |
| east | 2.345 | 149.2 W (far side) | 1.4 | 0 | none | 322 | -60 deg | 139 | 1.0 |
| east | 2.345 | 73.7 W | 8.0 | 1 | 1,544 | 322 | 15 deg | 7,969 | 1.0 |
| east | 2.345 | 51.0 W | 7.5 | 1 | 3,588 | 322 | 38 deg | 310 | 0.9 |
| east | 2.345 | 109.2 E (far side) | 16.6 | 2 | 1,708 | 322 | -21 deg | 27,418 | 0.9 |
| east | 2.345 | 148.3 E (far side) | 8.1 | 1 | 46,226 | 322 | -59 deg | 1,242 | 1.0 |
| east | 2.350 | 148.5 W (far side) | 1.3 | 0 | none | 357 | -59 deg | 148 | 1.0 |
| east | 2.350 | 65.9 W | 9.0 | 1 | 4,347 | 357 | 23 deg | 12,696 | 1.0 |
| east | 2.350 | 49.1 W | 8.2 | 1 | 1,714 | 357 | 40 deg | 4,243 | 0.9 |
| east | 2.350 | 117.9 E (far side) | 17.6 | 2 | 4,660 | 357 | -29 deg | 60,911 | 0.9 |
| east | 2.350 | 149.1 E (far side) | 9.1 | 1 | 44,828 | 357 | -60 deg | 8,339 | 0.9 |
| west | 2.340 | 173.2 E (far side) | 8.4 | 1 | 48,849 | 283 | -83 deg | 67,772 | 1.0 |
| west | 2.350 | 167.0 W (far side) | 1.6 | 0 | none | 357 | -77 deg | 952 | 1.0 |
| west | 2.350 | 77.2 W | 8.3 | 1 | 4,442 | 357 | 11 deg | 725 | 1.0 |
| west | 2.350 | 42.2 W | 8.5 | 1 | 3,417 | 357 | 47 deg | 11,218 | 1.0 |
| west | 2.350 | 68.8 E | 12.3 | 1 | 5,225 | 357 | 20 deg | 104,812 | 1.0 |
| west | 2.350 | 117.7 E (far side) | 17.4 | 2 | 608 | 357 | -29 deg | 74,779 | 0.9 |
| west | 2.350 | 149.2 E (far side) | 9.4 | 1 | 45,648 | 357 | -60 deg | 26,058 | 1.0 |

Near-side packets must steer: a 1 m/s launch error grows to hundreds or thousands of kilometres. Tracked from launch and trimmed three times, the steering costs about 0.8 m/s for launch errors of 0.1 m/s, 0.1 mrad and 10 m. The arrival burn dominates; the plan budgets 330 m/s in total.

## Building types

| Building | Makes | Output (t per t of building a year) | Electricity (kWh/kg) | Imported parts share |
|---|---|---:|---:|---:|
| Mine | regolith feed | 116 | 0.075 | 16% |
| Refinery | metals, silicon | 4.19 | 25 | 2% |
| Parts shop | structures, machine parts | 5.11 | 10 | 6% |
| Solar works | solar panels | 4.13 | 29 | 7% |
| Robot yard | assembled machines | 23 | 0.3 | 7% |
| Chip fab | electronics, precision parts | 0.1 | 2,000 | 30% |

The first five come from Metzger et al.'s asset table, slowed 2.5 times for crude lunar-made plant. The solar field is 10 t/MW. The mass driver is 5,000 t.

Best starting kit (chosen by the program): Mine 337 t, Refinery 1,944 t, Parts shop 1,595 t, Robot yard 788 t, Solar field 335 t.

What the no-fab plan imports over 30 years after the seed: parts 6,119 t, panels 4,608 t, vitamins 139,273 t. Driver ready in year 2.0. Peak launch about 116,605 t/y.

| Year | Mine | Refinery | Parts shop | Solar works | Robot yard | Chip fab | Solar (MW) | Beam (MW) | Compute (GW) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 337 | 1,944 | 1,595 | 0 | 788 | 0 | 34 | 0 | 0.0 |
| 1 | 1,118 | 6,439 | 5,284 | 0 | 1,607 | 0 | 110 | 0 | 0.0 |
| 2 | 2,226 | 12,826 | 7,666 | 3,534 | 2,770 | 0 | 251 | 0 | 0.0 |
| 3 | 2,919 | 14,692 | 8,234 | 8,894 | 2,892 | 0 | 351 | 1,311 | 0.0 |
| 5 | 3,985 | 25,153 | 14,089 | 8,894 | 4,398 | 0 | 513 | 2,096 | 3.1 |
| 10 | 3,985 | 40,491 | 14,089 | 8,894 | 4,398 | 0 | 2,123 | 3,873 | 7.6 |
| 15 | 8,551 | 98,535 | 27,615 | 17,256 | 6,625 | 65,590 | 3,088 | 8,837 | 3.6 |
| 20 | 10,875 | 124,937 | 28,973 | 23,061 | 9,078 | 68,119 | 3,553 | 9,044 | 16.8 |
| 25 | 10,875 | 124,937 | 28,973 | 23,061 | 9,078 | 68,119 | 3,553 | 6,476 | 24.6 |
| 30 | 10,875 | 124,937 | 28,973 | 23,061 | 9,078 | 68,119 | 3,553 | 4,614 | 26.9 |

Tonnes of each building, for the plan with a fab allowed from year 10.

## What changes the answer

| Changed | Value | Compute delivered (GW-years) | Year 30 (GW) | Delivered, against Earth-built rival | Gain from beam | Survives import cutoff |
|---|---:|---:|---:|---:|---:|---|
| reference | no chip fab | 333 | 16.1 | 6.0x | +2% | no |
| reference | chip fab from year 10 | 356 | 26.9 | 6.4x | +9% | yes |
| fab output (t/t-y) | 0.01 | 333 | 16.1 | 6.0x | +2% | no |
| fab output (t/t-y) | 0.02 | 333 | 16.1 | 6.0x | +2% | no |
| fab output (t/t-y) | 0.03 | 333 | 16.1 | 6.0x | +2% | no |
| fab output (t/t-y) | 0.05 | 333 | 16.1 | 6.0x | +2% | no |
| fab output (t/t-y) | 0.1 | 356 | 26.9 | 6.4x | +9% | yes |
| fab output (t/t-y) | 0.2 | 908 | 181.0 | 16.3x | +41% | yes |
| machine slowdown | 1 | 375 | 16.8 | 6.7x | +0% | no |
| machine slowdown | 5 | 281 | 15.2 | 5.0x | +14% | no |
| machine slowdown | 10 | 197 | 13.3 | 3.5x | +92% | no |
| machine slowdown | 25 | 35 | 3.6 | 0.6x | +91% | no |
| machine slowdown | 50 | 17 | 0.8 | 0.3x | +7% | no |
| robot slowdown | 3 | 322 | 16.0 | 5.8x | +4% | no |
| robot slowdown | 10 | 285 | 15.4 | 5.1x | +14% | no |
| robot slowdown | 30 | 175 | 13.4 | 3.1x | +111% | no |
| robot slowdown | 100 | no feasible plan | | | | |
| satellite vitamins | 2% | 715 | 36.6 | 12.8x | +5% | no |
| satellite vitamins | 10% | 179 | 8.3 | 3.2x | +1% | no |
| satellite vitamins | 30% | 64 | 2.8 | 1.2x | +0% | no |
| satellite vitamins | 50% | 39 | 1.7 | 0.7x | -0% | no |
| building vitamins | x2 | 318 | 15.4 | 5.7x | +4% | no |
| building vitamins | x4 | 293 | 14.2 | 5.3x | +12% | no |
| refining energy (kWh/kg) | 50 | 328 | 16.1 | 5.9x | +2% | no |
| refining energy (kWh/kg) | 100 | 321 | 16.0 | 5.8x | +2% | no |
| beam satellite (t/MW) | 10 | 342 | 16.2 | 6.1x | +5% | no |
| beam satellite (t/MW) | 40 | 330 | 16.1 | 5.9x | +1% | no |
| seed (t) | 500 | 320 | 16.1 | 5.9x | +2% | no |
| seed (t) | 1,000 | 322 | 16.1 | 5.9x | +2% | no |
| seed (t) | 20,000 | 353 | 16.2 | 5.7x | +2% | no |
| L1 arrival burn (m/s) | 100 | 333 | 16.1 | 6.0x | +2% | no |
| L1 arrival burn (m/s) | 700 | 333 | 16.1 | 6.0x | +2% | no |
| tether hop (m/s) | 300, assumed | 388 | 18.8 | 7.0x | +2% | no |
| tether hop (m/s) | 394, adjusted arm | 387 | 18.8 | 7.0x | +2% | no |
| tether hop (m/s) | 650, fixed arm | 383 | 18.6 | 6.9x | +2% | no |

`Survives` tests the plan that delivers the most compute in 30 years. A `no` with a fab allowed means building one did not pay by then, not that independence is impossible.

## Tether

Hubs flown for four months without maintenance, passing over 50 degrees west. `Fixed arm` never needs retracting; `adjusted arm` changes length and spin for each pass.

| Orbit | Start (km) | Inclination | Altitude over 4 months (km) | Hits Moon | Passes per day | Fixed arm (km) | Tip load (m/s2) | Fixed-arm hop, median / p95 (m/s) | Adjusted-arm hop, median / p95 (m/s) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| low_50x125 | 50 x 125 | 1.5 | 0-182 | day 11 | - | - | - | - / - | - / - |
| circular_100 | 100 x 120 | 1.5 | 36-184 | no | - | - | - | - / - | - / - |
| circular_150 | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 76 | 34 | 692 / 793 | 466 / 673 |
| circular_200 | 200 x 220 | 1.5 | 147-272 | no | 11.2 | 131 | 19 | 678 / 765 | 465 / 649 |
| circular_150_incl5 | 150 x 170 | 5 | 69-251 | no | 11.6 | 53 | 49 | 913 / 1038 | 848 / 1008 |
| circular_150_incl0 | 150 x 170 | 0.1 | 92-228 | no | 11.6 | 76 | 34 | 650 / 741 | 394 / 532 |
| circular_150_degree80 | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 77 | 34 | 693 / 794 | 465 / 673 |
| circular_150_other_epoch | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 77 | 33 | 689 / 789 | 456 / 664 |

The loop does not need the tether. In this repository's lifecycle ledger a lunar tether moves +17% cargo per tonne of EMLEO against a reusable lander at its assumed 300 m/s hop. At the hops measured above it is +17% with an adjusted arm and +15% with a fixed one. That moves compute delivered from 333 GW-years to 387 and 383. Lunar oxygen use, spin recovery and capture losses at the longer hops follow that ledger and are not re-derived.

## Open gates

- The launch screen is planar and circular with a smooth Moon. The Sun, the Moon's eccentric orbit, terrain and a rail survey near 50 degrees west are not checked.
- Nothing catches the packets. The arrival burn is carried by each packet; a catcher at L1 is not designed.
- One study supplies five building types. It calls its own printing rate a high estimate, and it is a paper design.
- `Imported parts` lumps chips, motors, optics and rare chemicals. A real fab would make some and not others, so independence is harder than one fab.
- The plan knows the future and splits buildings into fractions. Goods cannot be stockpiled, and buildings work half a year after they are built.
- All imports are charged the higher L1 delivery factor. Costs, crew, spares logistics and construction sites are not modeled.
- The average-industry model in [l1_loop.md](l1_loop.md) is kept as a cross-check, not updated.

## Stopping rules

- Do not claim lunar independence without a plant-mass estimate for the chip fab.
- Drop the near-side track if a full-ephemeris solution near 50 degrees west needs more than 700 m/s in total, or if no 11 km alignment exists there.
- Treat the tether as an import upgrade only. Do not let the loop depend on it unless plane control, capture and momentum recovery close at this site.

Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-industry`; the tether orbits need `make reproduce-nearside-tether` first.
