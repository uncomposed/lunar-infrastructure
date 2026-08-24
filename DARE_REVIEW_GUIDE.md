# DARE modular lunar-tether architecture review guide

This is the reviewer entry point for the current DARE-like lunar-tether branch.
It identifies what is a requirement, what is taken from literature, what the
repository calculates, and what remains unproved. Start here before reading
the generated architecture report or comparing lifecycle totals.

## Review decision boundary

The current branch is an **exploratory, modular cargo architecture**:

- The orbit anchor is the published approximately 50 x 125 km, 1.5-degree,
  far-side-periselene DARE concept. The repository has not yet reproduced its
  exact Cartesian state in the current gravity and ephemeris model.
- The nominal in-plane tether has a 45 km lower arm, a 5 km spherical-reference
  minimum tip altitude, and an analytically matched approximately 21.3 km
  upper arm for a tangential 0.8 km/s Moon-relative arrival excess speed.
- The upper port handles an empty shuttle or other **all-up object of 40 t or
  less**. A 40 t cargo payload plus carrier is heavier than the reference and
  must be evaluated at its complete captured mass.
- The arriving object is uncrewed. The baseline accepts loss after a certified
  clean miss and does not carry a full chemical lunar-capture contingency.
  Partial capture or collision remains a safety-critical failure.
- A loaded approximately 540 t shuttle does not use the rotating port in the
  baseline. It departs propulsively from the hub or with a separately traded
  tug or modest assist stage.
- The current lower-terminal target is 10 t before the repository's 10%
  grapple/carriage allocation. This is an architecture assumption, not a
  bottom-up hardware estimate. The earlier 100 t terminal is retained only as
  a pessimistic sensitivity.
- One 40 t upper capture is paired with about 19.61 t of **net** lunar-surface
  pickup to the hub, split across two approximately 9.81 t lower events. This
  closes the analytic angular-momentum ledger but leaves about 37.69 GJ for a
  separately sized energy-conversion/use/storage/rejection path.
- A climbing hub plus differential arm reeling is the leading transition
  between unloaded-catch and loaded-transfer geometries. Movable ballast is an
  alternate. A dummy receives no credit without a certified release trajectory
  or full double-load transition.
- Safety retraction is partial, not full. At the nominal 50 km hub-altitude
  floor the geometry-only lower-arm stroke is 10.78 km; the certified stroke
  must use the propagated dispersed minimum altitude.
- Crew do not ride the tether.

No lifecycle row may claim the DARE capture or structural benefit merely
because this analytic branch exists. Promotion requires the gates below.

## Evidence and maturity matrix

| Claim or input | Type | Current evidence | Review status |
|---|---|---|---|
| A low, far-side-periselene DARE orbit family is plausible | Literature result | Plice, Galal, and Burns | Source-backed; not reproduced here |
| 50 x 125 km hub altitudes and 0.8 km/s arrival excess speed | Architecture inputs | Repository assumptions around the literature anchor | Exposed sensitivity |
| 45 km lower arm reaches 5 km reference altitude | Analytic geometry | `evaluate_dare_ports` | Spherical-reference result, not terrain clearance |
| 21.276 km upper arm matches the tangent hyperbola | Analytic two-body result | Root solve in `evaluate_dare_ports` | Coplanar/impulsive only |
| Approximately 802 m/s chemical insertion/departure comparator | Analytic two-body result | Vis-viva calculation | Finite burns and reserves excluded |
| 40 t upper event and 10 t lower terminal | Architecture assumptions | User-directed upper modularity; lower target remains unsized | Must be independently reviewed |
| 97 t ideal fiber and 166 t rotating mass excluding hub | Analytic structural screen | Moravec/Hoyt continuous taper at material factor 3.5 | Not a flight mass |
| 2.2 MN nominal root tension per arm | Analytic steady load | Balanced tapered-arm calculation | Capture shock/flexibility excluded |
| 19.61 t net surface pickup per 40 t upper capture | Analytic signed-ledger result | Angular-momentum ratio in `modular_cycle_surface_reset` | Mechanism and event ordering open |
| 37.69 GJ residual energy after surface reset | Analytic signed-ledger result | Energy difference after angular closure | Conversion, use, storage, and rejection unsized |
| Climbing hub / differential reel / movable ballast | Architecture mechanism trade | COM-offset screen only | No actuator design or dynamic proof |
| 10.78 km nominal lower partial-retraction stroke | Analytic clearance geometry | 50 km nominal hub floor and 15.78 km reference clearance | Four-month dispersed minimum not proved |
| Every-pass/daily/weekly port opportunities | Parametric sensitivities | No calendar-aware transfer solution | Do not treat as availability evidence |
| Four-month correctionless partial-retraction safety | Architecture requirement | Other repository branches provide methods, not DARE proof | Open for exact DARE state |
| Direct flexible capture of a 40 t object | Required capability | Literature precedent only | Open |
| Full chemical missed-capture recovery | Explicitly not required | Accepted-loss uncrewed policy | No mass or reliability credit |

