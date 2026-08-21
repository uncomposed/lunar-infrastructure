# Lunar transport architecture trade screen

This repository contains an auditable, layered model for screening lunar
orbital-terminal architectures. It now contains both the original analytic
trade screen and a numerical orbit-validation layer using GRAIL gravity,
DE440 ephemerides, and DE440 lunar orientation.

It also contains an end-to-end cislunar logistics cycle model. That layer keeps
three physical flows separate—bulk customer cargo, fragile/reusable lunar
hardware, and dedicated Earth-tether recharge cargo—and compares the reusable
network against the original direct mass-driver-rocket architecture on a common
lunar power and production basis.

The model answers the questions that can be answered without a high-fidelity
propagator:

- How much mass-driver velocity and energy does a packet need?
- Across continuous launch phases, what two-burn phasing Δv and wait time are
  required for an apolune rendezvous?
- What ideal propellant fraction follows from that cleanup burn?
- How does increasing apolune change an illustrative TLI capture/departure
  burn?
- How many near-track site crossings are geometrically available?
- Can a simplified downward, retrograde tether-tip release reduce the return
  capsule's ideal terminal speed to 300 m/s?

The numerical layer does not yet prove full-state periodicity. It constructs a
new KAT-phased state from each catalog entry's scalar elements, single-shoots
the initial velocity for one-month position return, and then independently
propagates the result. Published element rows are controls, not reproductions
of the papers' Cartesian states.

## Run

```bash
python3 scripts/run_trade.py
python3 scripts/run_network_trade.py
python3 -m unittest discover -s tests -v

# Scientific runtime, kernels, and GRGM1200B are downloaded on first use.
PYTHONNOUSERSITE=1 uv run python scripts/run_high_fidelity.py
PYTHONNOUSERSITE=1 uv run python scripts/run_perilune_maintenance.py
```

Generated results are written to `results/`:

- `all_candidates.csv` — every evaluated case
- `pareto_candidates.csv` — nondominated feasible cases
- `packet_wait_sensitivity.csv` — continuous-launch phasing performance at
  1, 3, 7, 14, and 30 day maximum waits for the promoted and published cases
- `architectural_solutions.md` — representative architectural solutions
- `high_fidelity_orbits_one_month.csv` — the complete one-month promotion gate
- `high_fidelity_orbits.csv` — six-month promoted-family propagation
- `high_fidelity_site_passages.csv` — refined KAT ground-track closest approaches
- `gravity_degree_convergence_one_month.csv` — 20/50/100 convergence checks
- `perilune_maintenance_12month.csv` — selected annual safety-controller policy
- `high_fidelity_summary.md` — conclusions, audit gates, and remaining gaps
- `network_architectures.csv` — every end-to-end direct and reusable design
- `network_pareto.csv` — nondominated system-level designs
- `network_sensitivity.csv` — one-at-a-time scenario sensitivity for selected
  architectures
- `system_architecture_trade.md` — full network results, interface ledger, and
  promotion gates
- `network_run_manifest.json` — common scenario and model-limit record

## Model boundary

The optimization chain is kept modular:

1. Resource site: fixed KAT baseline at 9.378° N, 34.775° W.
2. Facility orbit: published state, maintained control, or ideal RGT seed.
3. Packet injection: tangential surface launch, phasing-orbit insertion at the
   first apolune, and facility-orbit match at a later apolune conjunction.
4. Tether return: downward tip and retrograde release at facility perilune.
5. TLI interface: impulsive capture/departure at perilune for a swept lunar
   hyperbolic-excess speed.

Every assumption used by the screen is in `lunar_trade/config.py`.

## End-to-end network boundary

`lunar_trade/network.py` composes the existing lunar-orbit interface with the
rest of the transport architecture:

1. Bulk mass: surface mass driver → lunar staging → loaded reusable shuttle →
   atmospheric braking → Earth orbital distribution.
2. Reusable/fragile hardware: lunar surface ↔ lunar momentum-exchange tether ↔
   lunar staging.
3. Momentum balancing: dedicated lunar export packets → Earth-tether catch →
   empty-shuttle throw → lunar return and capture.

The model closes mass and sizes Earth-tether recharge cargo against independent
energy and angular-momentum equations. It includes fleet cadence, aerobraking
turnaround, stationkeeping propellant, driver power, surface production, packet
packaging, shuttle propellant, TPS replacement, and explicit infrastructure
mass proxies.

This is an accounting and architecture-search layer, not a trajectory proof.
It deliberately leaves fixed-rail numerical packet targeting, aerothermal
simulation, six-degree-of-freedom tether dynamics, tether structural taper,
and failure/disposal simulation as promotion gates. All system-level scenario
assumptions are typed in `lunar_trade/network_models.py`.

## Numerical orbit-validation layer

`lunar_trade/high_fidelity.py` keeps the numerical interfaces separate from
the analytic screen:

1. GRGM1200B gravity is evaluated in `MOON_PA` at a selectable degree/order.
2. Earth and Sun differential gravity use DE440s.
3. DE440 lunar orientation transforms between J2000, `MOON_PA`, and `MOON_ME`.
4. A bounded single-shoot corrector targets KAT position return after one
   sidereal lunar rotation.
5. Every local minimum of KAT surface distance is found and refined; these are
   ground-track access events, not solved packet pickup events.
6. An event-triggered controller monitors osculating perilune and applies the
   minimum prograde tangential burn at apolune needed to restore a target.

The force model currently omits terrain, solar radiation pressure, relativity,
spacecraft area/mass, and tether forces. The stationkeeping controller protects
perilune only; apsidal phase and full-state repeat maintenance remain separate
optimization channels.
