# Lunar transport trade — equivalent mass to reference LEO

## Decision result

Primary boundary: **Earth-origin mass delivered to a 400 km circular, 28.5° LEO**. Earth launch propellant below LEO is not part of the architecture score.

At 500 t/y of inbound equipment, the expendable all-Earth reference requires **2,188 t/y to LEO**. Reusable landers with lunar LOX at lunar orbit require 1,581 t/y. Supplying lunar LOX to LEO with an aerocapture shuttle lowers that to 948 t/y. A lunar tether without Earth-depot LOX requires 1,355 t/y. Both momentum-exchange tethers require 776 t/y, or **674 t/y** when shuttle-delivered lunar LOX also supplies their 400-to-1,200 km handoff stage.

No row receives lunar fuel. Hydrogen fuel for lander ascent/descent, shuttle lunar departure, TLI, and lunar capture remains Earth-origin in every LOX-only case.

The reference lunar-tether rows pay the network architecture's ordinary lunar-insertion burn. A tether receives capture credit only when `lunar_tether_capture_dv_m_s` is populated from a candidate orbit; zero is reserved for an explicitly solved direct catch.

## What is counted

`Equivalent mass to LEO = Earth dry hardware + Earth oxidizer + Earth fuel including reserve/loss allowance`.

Lunar LOX loaded at an Earth-orbit depot is shown separately and is not Earth-launched mass. The Earth-origin shuttle hardware, hydrogen, TPS, distribution hardware, and replacements required to deliver it are included. Lunar ballast and Earth-tether recharge are lunar-capacity demands, not Earth mass.

For every burn:

1. `r(dv,Isp) = exp[dv/(g0 Isp)] - 1`.
2. `stage propellant = r payload / (1 - r stage-dry/propellant)`.
3. `Earth fuel loaded = Earth fuel burned / (1 - fuel reserve-and-loss fraction)`.
4. `Earth-origin LEO mass = Earth dry + Earth oxidizer + Earth fuel loaded`.
5. When lunar LOX is available at LEO, stage oxidizer remains in the physical wet stack but moves from the Earth-origin column to the lunar-origin column.
6. `Cumulative EMLEO(T) = initial EMLEO + T × recurring EMLEO/year`; payback is the crossover against the expendable all-Earth row.

Architecture-specific equations:

7. Expendable descent: `D = f_d P`; `p_d = r_d(P + D)`. The vehicle dry mass is consumed once per delivery.
8. Reusable orbital-LOX loop: `L = x r_d[P + D + f r_a D] / [1 - x r_d f r_a]`; `p_a = r_a(D + L)`; `p_d = r_d(P + D + f p_a)`. Here `P` is useful payload, `D` is lander dry mass, `x` and `f` are oxidizer and fuel fractions, and `L` is LOX lifted for the following descent.
9. Tank sizing: `C = max[C_ref, (1+s)m_LOX/x, (1+s)m_fuel/f]`; `D = D_ref + k(C-C_ref)`, with `k = 9.8/24.6`. The cycle and tank equations are iterated together until dry mass and capacity converge.
10. Lunar tether exchange: `upward lunar mass = downward wet exchange mass = payload + terminal kit + terminal propellant`. Useful oxygen is allocated first; ordinary lunar material can supply the remainder.
11. Hoyt mass anchor: `Earth-supplied lunar tether+facility mass = (15/2.5)(11.765 + 15) = 160.6 t`, rounded to 161 t. The separate 15 t reference counterbalance scales to 90 t and is assigned to lunar ISRU rather than Earth imports.
12. Earth-tether recharge proxy: `caught donor mass = thrown stack mass / min(energy efficiency, angular-momentum efficiency)`; its surface launch demand additionally includes targeting propellant and packet hardware.
13. Oxygen shuttle: `net depot LOX = gross payload LOX(1-loss) - lunar LOX used for the return`; annual lunar production also includes lunar-departure oxidizer.
14. Replacement flow: `annual replacement = installed Earth mass × replacement fraction`, or `dry mass × cycles/year / service-life cycles` for reusable vehicles.
15. Spin-recovery energy: `E = 0.5 |mass mismatch| v_tip² / recovery efficiency`.
16. Ideal taper screen: `A_root/A_tip = exp[safety factor × v_tip² / (2 specific strength)]`. This gives a ratio, not absolute tether mass.