## Governing equations implemented

All distances use kilometres in the orbital calculation and are converted to
SI units in the structural calculation.

Hub perilune speed:

\[
v_h=\sqrt{\mu_M\left(2/r_p-1/a\right)}.
\]

The lower tip is constrained to near-zero Moon-relative horizontal velocity.
With lower-arm length \(L_l\), this fixes the tether spin rate:

\[
\omega={v_h-\omega_M r_l\over L_l}.
\]

The upper arm \(L_u\) is the positive root of:

\[
v_h+\omega L_u=\sqrt{v_\infty^2+{2\mu_M\over r_p+L_u}}.
\]

The ideal Moravec/Hoyt taper uses:

\[
V_c=\sqrt{2U\over F\rho},\qquad
x={\omega L\over V_c},\qquad
{M_t\over M_e}=\sqrt{\pi}\,x\,e^{x^2}\operatorname{erf}(x).
\]

The arm first-moment coefficient and steady root load are:

\[
C_M=L e^{x^2},\qquad
T_0=M_e\omega^2L e^{x^2}.
\]

The implementation adds lunar point ballast to the lighter arm until
\(M_{e,u}C_{M,u}=M_{e,l}C_{M,l}\). This is a center-of-mass screen, not a
movable-ballast mechanism design.

Specific energy and angular-momentum transfers use differences in
\(v^2/2-\mu/r\) and \(rv_t\). The ideal four-port ledger closes only when all
four reverse flows have equal mass; the actual modular traffic schedule does
not receive that closure automatically.

The modular baseline instead chooses net lunar-surface pickup to cancel the
upper capture's signed angular momentum at the hub boundary:

\[
m_{pickup}=m_{upper}{\Delta h_{upper}\over\Delta h_{pickup}},\qquad
E_{residual}=m_{upper}\Delta E_{upper}
              -m_{pickup}\Delta E_{pickup}.
\]

At 40 t upper mass this gives 19.613 t net pickup, two 9.807 t lower events at
the 10 t event limit, and 37.691 GJ residual energy. Equal downbound lower mass
must be subtracted because it cancels the pickup reset contribution.

The geometry-only partial safe-retraction requirement is:

\[
L_{safe}=h_{hub,min}-(h_{terrain,max}+h_{margin}),\qquad
s_i=\max(0,L_i-L_{safe}).
\]

Using the nominal 50 km hub floor, 10.78 km terrain envelope, and 5 km margin
gives \(L_{safe}=34.22\) km, a 10.78 km lower stroke, and no clearance-driven
upper stroke. Dynamics and the four-month dispersed altitude remain unproved.

## Reference results to reproduce

At 0.8 km/s arrival excess speed and the modular 40 t / 10 t structural case:

