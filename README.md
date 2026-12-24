# Cislunar Momentum Loop

## Lunar transport architecture trade screen

An open, auditable model of a lunar logistics network that combines a surface
mass driver, momentum-exchange tethers, reusable cargo shuttles, lunar oxygen,
and Earth aerocapture. The comparison boundary is **Earth-origin mass delivered
to a 400 km circular, 28.5° LEO** (EMLEO), counted across both buildout and
sustainment.

![Animated cislunar logistics cycle](results/cislunar_state_cycle.gif)

*One representative operating cycle. Motion, distances, rates, and body sizes
are compressed for legibility; this animation explains the mass-and-momentum
ledger, not a solved trajectory.*

## The idea in one loop

Launching propellant and disposable flight hardware from the Moon consumes the
same driver energy and throughput as launching useful product. This architecture
therefore asks whether a mostly reusable transport loop can spend electrical
energy, momentum exchange, lunar reaction mass, and atmospheric braking in the
places where conventional systems would repeatedly spend Earth-launched
propellant and hardware.

1. A lunar mass driver launches compact cargo packets toward an orbital
   collection node; small propulsion handles targeting and cleanup.
2. A rotating lunar tether exchanges inbound equipment and returned flight
   hardware for outbound lunar mass. It transfers momentum—it does not create
   energy—and must close its balance, reboost, and failure ledgers.
3. A reusable shuttle aggregates cargo for the Earth leg. The loaded return can
   use aerocapture if its trajectory, thermal protection, and turnaround close.
4. Near Earth, the cargo is distributed to useful orbits. An optional Earth
   tether can throw the empty shuttle Moonward again.
5. Lunar-launched donor mass recharges the Earth tether, while hardware and
   counterflows return to their starting states for the next cycle.

