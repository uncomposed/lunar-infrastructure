# Lunar transport architecture trade screen

An open, auditable model for comparing lunar logistics architectures on a
common boundary: **Earth-origin mass delivered to a 400 km circular, 28.5°
LEO** (EMLEO).

> **Status: exploratory v0.1 trade study—not a trajectory, structural, or
> flight-safety proof.** The model closes mass provenance, idealized chemical
> stages, cadence, lunar-oxygen delivery, and selected lunar-orbit propagation.
> Fixed-rail packet-to-hub targeting, six-degree-of-freedom tether dynamics,
> aerocapture, and several bottom-up hardware designs remain open gates.

## Reference result

At 500 t/year of useful equipment delivered toward the Moon, the current
reference assumptions produce:

| Architecture | Recurring EMLEO | Saved vs all-Earth expendable | Conditional payback |
|---|---:|---:|---:|
| All-Earth expendable lander | 2,188 t/y | — | — |
| Reusable lander + lunar LOX in lunar orbit | 1,581 t/y | 607 t/y | 1.53 y |
| Lunar tether + lunar LOX in lunar orbit | 1,197 t/y | 991 t/y | 0.99 y |
| Earth + lunar tethers + lunar-orbit LOX | 688 t/y | 1,500 t/y | 1.47 y |
| Both tethers + shuttle-delivered lunar LOX at LEO | 644 t/y | 1,544 t/y | 1.78 y |

These are **conditional architecture-screen results**. Tether, depot, oxygen
plant, shuttle, replacement, and efficiency assumptions remain exposed in the
[lifecycle report](results/lifecycle_architecture_trade.md) and its CSVs.
Hydrogen remains Earth-derived in every LOX-only row.

## Architecture interfaces

The model keeps three operations distinct:

1. **Mass-driver packet delivery:** a surface packet enters a bound phasing
   trajectory, performs two modeled cleanup burns, and rendezvouses with the
   lunar orbital hub/staging node. It does not catch or match the rotating
   tether tip.
2. **Lunar tether surface logistics:** the rotating tip lowers reusable or
   fragile hardware from the hub to the surface and lifts return hardware,
   oxygen, products, or raw lunar ballast back toward the hub.
3. **Earth-tether recharge:** lunar-launched donor mass is caught by the Earth
   tether to restore the momentum used to throw an Earth-orbit shuttle or
   cargo stack.

The 161 t lunar-tether reference is an Earth-supplied tether-plus-central-
facility scaling from Hoyt's first-order Lunavator. Lunar ISRU supplies the
counterbalance/ballast and is tracked separately. See [SOURCES.md](SOURCES.md).

## What is modeled

- Equivalent Earth-origin mass to reference LEO, separated into dry hardware,
  oxidizer, and fuel.
- Recursive TLI and lunar-capture stage mass, including stage dry-mass
  feedback.
- Expendable and reusable landers, including ascent, replacement, orbital-LOX
  self-supply, a 5% tank reserve, and dry-mass-coupled tank resizing.
- Lunar-oxygen production and shuttle delivery to LEO/GTO depot interfaces.
- Lunar- and Earth-tether mass/cadence/replacement proxies, counterflow,
  energy, and angular-momentum ledgers.
- Mass-driver packet power, phasing Δv, wait time, reusable-module inventory,
  and lunar production flows.
- GRGM1200B lunar gravity, DE440 Earth/Sun perturbations, and DE440 lunar
  orientation for selected lunar-orbit families.
- Event-triggered **perilune-altitude** maintenance for twelve lunar months.
- State-based lunar-tether capture/release screening with full nadir-tip
  position and velocity, two-direction Lambert terminal transfers, and a
  four-lunar-month correctionless passive terrain-clearance gate. Deployed,
  retrieval-abort, severed, and retracted-safe-haven evidence are typed as
  separate gates; absent abort/severance evidence cannot silently pass.
- A six-state Moon-fixed periodic initial-condition corrector and two-impulse
  full-state return controller. Current KAT-perilune seeds fail the periodic
  velocity-closure gate, so their controller costs remain diagnostics rather
  than stationkeeping budgets.
- Published Russell-Lara Table 2 rotating Cartesian states, converted with a
  full SPICE state transform and tested separately from reconstructed scalar-
  element seeds. The low-altitude 328-cycle Orbit C is the current continuation
  baseline after a four-month GRGM1200B/DE440 safety and access run.
- Fixed-body-frame mass-driver rail phase scans with ballistic coast, one
  correction burn, and terminal velocity match to a numerical hub ephemeris.
  Best-shot, P50/P95, capped-window count, and maximum window gap are reported
  separately.
- Separate ideal lunar capture/departure burns at 0.6/0.8/1.0 km/s
  Moon-relative transfer excess speed, with combined trajectory proxies kept
  distinct from vehicle/mass optimization.

## What is not yet closed

- Full-force multiple-shooting packet rendezvous, finite burns, navigation
  dispersions, and missed-shot terrain footprints. Current packet arcs use
  point-mass lunar gravity against a high-fidelity hub ephemeris.
