# Depot-fed cislunar logistics architecture trade

## Outcome

The reusable baseline now has **no Earth momentum-exchange tether**. Empty shuttles receive
TLI and lunar-insertion propellant from Earth depots; loaded shuttles receive lunar-departure
propellant from a lunar depot. Tank capacity is the larger depot load, not their sum.

The original GitHub architecture specifies receiver/parking orbits, 2.33–3.0 km/s ejection,
and 3–4 km/s onboard delta-v, but **does not specify packet mass or annual throughput**.
The one-tonne packet and direct-case cadence are explicit comparison assumptions.

Feasible reusable throughput: 7,766–877,552 t/y.
Feasible direct-surrogate throughput: 48,690–100,070 t/y.

## Common scenario

- Packet / track: 1.0 t / 10.0 km
- Peak-power gate: 1,000 MW
- Lunar power / duty: 300 MW / 60%
- Surface production: 1,000,000 t/y
- Reusable packet-module life: 100 flights
- Lunar-tether ISRU ballast: 500 t
- Earth depot proxies: 2 × 500 t
- Direct cadence assumption: 1,550 one-tonne shots/day for 350 days/y

## Run accounting

- Evaluated 333; feasible 327; rejected 6; Pareto 34
- Rejections: {'mass-driver peak electrical power exceeds limit': 6}

## Representative system metrics

| Selection | Architecture | Primary t/y | Lunar prop t/y | Earth prop t/y | Earth-origin permanent t | Orbital inventory P50 t | P95 latency d | Bottleneck |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Direct Min Propellant | direct_mdr | 100,070 | 399,030 | 0 | 1,000 | 11,404 | 9.4 | MDR_launch_cadence |
| Network Max Throughput | reusable_network | 877,552 | 122,448 | 78,420 | 6,701 | 38,885 | 31.7 | surface_production |
| Network Min Energy | reusable_network | 860,258 | 139,742 | 79,757 | 6,563 | 54,009 | 41.0 | surface_production |
| Network Min Infrastructure | reusable_network | 18,250 | 2,965 | 1,692 | 1,696 | 3,192 | 41.0 | shuttle_fleet |
| Network Constrained Compromise | reusable_network | 109,500 | 17,788 | 10,152 | 2,096 | 8,572 | 41.0 | shuttle_fleet |

## Mass-driver and packet ledger

| Selection | Packet t | Track km | Muzzle km/s | Peak MW | GJ/shot | Shots/y | Prop kg | Reusable kg | Casing+payload kg | Reusable returns t/y | Reusable inventory P50 t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct Min Propellant | 1.00 | 10.0 | 2.330 | 791 | 3.393 | 542,500 | 735.5 | 0.0 | 264.5 | 0 | 0 |
| Network Max Throughput | 1.00 | 10.0 | 2.114 | 590 | 2.793 | 1,062,247 | 8.1 | 50.0 | 941.9 | 53,112 | 1,861 |
| Network Min Energy | 1.00 | 10.0 | 2.024 | 518 | 2.561 | 1,062,058 | 6.9 | 50.0 | 943.1 | 53,103 | 2,624 |
| Network Min Infrastructure | 1.00 | 10.0 | 2.024 | 518 | 2.561 | 22,532 | 6.9 | 50.0 | 943.1 | 1,127 | 56 |
| Network Constrained Compromise | 1.00 | 10.0 | 2.024 | 518 | 2.561 | 135,187 | 6.9 | 50.0 | 943.1 | 6,759 | 334 |

## Shuttle burn and tether-buffer ledger

| Selection | Shuttle dry/payload t | Earth TLI prop t | Lunar insertion prop t | Loaded lunar departure prop t | Tank t | Tank driver | ISRU ballast t | Reference kick m/s |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| Network Max Throughput | 400/5,000 | 408.3 | 38.5 | 535.4 | 535.4 | lunar_departure_loaded | 500 | 34.85 |
| Network Min Energy | 400/5,000 | 416.4 | 47.2 | 656.1 | 656.1 | lunar_departure_loaded | 500 | 36.72 |
| Network Min Infrastructure | 40/500 | 41.6 | 4.7 | 65.6 | 65.6 | lunar_departure_loaded | 500 | 4.23 |
| Network Constrained Compromise | 40/500 | 41.6 | 4.7 | 65.6 | 65.6 | lunar_departure_loaded | 500 | 4.23 |

## Earth-sourced versus lunar-derived mass

| Stock or annual flow | Earth-sourced t | Lunar-derived t |
|---|---:|---:|
| Initial architecture at P50 packet inventory | 22,430 | 500 |
| Permanent orbital infrastructure | 2,096 | 500 |
| Surface industrial seed | 20,000 | — |
| Annual lunar-surface material consumption | 1,207 | 127,288 |
| Annual propellant by source location | 10,152 | 17,788 |
| Packet-module circulation (not consumption) | 6,759 | — |