The generalized, implementation-independent idea is maintained separately as
[Cislunar Momentum Loop state `4e5ca49`](https://github.com/uncomposed/cislunar-momentum-loop/tree/4e5ca49f51655c1d52152b44bad42b6079d82338).
Under the [Idea Rendering Attestation Protocol](https://github.com/uncomposed/irap-protocol),
this trade study is a rendering of that exact idea state—not the canonical idea
itself. [`IRAP_RENDERING_ARTIFACT.json`](IRAP_RENDERING_ARTIFACT.json) binds the
rendering to source commit `7c4fe6b` and selected entry-point digests; the
[rendering declaration](https://github.com/uncomposed/cislunar-momentum-loop/blob/1868f28e08c7c5f55e29f1a606306ab99acca0a3/renderings/lunar-infrastructure-v0.1.yaml)
records the relationship independently.

> **Evidence boundary: exploratory v0.1 trade study—not a trajectory,
> structural, aerothermal, cost, or flight-safety proof.** The model closes mass
> provenance, idealized chemical stages, cadence, lunar-oxygen delivery, and
> selected lunar-orbit propagation. Fixed-rail packet-to-hub targeting,
> six-degree-of-freedom tip capture, aerocapture, and several bottom-up hardware
> designs remain open gates.

## Reference result

At 500 t/year of useful equipment delivered toward the Moon, the current
reference assumptions produce:

| Architecture | Recurring EMLEO | Saved vs all-Earth expendable | Conditional payback |
|---|---:|---:|---:|
| All-Earth expendable lander | 2,188 t/y | — | — |
| Reusable lander + lunar LOX in lunar orbit | 1,581 t/y | 607 t/y | 1.53 y |
| Lunar tether + lunar LOX in lunar orbit | 1,355 t/y | 833 t/y | 1.26 y |
| Earth + lunar tethers + lunar-orbit LOX | 776 t/y | 1,412 t/y | 1.60 y |
| Both tethers + shuttle-delivered lunar LOX at LEO | 674 t/y | 1,514 t/y | 1.85 y |

These are **conditional architecture-screen results**. Tether, depot, oxygen
plant, shuttle, replacement, and efficiency assumptions remain exposed in the
[lifecycle report](results/lifecycle_architecture_trade.md) and its CSVs.
Hydrogen remains Earth-derived in every LOX-only row. Lunar-tether rows now
pay the ordinary lunar-insertion burn unless a candidate orbit supplies an
explicit solved capture requirement; tether presence alone receives no
capture credit.

## Architecture interfaces

The model keeps five operations distinct:

1. **Mass-driver packet delivery:** a surface packet enters a bound phasing
   trajectory, performs two modeled cleanup burns, and rendezvouses with the
   lunar orbital hub/depot at modest terminal acceleration. It does not catch
   or match the rotating tether tip.
2. **Lunar tether downflow:** reusable packet modules, equipment, or other
   hardware move from the hub toward the rotating endpoint for delivery toward
   the surface.
3. **Lunar tether upflow:** a reusable surface hopper brings LOX, products, or
   raw lunar ballast to the endpoint and must match the moving tip state before
   taking approximately 6 g of endpoint load in the current short-arm example.
   Ordinary exchange uses equal upward and downward **wet** mass. The modular
   reset branch instead moves about 19.61 t of net lunar cargo to the hub per
   40 t upper capture, in two lower events at the 10 t limit; its
   high-acceleration capture and load-transfer sequence remains an open gate.
4. **Modular cislunar capture:** an upper transfer port catches an empty
   reusable shuttle or other all-up object of approximately 40 t or less and
   moves it inward for sedate hub/depot processing. A loaded approximately
   540 t shuttle is not a baseline tether event: it departs from the hub under
   its own power or through a separately traded hybrid tug/assist. The port can
   also catch or throw modular cargo, but every module consumes a queue event.
   A climbing hub and differential reel transition between unloaded catch and
   loaded carriage geometries; movable ballast remains an alternate. A dummy is
   not credited unless its release or double-load transition is certified. The
   uncrewed baseline accepts object loss after a collision-safe clean miss and
   carries no full chemical lunar-capture contingency. A new coupled
   quasi-static screen trades reel-dominant, hybrid, and ballast-dominant
   balance against one-orbit, daily, and weekly reset cadence. Under its
   declared component-mass assumptions, reel-dominant/daily is the provisional
   next-solve reference, not a selected flight design.
5. **Earth-tether recharge:** lunar-launched donor mass is caught by the Earth
   tether to restore the momentum used to throw an Earth-orbit shuttle or
   cargo stack.

The governing site is now the **near side**: one equatorial mass driver near 49
degrees west, launching to an Earth-Moon L1 compute and power hub. A lunar
tether is optional there, not part of the baseline. See
[near-side lunar industry by building type](results/l1_industry.md).

The earlier far-side tether branch is kept as comparison evidence. It uses one
far-side approximately 11 km mass driver, a DARE-like far-side-periselene orbit anchor, a nominal 45 km surface
arm, a shorter approximately 21 km cislunar-transfer arm balanced with lunar
dumb mass, limited partial safety retraction, and no crew on the tether. The 45/21 km
geometry is a two-body branch, not a structural selection. Earlier near-side
and repeat-ground-track results remain comparison branches rather than the
governing baseline.
See the [lunar tether operating concept](results/lunar_tether_operating_concept.md).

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
- State-based lunar-tether access screening with full nadir-tip
  position and velocity, two-direction Lambert terminal transfers, and a
  four-lunar-month correctionless safe-haven gate. The DARE branch uses only
  the partial reel stroke required for that clearance. Deployed, retrieval-
  abort, severed, and safe-haven evidence are typed as separate gates; absent
  abort/severance evidence cannot silently pass.
- A six-state Moon-fixed periodic initial-condition corrector and two-impulse
  full-state return controller. Current KAT-perilune seeds fail the periodic
  velocity-closure gate, so their controller costs remain diagnostics rather
  than stationkeeping budgets.
- Published Russell-Lara Table 2 rotating Cartesian states, converted with a
  full SPICE state transform and tested separately from reconstructed scalar-
  element seeds. The low-altitude 328-cycle Orbit C remains the continuation
  baseline for the earlier repeat-ground-track comparison branch after a four-
  month GRGM1200B/DE440 safety and access run; it is not the current far-side
  architecture anchor.
- Fixed-body-frame mass-driver rail phase scans with ballistic coast, one
  correction burn, and terminal velocity match to a numerical hub ephemeris.
  Best-shot, P50/P95, capped-window count, and maximum window gap are reported
  separately.
- Separate ideal lunar capture/departure burns at 0.6/0.8/1.0 km/s
  Moon-relative transfer excess speed, with combined trajectory proxies kept
  distinct from vehicle/mass optimization.
- An asymmetric DARE-port screen matching a 5 km surface interface on a 45 km
  arm and 0.0-1.2 km/s cislunar transfer excess speeds on a shorter arm, plus
  signed four-port energy/angular-momentum accounting and bound-rescue-orbit
  diagnostics.
- A reusable orbit/site/tether serviceability layer that accepts any numerical
  hub ephemeris and lunar surface location. The reference run propagates a
  constructed far-side DARE-like seed and an equal-energy near-side control for
  four lunar months, enumerates 3-D endpoint states, solves rigid lower-port
  Lambert transfers, reconstructs conditional upper-port asymptotes, bounds
  plane-following angular impulse, disperses local event states, and schedules
  distinct upper/lower events without simultaneity credit.
- A conditional lifecycle-EMLEO tether screen coupling 25–200 km arm length,
  5–30 km tip altitude, eccentric hub orbit, terminal propellant, cable-mass
  proxy, hardware replacement, and imported-xenon versus lunar-oxygen electric
  stationkeeping sensitivities. Same-site access and solved control remain
  explicit open gates.

## What is not yet closed

- Full-force multiple-shooting packet rendezvous, finite burns, navigation
  dispersions, and missed-shot terrain footprints. Current packet arcs use
  point-mass lunar gravity against a high-fidelity hub ephemeris.
- Exact reproduction of the published DARE-like far-side frozen solution in
  the repository force model, followed by four-month clearance, epoch, and
  propagated initial-state-dispersion validation. The constructed far-side
  seed passes a four-month global partial-retraction geometry screen, but it is
  not the paper's epoch-tagged Cartesian state. The separate KAT/Orbit-C
  repeat-ground-track branches remain useful falsification controls but are
  not the current orbit baseline.
- Six-degree-of-freedom tether deployment, tip capture/release, libration,
  flexible loads, spin recovery, practical stepwise taper, creep/fatigue,
  survivability, and failure disposal. The implemented structural screen is
  an ideal continuous Moravec/Hoyt taper under steady centrifugal load; the
  tip-access screen is rigid, impulsive, and spherical-Moon for the short
  terminal arcs. Neither is a capture-load or landing proof.
- A surface-hopper-to-tip capture at the required load, including compliant
  soft capture, approximately constant-load exchange, missed-capture divert,
  and any short double-payload overlap. Sedate packet-to-hub docking does not
  close this separate interface.
- A full-ephemeris Earth-depot-to-upper-port transfer, reusable-shuttle
  capture/throw, finite cleanup, and collision-safe clean-miss solution. The
  two-body asymmetric-port match is not a trajectory or capture proof;
  free-return, bound rescue, and Earth recovery are optional availability
  trades rather than baseline contingencies.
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
make reproduce-dare-serviceability
```

SPICE kernel filenames and SHA-256 checksums are pinned and verified before
use. New run manifests record the command, Python/platform identity, Git
commit and dirty state, source-tree hash, lockfile hash, assumptions, and
external-data checksums. GitHub Actions runs all tests and the fast reference
models on every push and pull request.

## Start with these artifacts

- [DARE architecture review guide](DARE_REVIEW_GUIDE.md): reviewer decision
  boundary, evidence-maturity matrix, equations, artifact map, reproduction
  procedure, alternatives, promotion gates, and omission checklist.
- [Lifecycle architecture trade](results/lifecycle_architecture_trade.md):
  EMLEO comparison, equations, assumptions, reserves, sensitivities, and audit
  rules.
- [Conditional tether EMLEO orbit/arm trade](results/emleo_tether_trade.md):
  variable arm length, capture/terminal coupling, initial versus recurring
  EMLEO, stationkeeping provenance, conditional Pareto rows, and falsification
  gates.
- [Integrated solved-access/EMLEO frontier](results/emleo_tether_access_frontier.md):
  solved same-site terminal P95, solved cadence, capture mass, arm length,
  tip-load sensitivity, and lifecycle EMLEO on one conditional frontier.
- [What to build first](results/bootstrap_sequence.md): oxygen plant, aerobraking
  shuttle and lunar tether competing for the same launches, starting from nothing.
- [Electric tugs and their propellant](results/electric_tugs.md): argon from Earth
  against oxygen, magnesium and aluminum from the Moon.
- [Near-side lunar industry by building type](results/l1_industry.md): flat-track
  launch sites for L1, a growth plan with two kinds of chip fab and an L1 yard,
  an Earth-import cutoff test, and laser rules including an air-blocked colour.
- [L1 compute and power loop](results/l1_loop.md): stock-and-flow screen of
  lunar-made satellites at Earth-Moon L1, import limits, night-power options
  including idling, and an Earth-built rival at equal EMLEO.
- [High-fidelity orbit summary](results/high_fidelity_summary.md): force model,
  ground-track access, perilune maintenance, falsification record, and the next
  trajectory interface.
- [Lunar tether access rework](results/tether_access_trade.md): literature
  basis, capture/release search, four-month passive-clearance results, Pareto
  candidates, and explicit stopping gates.
- [Lunar tether operating concept](results/lunar_tether_operating_concept.md):
  governing far-side cargo flows, the approximately 6 g tip interface,
  make-before-break load transfer, clearance policy, and fault hierarchy.
- [DARE asymmetric-port shuttle architecture](results/dare_shuttle_architecture.md):
  45/21 km port geometry, lunar counterweight, reusable shuttle/depot flow,
  tapered-fiber and root-load sensitivities, hybrid tether/propulsive departure,
  net surface-pickup closure, partial safety retraction, balance transitions,
  coupled ballast/power/cadence closure, compliant-payout load envelope,
  fleet-utilization sensitivities, and accepted-loss failure gates.
- [Staged DARE/LOX buildout](results/dare_buildout_architecture.md): 20 t
  prospecting, cumulative 100 t risk reduction, reusable-lander LOX bootstrap,
  500 m compliant-capture tether capital, matched 40 t in/out shuttle ledger,
  monthly-to-every-orbit oxygen/power/fleet scaling, and same-passage lower-event
  phasing.
- [DARE-like 3-D serviceability screen](results/dare_serviceability_report.md):
  four-month far-side/near-side orbit control, fixed-site and offset-site
  endpoint calendars, lower-port delta-v windows, conditional upper asymptotes,
  rigid plane-following torque bounds, local event dispersions, and explicit
  three-event/ten-event schedules.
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