| Quantity | Expected reference |
|---|---:|
| Hub orbital period | 116.591 min |
| Tether spin period | 169.461 s |
| Upper arm | 21.276 km |
| Total deployed span | 66.276 km |
| Upper/lower endpoint acceleration | 2.98 / 6.31 g |
| Chemical lunar insertion/departure comparator | 801.94 m/s |
| Ideal tapered fiber, factor 3.5 | 97.26 t |
| Rotating mass excluding hub | 166.49 t |
| Lunar upper balance addition | 14.22 t |
| Nominal root tension | 2.218 MN per arm |
| Net surface pickup per 40 t upper capture | 19.613 t in two 9.807 t events |
| Residual energy after angular closure | 37.691 GJ |
| One-orbit ideal reset power | 5.388 MW |
| Rotor-only COM offset if upper exchange mass is missing / doubled | 6.728 / 4.122 km |
| Nominal lower / upper partial-retraction stroke | 10.780 / 0.000 km |

Tolerance-based regression checks live in `tests/test_dare_shuttle.py`.
Cross-artifact consistency checks live in
`tests/test_dare_review_artifacts.py`.

## Artifact map and review order

1. `results/lunar_tether_operating_concept.md` — governing operations and
   safety hierarchy.
2. `results/dare_shuttle_architecture.md` — generated calculations,
   sensitivities, ledgers, stopping rules, and literature anchors.
3. `lunar_trade/dare_shuttle.py` — equations and typed result records.
4. `scripts/run_dare_shuttle_trade.py` — declared scenario grid and report
   generation.
5. `results/dare_shuttle_trade_manifest.json` — machine-readable assumptions,
   reference values, model limits, Git/runtime identity, and source hash.
6. `results/dare_modular_cycle_closure.csv` — upper-capture/net-surface-pickup
   angular closure, residual energy, lower event count, and reset-power screen.
7. `results/dare_operational_state_machine.csv` — nominal, clean-miss,
   partial-capture, hub/reel transition, lower-pickup, and reset states.
8. `results/dare_upper_balance_transition.csv` — uncorrected COM offsets and
   the declared climbing-hub/reel/ballast actuator trade.
9. `results/dare_tether_partial_retraction.csv` — nominal geometry-only safe
   extension and required arm strokes.
10. `results/dare_shuttle_port_geometry.csv` — arrival-energy/arm-radius cases.
11. `results/dare_tether_structural_safety.csv` — material-factor sensitivity.
12. `results/dare_tether_packetized_structure.csv` — lower-terminal mass
   sensitivity at a 40 t upper event.
13. `results/dare_tether_arm_propellant_trade.csv` — deliberately
   counterfactual full-shuttle/hybrid comparison.
14. `results/dare_shuttle_utilization.csv` — unsolved opportunity-interval
    sensitivities, not an ephemeris-derived schedule.
15. `results/dare_shuttle_rescue_orbits.csv` — optional asset-recovery
    diagnostics, not a baseline contingency.
16. `SOURCES.md` — source and proxy provenance.

## Reproduction

Requirements are Python 3.12 and `uv`.

```bash
make sync
make review-dare
```

The review target regenerates the DARE artifacts, runs the DARE numerical and
cross-artifact tests, and checks edited text for whitespace errors. For the
entire repository quality gate, run:

```bash
make test
make reproduce-fast
```

After regeneration, reviewers should inspect `git diff`. A changed manifest
source-tree hash is expected when executable repository inputs have changed;
unexplained numerical changes are not.

## Alternatives that must remain visible

- **Modular baseline:** catch <=40 t objects; loaded shuttle departs
  propulsively.
- **Small hybrid assist:** tether or tug supplies only part of the loaded
  departure energy.
- **All-propulsive hub:** no loaded upper-port event and possibly no upper
  tether port.
- **Full-shuttle throw:** retained only as a counterfactual mass/energy
  sensitivity; it is not the requirement.
- **No DARE tether:** ordinary lunar insertion/departure plus surface
  transportation is the falsification control.

Earth-side destinations are distinct interfaces: multiple phased LEO depots,
a MEO-transfer interface, and GTO. A future trajectory search must not merge
them into one generic Earth depot.

## Promotion gates and stopping rules

The branch is not promoted until all of the following are satisfied:

