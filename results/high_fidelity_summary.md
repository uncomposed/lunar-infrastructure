# High-fidelity lunar orbit validation

## Outcome

The 95- and 144-cycle low-perilune families remain viable **maintained orbit
proposals**, but none of the constructed states is a full-state periodic orbit.
Lunar mascons and Earth/Sun perturbations materially change perilune altitude
and state closure, while KAT ground-track access remains abundant.

The best tested perilune-safety policy is event-triggered: when the two-body
osculating perilune predicted at apolune falls below 100 km, apply the minimum
prograde tangential burn needed to target 125 km. Burns are capped at 10 m/s.

## Truth-model boundary

| Layer | Implemented model |
|---|---|
| Lunar gravity | GRGM1200B, selectable degree/order; degree 50 for production |
| Third bodies | Earth and Sun differential gravity from DE440s |
| Lunar orientation | DE440 `MOON_PA` and `MOON_ME` frames via NAIF SPICE |
| Epoch | 2039-01-01 00:00:00 TDB |
| Seed construction | Scalar catalog elements reoriented to put KAT at initial perilune |
| Correction | Initial-velocity single shooting for KAT position return after one lunar rotation |
| Access events | Every local minimum of KAT surface distance, refined from the ephemeris |
| Maintenance | Minimum tangential apolune burns protecting a perilune threshold |

The seed is initially oriented so that KAT lies beneath perilune, but the
maintenance controller protects **perilune altitude only**. It does not hold
the longitude of perilune over KAT, maintain the node, or restore the repeat
ground-track phase.

The published catalog rows lack the papers' Cartesian states. Their reoriented
states are propagation controls, not reproductions or refutations of the
published trajectories.

## One-month perilune boundary

| Candidate | Nominal perilune | Actual minimum | Corrected KAT return miss | Result |
|---|---:|---:|---:|---|
| 95-cycle | 75 km | 29.0 km | 65.6 km | Maintenance required; inadequate initial margin |
| 95-cycle | 100 km | 54.5 km | 65.8 km | Maintenance required |
| 95-cycle | 150 km | 105.6 km | 66.2 km | Clears one-month safety gate |
| 95-cycle | 250 km | 207.3 km | 67.1 km | Clears one-month safety gate |
| 144-cycle | 75 km | 55.7 km | 88.6 km | Maintenance required |
| 144-cycle | 100 km | 80.9 km | 88.9 km | Clears one-month safety gate narrowly |
| 144-cycle | 150 km | 131.5 km | 89.5 km | Clears one-month safety gate |
| 144-cycle | 250 km | 232.5 km | 327.8 km | Correction budget misses 250 km corridor |

The correction impulses are small (0.08–0.49 m/s), but that does not imply
full periodicity. The one-month position target is deliberately weaker than a
six-state periodic-orbit solve.

## Six-month uncontrolled propagation

| Candidate | Actual minimum perilune | KAT access events | Months with access | End position / velocity mismatch |
|---|---:|---:|---:|---:|
| 95-cycle, 150 km | 43.9 km | 158 | 6/6 | 719 km / 1,012 m/s |
| 95-cycle, 250 km | 140.3 km | 157 | 6/6 | 611 km / 852 m/s |
| 144-cycle, 100 km | 53.6 km | 225 | 6/6 | 565 km / 904 m/s |
| 144-cycle, 150 km | 106.4 km | 224 | 6/6 | 495 km / 778 m/s |

These access events are ground-track closest approaches at any orbital
altitude. They are not automatically compatible with mass-driver injection,
packet apolune geometry, or hub/staging-node rendezvous.

## Twelve-lunar-month perilune maintenance

Policy: trigger below 100 km and target 125 km at apolune.