One Earth-origin tonne at the lunar interface requires 2.49 Earth-origin tonnes in LEO with chemical TLI and capture, 2.20 t when lunar capture is avoided, and 1.00 t when both burns are avoided.

## Architecture comparison at 500 t/year

| Architecture | Earth dry to LEO t/y | Earth oxidizer t/y | Earth fuel t/y | Lunar oxidizer loaded at LEO t/y | Total EMLEO t/y | Saved vs baseline t/y | Initial EMLEO t | Payback y | Lunar LOX production t/y |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| expendable, all-Earth propellant | 682 | 1,185 | 321 | 0 | 2,188 | 0 | 0 | none | 0 |
| reusable lander + surface LOX | 622 | 1,410 | 398 | 0 | 2,430 | -242 | 899 | none | 144 |
| reusable lander + orbital LOX | 584 | 672 | 325 | 0 | 1,581 | 607 | 929 | 1.53 | 714 |
| reusable lander + lunar LOX at LEO | 592 | 0 | 356 | 672 | 948 | 1,240 | 1,469 | 1.18 | 1,578 |
| lunar tether + orbital LOX | 599 | 578 | 177 | 0 | 1,355 | 833 | 1,048 | 1.26 | 32 |
| lunar tether + lunar LOX at LEO | 607 | 0 | 204 | 578 | 811 | 1,378 | 1,588 | 1.15 | 776 |
| Earth tether + reusable lander + orbital LOX | 615 | 128 | 163 | 0 | 906 | 1,282 | 2,255 | 1.76 | 714 |
| Earth tether + reusable lander + lunar LOX at LEO | 617 | 2 | 169 | 126 | 788 | 1,401 | 2,795 | 2.00 | 876 |
| Earth + lunar tethers + orbital LOX | 628 | 110 | 38 | 0 | 776 | 1,412 | 2,266 | 1.60 | 32 |
| Earth + lunar tethers + lunar LOX at LEO | 629 | 2 | 43 | 108 | 674 | 1,514 | 2,806 | 1.85 | 171 |

The reference oxygen plant proxy supplies 2,000 t/y. Every 500 t/y row fits that proxy; the CSV exposes `oxygen_capacity_status` at higher demand. Surface-LOX-only reuse remains unfavorable because it imports descent oxidizer and carries the reusable lander down and back.

Each installed lunar tether also allocates 90 t of initial lunar-derived counterbalance. That stock is reported separately in the CSV and does not enter EMLEO; annual exchange ballast is a distinct throughput flow.

## Fuel provenance audit

| Burn or operation | Oxidizer in LOX-only architecture | Fuel in LOX-only architecture |
|---|---|---|
| Lander ascent | Lunar | Earth |
| Lander descent with orbital LOX | Lunar | Earth |
| Lunar-LOX shuttle departure | Lunar | Earth |
| Empty shuttle TLI and lunar capture | Earth, or lunar only when explicitly supplied at LEO | Earth |
| Generic inbound TLI and capture | Earth, or lunar only in the named `lunar LOX at LEO` rows | Earth |
| Tether terminal burn | Lunar LOX at lunar orbit | Earth |

Earth fuel receives a 5% reserve/logistics allowance at the LEO boundary. Full lunar water-derived LOX/LH2 is intentionally not modeled; none of these results may credit lunar hydrogen.

## Aerocapture shuttle delivery to Earth depots

These rows deliver exactly 1,000 t/y net LOX. The reusable shuttle carries 500 t LOX with 40 t dry mass, aerocaptures at Earth, and returns empty. Architecture capital includes the shuttle plus one 500 t depot proxy. GTO currently receives an explicit additional 2% delivery-loss proxy; deployment of the depot beyond reference LEO and the GTO aerocapture trajectory are not yet modeled.

| Depot | Return oxidizer source | Cycles/y | Gross LOX leaving Moon t/y | Lunar departure LOX t/y | Return oxidizer t/y | Earth fuel to LEO t/y | Earth oxidizer t/y | Earth hardware t/y | Total EMLEO t/y | EMLEO/net LOX |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LEO | Earth LOX | 2.04 | 1,020 | 111 | 0 | 40.4 | 119.2 | 11.1 | 170.7 | 0.171 |
| LEO | lunar LOX | 2.32 | 1,158 | 126 | 135 | 45.9 | 0.0 | 12.6 | 58.5 | 0.059 |
| GTO | Earth LOX | 2.08 | 1,042 | 114 | 0 | 41.3 | 121.7 | 11.3 | 174.3 | 0.174 |
| GTO | lunar LOX | 2.37 | 1,186 | 129 | 139 | 47.0 | 0.0 | 12.9 | 59.9 | 0.060 |