1. Close the explicit event state machine across unloaded catch geometry,
   upper capture or clean miss, capture-induced COM/orbit step, hub/reel
   transition, two net lower pickups, and every unilateral event order. No
   state may borrow nominal simultaneity.
2. Size the movable-balance actuator and the 37.69 GJ residual-energy path.
   Compare climbing hub, differential reeling, and movable ballast,
   including strokes, time, power, brakes, thermal rejection, and jam states.
3. Produce bottom-up lower-terminal, upper-carriage, hub, reel, and balance-
   actuator masses. Stop or resize the modular branch
   if the terminal cannot close below the structural sensitivity selected by
   the reviewer.
4. Replace the ideal continuous taper with stepwise manufacture, terminations,
   creep/fatigue, thermal/environmental derating, and MMOD-redundant load
   paths.
5. Demonstrate flexible six-degree-of-freedom capture Monte Carlo performance,
   including partial latch, rebound, carriage jam, and clean miss.
6. Solve calendar-aware transfers between each named Earth interface and the
   upper port, reporting usable opportunities, P50/P95 correction, wait time,
   and collision-safe clean-miss corridors. Object recovery is optional.
7. Close the shared rotor schedule across upper capture, two lower reset
   pickups, cargo modules, inspection, carriage motion, energy reset, and
   partial safety retraction.
8. Reproduce the published DARE state in the declared high-fidelity force
   model and verify four correctionless months of the **partially retracted**
   safe configuration against terrain and state dispersions.
9. After the mechanism closes, propagate the distributed, periodically
   deployed tether through actual operations and verify local terrain,
   center-of-mass, and hub-orbit excursions.

Stop the architecture if the required imported fiber, hub/replacement burden,
balance/reset hardware, accepted-loss replacement rate, recurring propellant,
or attainable cadence loses to the all-propulsive control on the same lifecycle
boundary.

## Reviewer omission and falsification checklist

- [ ] Every quoted mass says whether it includes fiber, end masses, lunar
      ballast, hub, depot, propellant, carrier, and grapple.
- [ ] “40 t” is interpreted as all-up captured mass, not payload alone.
- [ ] The 100 t lower terminal appears only as a sensitivity.
- [ ] A 540 t loaded shuttle is not silently returned to the nominal tether
      load case.
- [ ] The ideal continuous taper is not described as flight structure.
- [ ] The 5 km reference altitude is not described as terrain clearance.
- [ ] DARE literature evidence is not described as repository reproduction.
- [ ] Parametric every-pass utilization is not described as a solved window.
- [ ] One upper capture is charged two lower reset pickups at the 10 t limit.
- [ ] The 19.61 t pickup is net surface-to-hub flow; equal downbound mass is
      subtracted from its reset credit.
- [ ] The remaining 37.69 GJ and reset time are charged to sized hardware.
- [ ] The unloaded catch geometry and loaded transfer geometry are separate;
      the capture-induced COM/orbit step is not assumed away.
- [ ] A dummy receives no balance credit unless simultaneous release or the
      full double-load case is certified.
- [ ] Climbing-hub, ballast, or reel motion restores the certified unloaded
      catch geometry before the next arrival.
- [ ] Cargo-module events are charged to the same upper-port queue.
- [ ] Unequal empty-in/full-out mass flow does not receive equal-mass ledger
      closure.
- [ ] Phased LEO, MEO-transfer, and GTO interfaces are evaluated separately.
- [ ] Four-month safety is tested on the partially retracted configuration
      after the declared control/reel failures; full reeling is not assumed.
- [ ] No full chemical capture contingency is charged or credited. Clean-miss
      collision containment remains mandatory despite accepted object loss.
- [ ] No lifecycle benefit is promoted before trajectory, structure, capture,
      queue, and failure gates close.

The prior modeling failure this checklist is designed to catch is the mixing
of a 500 t full-shuttle event, an unsupported 100 t lower terminal, ideal taper,
and parametric cadence into one apparently selected architecture. Those are
now separate alternatives and evidence layers.