| Candidate | Burns | Total Δv | Equivalent Δv/year | Actual minimum | Annual propellant at 230 / 450 / 2,000 s Isp |
|---|---:|---:|---:|---:|---:|
| 95-cycle, 150 km | 3 | 9.33 m/s | 10.39 m/s/year | 97.0 km | 0.460% / 0.235% / 0.053% |
| 95-cycle, 250 km | 0 | 0 | 0 | 139.3 km | 0 / 0 / 0 |
| 144-cycle, 100 km | 2 | 7.67 m/s | 8.54 m/s/year | 99.3 km | 0.378% / 0.193% / 0.044% |
| 144-cycle, 150 km | 0 | 0 | 0 | 104.9 km | 0 / 0 / 0 |

The lower 75→100 km policy was falsified: the actual full-potential minima
were 72.1 km for 95/150 and 74.1 km for 144/100. The selected policy preserves
margin while keeping each burn below 3.90 m/s.

Maintenance demand was front-loaded. Doubling the six-month cost would have
overestimated the annual requirement, which is why the full-year propagation
was required.

## Architecture trade after maintenance

| Candidate | Packet P95 Δv | Packet P95 propellant | P95 wait | TLI Δv | Simplified tether | Perilune maintenance |
|---|---:|---:|---:|---:|---:|---:|
| 95/150 | 18.4 m/s | 0.81% | 20.7 d | 405 m/s | 122 km | 10.4 m/s/year |
| 95/250 | 30.2 m/s | 1.33% | 8.6 d | 417 m/s | 222 km | None in 12 months |
| 144/100 | 15.7 m/s | 0.69% | 30.0 d | 492 m/s | 73 km | 8.5 m/s/year |
| 144/150 | 23.2 m/s | 1.02% | 10.3 d | 499 m/s | 122 km | None in 12 months |

Lunar-supplied stationkeeping propellant makes the lower-perilune cases
attractive, but the higher-perilune alternatives reduce rendezvous latency and
in-flight packet inventory. The two current architectural leaders are:

1. **144/100** for minimum packet propellant and shortest tether, accepting
   long packet waits and about 8.5 m/s/year of perilune maintenance.
2. **95/150** for lower TLI interface cost and moderate waits, accepting about
   10.4 m/s/year of perilune maintenance.

The 144/150 and 95/250 cases remain valuable no-perilune-maintenance controls,
not dominated eliminations, because they trade more packet Δv and tether
length for shorter rendezvous waits.

## Audit and falsification record

- Degree 50 versus degree 100 differed by less than 0.104 km in final position
  and 0.039 m/s in final velocity over the three-day generated-family checks.
- The original pericenter-only access extractor was rejected after it
  contradicted the propagated monthly state. Access now searches every local
  minimum of KAT surface distance.
- A fixed monthly full-state targeting controller was rejected after it
  saturated at 50 m/s per burn and increased the three-month miss above
  7,000 km.
- The 75→100 km minimum-propellant perilune policy was rejected because actual
  propagated clearance fell below the 75 km hard floor.
- No candidate is called periodic: every promoted state fails the 10 m/s
  full-state velocity-repeat gate.

## Next model interface

The next required module is mass-driver packet targeting against the saved
orbital hub/staging-node ephemeris. For every power-available launch time it
must solve the fixed-rail launch geometry, packet speed, two cleanup burns,
encounter time, and hub-relative rendezvous state while enforcing
terrain/perilune clearance. Packets rendezvous with the hub/staging orbit; they
do **not** match or catch the rotating tether tip. This module will separate
generic ground-track access from actual mass-driver-to-hub delivery windows.

The lunar tether is a separate surface-logistics interface: its tip lowers
reusable/fragile hardware to the surface and lifts return hardware or lunar
mass to the hub. Only after both the hub-rendezvous states and the surface-tip
exchange states exist should the six-degree-of-freedom tether momentum, spin
recovery, and reverse-logistics modules be optimized.

## Data sources

- [NASA GSFC GRGM1200 gravity products](https://pgda.gsfc.nasa.gov/products/50)
- [NAIF generic kernels](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/)
- [SHTOOLS Python gravity-field interface](https://shtools.github.io/SHTOOLS/using-with-python.html)