Earth-sourced surface seed includes the mass driver, power system, mining/refining plant, and surface support equipment. Lunar material includes packet propellant, packet casing/payload, shuttle propellant supplied at the lunar depot, and ballast. Annual Earth resupply is packet-module replacement, TPS replacement, and distribution hardware; it is not counted as lunar production.

## Bootstrap sequence

Imports are useful Earth-sourced architecture hardware, excluding launch vehicles, transfer stages, landers, and descent propellant. Early-phase low/reference/high values are planning envelopes; the seed-tether bracket is not a structural estimate.

| Phase | Years | Earth imports low/ref/high t | Lunar-orbit export capacity t/y | Ballast t | Power MW | Mining t/y | Driver capacity | Packet modules returned t/y | Tether role |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Survey + interface tests | 0–1.5 | 3 / 8 / 20 | 0 | 0 | 0.05 | 0 | 0% | 0 | No tether; test sites and the surface capture interface only |
| Seed tether deployment | 1.5–2.5 | 71 / 161 / 251 | 0 | 0 | 0.05 | 0 | 0% | 0 | Deploy and characterize the orbital tether without delivering industrial equipment |
| Tether commissioning | 2.5–3 | 1 / 5 / 20 | 100 | 25 | 0.1 | 0 | 0% | 0 | Exchange small inert/test masses; lower a test article and lift locally gathered raw regolith or a counterweight |
| Pilot industry through tether | 3–5 | 50 / 200 / 750 | 5,000 | 150 | 5 | 10,000 | 0% | 0 | Lower pilot industrial hardware; lift raw regolith/ballast and early products to balance exchanges |
| Industrial expansion + mass driver | 5–9 | 19,615 / 20,255 / 20,495 | 20,000 | 500 | 300 | 1,000,000 | 20% | 1,352 | Deposit construction equipment and export ballast/products while commissioning mass-driver-to-hub rendezvous |
| Packet logistics ramp | 9–11 | 1,814 / 1,814 / 1,814 | 109,500 | 500 | 300 | 1,000,000 | 100% | 6,759 | Return reusable packet GNC/OMS modules to the lunar surface as the primary role |

## Typed interface ledger

| Layer | Accounted | Still open |
|---|---|---|
| Resources | lunar/Earth propellant, surface feed, electrical energy | mining and propellant-plant mass/power |
| Permanent assets | node, shuttles, depot and tether proxies; ISRU ballast tagged | depot sizing, spares, shielding, tether taper |
| Circulating assets | packet WIP and reusable-module inventory at P50/P95 | return routing, failure and inspection |
| Shuttle execution | empty TLI, empty lunar insertion, loaded lunar departure | finite burns, boiloff, reserves, aerothermal path |
| Lunar tether | exchange kick with ISRU ballast | signed orbital/spin momentum cycle and catch covariance |
| Verification | mass closure, peak-power gate, Pareto and sensitivity tests | fixed-rail targeting and discrete-event reliability |

## Findings and stopping rules

1. Hub ballast reduces the immediate center-of-mass orbital kick. It does not add spin inertia at the hub, restore spin energy, or erase cumulative momentum restoration.
2. One-tonne shots turn the launcher into a hundreds-of-megawatts peak-power problem. Packet mass, track length, and muzzle speed remain exposed for falsification.
3. The recoverable 5% GNC/OMS module saves lunar material only if its return loop closes; both WIP and replacement mass are reported.
4. Removing the Earth tether trades away tether/recharge mass for terrestrial depot propellant and depot hardware. Boiloff and Earth launch cost remain open.
5. Reject a case if mass closure fails, peak power exceeds the gate, a depot load exceeds tank capacity, numerical packet targeting misses the hub rendezvous envelope, or a signed tether cycle accumulates unrecoverable momentum.

## Audit notes

- `network_architectures.csv` exposes packet, driver, burn, tether, and inventory fields.
- `network_sensitivity.csv` varies packet mass, track/power, module life, ballast, production, power, cadence, and TPS loss.
- Orbital inventory includes permanent assets plus gross packets in flight; it is not mislabeled as dry infrastructure.
- Earth-origin permanent mass excludes lunar ISRU ballast but includes two depot proxies.
- The prior error caught here was treating a 100 t local cadence surrogate as a GitHub packet-size claim.
- The corrected bootstrap also removes the prior top-down precursor formula that assigned 15% of the mature mining plant, 10% of mature power, and 25% of support hardware before the tether existed.