The oxygen delivery balance is `net depot LOX = payload LOX after destination loss - lunar LOX used for the shuttle return`. Lunar oxygen production additionally includes the shuttle's lunar-departure oxidizer. Earth hydrogen used for that departure is carried back to the Moon on the empty shuttle and is included in EMLEO.

## Assumptions

| Dial | Reference value |
|---|---:|
| generic LOX fraction of imported propellant | 0.78 |
| initial oxygen plant Earth mass (t) | 200 |
| oxygen plant replacement (/y) | 0.05 |
| oxygen plant output cap (t/t-y) | 10 |
| reference circular LEO altitude (km) | 400 |
| reference LEO inclination (deg) | 28.5 |
| Earth fuel reserve + logistics loss | 0.05 |
| LEO LOX transfer/loss fraction | 0.02 |
| oxygen shuttle LOX payload (t) | 500 |
| oxygen shuttle dry/payload | 0.08 |
| oxygen shuttle service life (cycles) | 100 |
| oxygen shuttle turnaround (days) | 19 |
| Earth-supplied lunar tether + facility (t/unit) | 161 |
| initial lunar-ISRU counterbalance (t/unit) | 90 |
| surface receiver Earth mass (t/unit) | 20 |
| lunar tether replacement (/y) | 0.02 |
| terminal kit/payload | 0.05 |
| lander delivery event payload (t) | 15 |
| reusable lander dry/payload | 0.653333 |
| reusable lander life (cycles) | 100 |
| lander turnaround (days) | 2 |
| lander propellant capacity (t) | 24.6 |
| added tank-system dry / added capacity | 0.398374 |
| required lander tank reserve | 0.05 |
| expendable lander dry/payload | 0.167742 |
| lander LOX fraction | 0.857143 |
| lander descent dv (m/s) | 1,800 |
| lander ascent dv (m/s) | 1,800 |
| tether terminal dv (m/s) | 300 |
| lander/transfer Isp (s) | 450 |
| lunar tether reset (days) | 1 |
| operating days/year | 350 |
| optional lunar handling cap (t/y) | not capped |
| Earth tether energy-transfer efficiency | 0.95 |
| Earth tether angular-momentum efficiency | 0.95 |
| Earth tether mass/throw mass | 10 |
| Earth tether replacement (/y) | 0.02 |
| Earth tether carrier/useful mass | 1.1 |
| reference equipment/event (t) | 50 |
| Earth tether service life (y) | 10 |
| optional recharge cap (t/y) | not capped |
| effective Earth-to-LEO dv (m/s) | 9,400 |
| effective Earth-to-LEO Isp (s) | 360 |
| TLI stage dry/propellant | 0.08 |
| capture stage dry/propellant | 0.1 |
| 400-to-handoff stage dry/propellant | 0.08 |
| explicit tether-orbit capture dv (m/s; none uses network insertion) | not capped |
| lunar tether tip speed (km/s) | 1.89263 |
| spin-recovery efficiency | 0.8 |
| planning payback target (y) | 3 |
| 400-km TLI / lunar-capture dv | 3,082.1 / 491.8 m/s |
| Earth tether hub / reset | 500 t / 30 days |
| Oxygen depot dry-mass proxy | 500 t |
| Mature lunar export capacity | 109,500 t/y |

## Quantitative falsification checks

### Lander tank reserve

The 24.6 t reference capacity is resized when necessary, with added dry mass coupled to added capacity and the feedback iterated to closure.

| Required reserve | Sized dry t | Added dry t | Total capacity t | LOX / fuel loaded t | LOX / fuel capacity t | Pass? |
|---:|---:|---:|---:|---:|---:|:---:|
| 0.00% | 9.80 | 0.00 | 24.60 | 20.50 / 3.42 | 21.09 / 3.51 | yes |
| 2.00% | 9.80 | 0.00 | 24.60 | 20.50 / 3.42 | 21.09 / 3.51 | yes |
| 3.00% | 9.83 | 0.03 | 24.67 | 20.53 / 3.42 | 21.15 / 3.52 | yes |
| 5.00% | 10.25 | 0.45 | 25.72 | 21.00 / 3.50 | 22.05 / 3.67 | yes |
| 10.00% | 11.38 | 1.58 | 28.57 | 22.26 / 3.71 | 24.49 / 4.08 | yes |