- A converged full-state periodic orbit passing the KAT corridor. Ascending /
  descending, true-anomaly, inclination, epoch-phase, and sparse multiple-
  shooting screens falsify the tested 73/95-cycle KAT-perilune branches. The
  published 328-cycle Orbit C survives the four-month safety/access screen but
  still requires variational continuation into the GRGM1200B/DE440 model and
  a solved stationkeeping budget.
- Six-degree-of-freedom tether deployment, tip capture/release, libration,
  flexible loads, spin recovery, taper, survivability, and failure disposal.
  The implemented tip-access screen is rigid, impulsive, and spherical-Moon
  for the short terminal arcs; it is not a capture-load or landing proof.
- A 400 km, 28.5° Earth-tether trajectory and its precession/control budget.
- Aerocapture trajectory, thermal protection, depot tankage, boiloff, and
  finite-burn/reserve design.
- Cost, schedule, reliability, spares, and learning curves.

The legacy maintenance controller protects perilune **altitude only**. The new
full-state controller also targets node, apsidal orientation, and ground-track
phase, but none of the tested seeds passes its prerequisite periodic-injection
gate. Tether access events and packet launch windows remain distinct.

## Reproduce the reference results

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
make sync
make test
make reproduce-fast
```

The fast run regenerates the analytic orbit screen, network trade, lifecycle
trade, CSVs, and manifests. To download the pinned SPICE kernels and rerun the
scientific propagation:

```bash
make reproduce-orbits
```

SPICE kernel filenames and SHA-256 checksums are pinned and verified before
use. New run manifests record the command, Python/platform identity, Git
commit and dirty state, source-tree hash, lockfile hash, assumptions, and
external-data checksums. GitHub Actions runs all tests and the fast reference
models on every push and pull request.

## Start with these artifacts

- [Lifecycle architecture trade](results/lifecycle_architecture_trade.md):
  EMLEO comparison, equations, assumptions, reserves, sensitivities, and audit
  rules.
- [High-fidelity orbit summary](results/high_fidelity_summary.md): force model,
  ground-track access, perilune maintenance, falsification record, and the next
  trajectory interface.
- [Lunar tether access rework](results/tether_access_trade.md): literature
  basis, capture/release search, four-month passive-clearance results, Pareto
  candidates, and explicit stopping gates.
- [Coupled lunar-tether operations trade](results/coupled_operations_trade.md):
  retracted-safe-haven clearance, full-state closure, lunar interface burns,
  fixed-rail packet-window costs, and failed/unverified promotion gates.
- [Literature-grounded RGT family search](results/rgt_family_search.md):
  published Cartesian-state reproduction, Orbit B/C falsification comparison,
  four-month Orbit C tether windows, direct lunar-interface Δv, packet screen,
  and the next continuation solver.
- [Single-site joint optimization specification](results/single_site_orbit_optimization_spec.md):
  one fixed 11 km mass-driver site, complete design variables and hard gates,
  propellant/energy accounting, Pareto axes, and a proposed 100-point
  down-selection score.
- [Near-side mass-driver literature review](results/nearside_mass_driver_literature_review.md):
  literature-derived east-nearside and mare-site starting set, transferability
  limits, terrain/communications gates, and the recommended first computation.
- [Ground-track drift experiment](results/groundtrack_drift_experiment.md):
  Orbit C near-repeat displacement, access-radius sensitivity, packet
  plane-change rule of thumb, and provisional green/yellow/red drift gates.
- [System architecture trade](results/system_architecture_trade.md): packets,
  shuttles, depots, bootstrap sequence, mass provenance, and network Pareto
  results.
- [Coarse orbit solutions](results/architectural_solutions.md): analytic search
  and published orbit anchors.

Machine-readable reference outputs and manifests are in `results/`.

## Repository layout

- `lunar_trade/` — model code and typed ledgers.
- `scripts/` — reproducible reference-run entry points.
- `tests/` — physics, closure, provenance, cadence, and regression tests.
- `results/` — selected reference outputs rather than temporary render frames.
- `visuals/` — source visuals and rendering code.
- `SOURCES.md` — literature, planetary data, and planning-proxy provenance.

## Audit rules

- Earth dry hardware + Earth oxidizer + Earth fuel must equal total EMLEO.
- Lunar LOX at Earth orbit requires a matching delivery flow.
- No LOX-only case may silently replace Earth-derived hydrogen.
- Circulating reusable hardware is charged initially and through replacement.
- Lunar ballast is capacity demand, not Earth mass.
- A row that fails tank, cadence, oxygen, counterflow, or recharge closure may
  not be promoted by its conditional payback.
- Ground-track access may not be labeled a packet-to-hub rendezvous until the
  fixed-rail targeting problem is solved.

## Citation and license

Please cite the repository using [CITATION.cff](CITATION.cff) and cite the
underlying literature listed in [SOURCES.md](SOURCES.md). Code and repository
documentation are released under the [MIT License](LICENSE). External papers,
NASA/JPL data, and generated dependencies retain their respective terms.