### Lunar tether structure and dynamics

| Earth-supplied lunar tether + facility t | Lunar-tether EMLEO t/y / payback y | Both-tethers EMLEO t/y / payback y |
|---:|---:|---:|
| 71 | 1,351 / 0.98 | 774 / 1.44 |
| 161 | 1,355 / 1.26 | 776 / 1.60 |
| 251 | 1,360 / 1.54 | 779 / 1.77 |

| Specific strength MJ/kg | Safety factor | Ideal root/tip area ratio |
|---:|---:|---:|
| 0.5 | 1 | 35.95 |
| 0.5 | 2 | 1,292.17 |
| 1.0 | 1 | 6.00 |
| 1.0 | 2 | 35.95 |
| 2.0 | 1 | 2.45 |
| 2.0 | 2 | 6.00 |
| 5.0 | 1 | 1.43 |
| 5.0 | 2 | 2.05 |

Reference exchange: 16.86 t/event at 33.33 events/y.

| Exchange mismatch | Imbalance t/event | Recovery kWh/event | Recovery MWh/y |
|---:|---:|---:|---:|
| 0% | 0.000 | 0 | 0.0 |
| 1% | 0.169 | 105 | 3.5 |
| 5% | 0.843 | 524 | 17.5 |
| 10% | 1.686 | 1,048 | 34.9 |

### Earth-tether cadence and recharge

| Reset | Maximum events/y | Maximum 50 t-event throughput | 500 / 1,000 / 5,000 t/y |
|---:|---:|---:|:---:|
| 10 d | 35.00 | 1,750 t/y | pass / pass / FAIL |
| 30 d | 11.67 | 583 t/y | pass / FAIL / FAIL |
| 60 d | 5.83 | 292 t/y | FAIL / FAIL / FAIL |

The combined-tether reference requires 712 t/y lunar launch mass: 0.65% of mature export.

### Transfer-stage dry-mass sensitivity

| TLI dry/propellant | Capture dry/propellant | Baseline EMLEO t/y | Both-tethers EMLEO t/y | Both-tether payback y |
|---:|---:|---:|---:|---:|
| 0.00 | 0.00 | 1,988 | 767 | 1.78 |
| 0.08 | 0.10 | 2,188 | 776 | 1.60 |
| 0.12 | 0.15 | 2,303 | 781 | 1.52 |

### Secondary Earth-ascent sensitivity — not the trade metric

| Effective ascent case | dv m/s | Isp s | Baseline modeled Earth wet t/y | Both-tethers modeled Earth wet t/y |
|---|---:|---:|---:|---:|
| lower effective dv | 9,000 | 360 | 28,008 | 9,933 |
| reference | 9,400 | 360 | 31,368 | 11,124 |
| higher effective dv | 9,700 | 360 | 34,150 | 12,111 |
| lower effective Isp | 9,400 | 330 | 39,958 | 14,171 |
| higher effective Isp | 9,400 | 380 | 27,266 | 9,670 |

## Audit rules

- For every row, `Earth dry + Earth oxidizer + Earth fuel = total EMLEO`.
- Lunar LOX at Earth orbit must have a matching shuttle-delivery row; it is never a free boundary input.
- Earth fuel is never replaced by lunar fuel in this model. A future water-derived LOX/LH2 mode must be a separate provenance state.
- Depot LOX receipts, transfer loss, shuttle return oxidizer, and net delivered LOX must close exactly.
- Circulating shuttle/lander dry mass is charged initially and through replacement, not once per trip.
- Counterflow and recharge are checked against lunar handling/export capacity, not charged as Earth mass.
- Earth-ascent wet mass may inform launch-system studies but cannot change the EMLEO architecture ranking.

Reference anchors: [NASA-CR-192029 landers](https://ntrs.nasa.gov/api/citations/19930008974/downloads/19930008974.pdf?attachment=true), [Robertson et al. reusable-lander mass breakdown](https://ntrs.nasa.gov/api/citations/20210024335/downloads/scitech_robertson2022dyreqt.pdf), [Hoyt's NIAC Cislunar Tether Transport System](https://www.niac.usra.edu/files/studies/final_report/7Hoyt.pdf), and [NASA MXER study](https://ntrs.nasa.gov/api/citations/20060004772/downloads/20060004772.pdf).
