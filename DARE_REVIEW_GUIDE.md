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
- The current lower exchanged packet/terminal limit is 10 t before the
  repository's 10% tether-side grapple/carriage allocation. The exchanged
  object is not resident capital. This is an architecture assumption, not a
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
- A preliminary coupled screen now favors the reel-dominant/daily cell under
  declared component-mass assumptions: 16.85 t of incremental mobile ballast,
  a 3.90 km maximum rotor-only equivalent balance-node shift, 0.436 MW
  mechanical reset, and a 176.7 t resident-rotor-plus-power proxy excluding the
  depot. This is a down-selection for a dynamic solve, not a flight design.
- A separate buildout branch now closes a 40 t upper inbound / 40 t upper
  outbound shuttle through equal 40 t lower delivery and pickup. That ideal
  four-port cycle cancels energy and angular momentum; a declared 5% loss on
  the 250.70 GJ of absolute energy processed sets the planning makeup power.
  The unilateral 37.69 GJ cycle remains the failure and non-reciprocal-traffic
  sizing case and must not be blended with the matched ledger.
- The initial buildout reference adopts the 500 m compliant-payout screen. Its
  conservative global bound is 115.8 t of fiber and 190.0 t loaded rotor. The
  resulting reel-dominant resident rotating-capital proxy is 187.3 t; adding
  monthly matched-cycle power and a still-unsupported 100 t hub/depot gives
  294.0 t installed in lunar orbit.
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
| 40 t upper event and 10 t lower exchanged packet/terminal | Architecture assumptions | User-directed upper modularity; lower target remains unsized | Must be independently reviewed |
| 97 t ideal fiber and 166 t rotating mass excluding hub | Analytic structural screen | Moravec/Hoyt continuous taper at material factor 3.5 | Not a flight mass |
| 2.2 MN nominal root tension per arm | Analytic steady load | Balanced tapered-arm calculation | Capture shock/flexibility excluded |
| 19.61 t net surface pickup per 40 t upper capture | Analytic signed-ledger result | Angular-momentum ratio in `modular_cycle_surface_reset` | Mechanism and event ordering open |
| 37.69 GJ residual energy after surface reset | Analytic signed-ledger result | Energy difference after angular closure | Parametric power/thermal sizing only |
| Reel-dominant / hybrid / ballast-dominant balance | Parametric architecture trade | State first moments, declared strokes, and iterative mass coefficients | Quasi-static; no actuator or dynamic proof |
| 16.85-33.69 t incremental mobile ballast | Parametric mass result | 842.36 t km maximum exchange-object first moment | Coefficient- and stroke-dependent |
| 0.436 MW daily reset and 13.83 t central power proxy | Analytic power plus assumed specific masses | Coupled balance/power trade | Hardware and useful energy sink unsourced |
| 10.78 km nominal lower partial-retraction stroke | Analytic clearance geometry | 50 km nominal hub floor and 15.78 km reference clearance | Four-month dispersed minimum not proved |
| Three distinct event slots per capture cycle | Conservative discrete-event rule plus new calendar screen | One upper plus two lower events; one event/pass; lower opportunities now enumerated | Upper transfers and mechanism occupancy remain conditional; no promoted schedule |
| Two lower pickups in the upper-capture passage | Two-body endpoint screen | First pickup can pair at perilune; one spin later the tip is 282 km downtrack and 259 m/s relative to the local surface | Rejected as a same-site reference pickup; staged site or ballistic packet required |
| Constructed far-side DARE-like seed | GRGM1200B/DE440 numerical control | 49.35 km minimum hub altitude over four lunar months; partial-retraction geometry stroke rises to 11.43 km | Geometry gate passes for this seed; not exact DARE reproduction or dispersed/flexible clearance |
| Fixed-site lower-port calendar | Rigid-tip Lambert screen | In 30 days, 370 far-side events are inside 250 km; 163/275 meet 500/750 m/s bidirectional caps | Useful lower windows exist; finite burns, mass-driver rail, terrain, and capture dynamics open |
| Twenty-degree offset site | Location sensitivity control | Zero events inside the 250 km corridor for the constructed far-side seed | Reject as a shared-site assumption; location must be part of the orbit fixture |
| Equal-energy near-side seed | Longitude falsification control | First sampled lunar intersection at 10.44 days; events after impact excluded | Shows that 50 x 125 km scalar geometry alone does not provide stability or access |
| Upper-port 3-D asymptote | Lunar two-body endpoint diagnostic | Approximately 0.798/0.800 km/s P50/P95 v-infinity and 36.9/40.8 degree Earth-line angle | Not an Earth-transfer or clean-miss solution; all scheduled upper events remain conditional |
| Rigid plane-following control | Kinematic angular-momentum-direction bound | Approximately 0.0207 degree maximum inertial step and 0.207 MN m maximum average torque; zero ideal spin-energy change | No spin-down requirement, but natural torque, flexible response, actuator, and momentum dumping remain unsized |
| Thirty-day event schedule at 500 m/s lower cap | Calendar-aware conditional screen | 54 unilateral three-event or 16 matched ten-event sequences fit distinct event slots | Cadence capacity only; no cycle promoted because upper transfer/clean miss are unverified |
| 40 t in / 40 t out matched shuttle | Analytic mass and signed four-port ledger | 8 t dry, 0.128 t Earth hydrogen, 31.872 t useful cargo/LOX, and 8.128 t circulating lower ballast | Shuttle/TPS, depots, transfer, and event pipeline are assumptions |
| 10.5 t/y oxygen train | NASA planning point | 4.142 t and 21.510 kW per train | Linear replication is a falsification comparator, not an industrial design |
| Monthly matched export | Parametric buildout screen | 37 oxygen trains, 153.3 t plant, 0.796 MW plant load, and 365.8 t/y net LEO LOX | Surface power/storage, lower interface, and demand open |
| Four-month correctionless partial-retraction safety | Architecture requirement | Other repository branches provide methods, not DARE proof | Open for exact DARE state |
| Direct flexible capture of a 40 t object | Required capability | Work-energy payout/load envelope plus literature precedent | Flexible dynamics remain open |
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

The coupled screen measures each state's exchange-object first moment relative
to the simultaneous 40 t upper / 10 t lower structural design point:

\[
\Delta M_1=m_u x_u+m_l x_l-(40L_u-10L_l).
\]

For a declared reel share \(f_r\), the equivalent balance-node shift and
mobile-ballast position are:

\[
\delta_h={-f_r\Delta M_1\over M_{state}},\qquad
x_b={-(1-f_r)\Delta M_1\over m_b}.
\]

These equations cancel quasi-static first moment only. They do not establish
stability, motor torque, capture response, or the motion of the hub orbit.

For selected reset interval \(T\), the installed mechanical power screen is
\(P=E_{residual}/T\). The conservative schedule requires one upper and two
lower event slots and currently permits one event per usable DARE pass. Power
conversion and radiator masses use the explicit coefficients stored under
`coupled_trade_assumptions` in the manifest; none are vendor claims.

The matched buildout branch keeps all four signed port operations explicit:

\[
E_{cycle}=40(\Delta E_{uc}+\Delta E_{ld}+\Delta E_{lp}+\Delta E_{ut})=0,
\]

with the same identity for angular momentum. Its planning loss is not free
energy closure: it assumes 5% of the 250.70 GJ absolute energy processed must
be supplied per cycle. The 40 t shuttle carries 8 t dry mass and uses the
rocket equation for a 100 m/s Earth-arrival cleanup. At mixture ratio 6:1 this
leaves 0.128 t of Earth hydrogen and 31.872 t of lunar LOX at departure;
30.482 t reaches the LEO product boundary after the burn and 2% loss.

The oxygen buildout replicates a NASA 10.5 t/y, 4.142 t, 21.510 kW train in
whole modules. This intentionally exposes the mass/power consequence but does
not assert linear industrial scaling. The surface-power mass bracket is a
separate 20/50/100 kg/kW assumption and excludes long-darkness storage.

The capture load screen uses work-energy over compliant payout \(s\):

\[
a_{avg}={v_{rel}^2\over2s},\qquad F_{avg}=m a_{avg},
\qquad F_{peak}=2F_{avg}.
\]

The factor of two is a declared triangular force-displacement assumption. The
reported globally scaled taper is a conservative falsification bound, not a
flexible-tether result.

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
| Maximum sequential-state first-moment correction | 842.356 t km |
| Reel-dominant incremental mobile ballast | 16.847 t |
| Reel-dominant maximum rotor-only equivalent balance-node shift | 3.904 km |
| Reel-dominant resident rotating capital proxy | 162.823 t |
| Daily installed reset power / rejected heat | 0.436 / 0.142 MW |
| Daily central power-system proxy | 13.834 t |
| Daily coupled capital proxy excluding depot | 176.657 t |
| Conservative minimum upper-capture spacing | 3 DARE passes / 5.829 h |
| 500 m compliant-payout fiber / loaded rotor bound | 115.795 / 190.038 t |
| Matched 40 t shuttle useful inbound / net LEO LOX | 31.872 / 30.482 t per cycle |
| Monthly oxygen plant | 37 trains / 153.254 t / 0.79587 MW |
| Initial monthly tether capital including 100 t hub proxy | 294.037 t in lunar orbit |
| Cumulative destination payload through monthly bootstrap | 612.800 t |

The 6.728 km sensitivity removes only the upper object while retaining the
lower design object. The coupled ready-state envelope removes both exchange
objects; its rotor-only offsets therefore answer a different state question.

Tolerance-based regression checks live in `tests/test_dare_shuttle.py`.
Cross-artifact consistency checks live in
`tests/test_dare_review_artifacts.py` and `tests/test_dare_buildout.py`.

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
10. `results/dare_balance_state_envelope.csv` — quasi-static first-moment,
    equivalent balance-node shift, and ballast command for every state and
    balance strategy.
11. `results/dare_coupled_balance_power_trade.csv` — the 3x3 balance/cadence
    schedule, power, thermal, throughput, and iterative mass closure.
12. `results/dare_capture_load_envelope.csv` — relative-speed/payout
    work-energy load screen and conservative global taper bound.
13. `results/dare_shuttle_port_geometry.csv` — arrival-energy/arm-radius cases.
14. `results/dare_tether_structural_safety.csv` — material-factor sensitivity.
15. `results/dare_tether_packetized_structure.csv` — lower-terminal mass
    sensitivity at a 40 t upper event.
16. `results/dare_tether_arm_propellant_trade.csv` — deliberately
    counterfactual full-shuttle/hybrid comparison.
17. `results/dare_shuttle_utilization.csv` — unsolved opportunity-interval
    sensitivities, not an ephemeris-derived schedule.
18. `results/dare_shuttle_rescue_orbits.csv` — optional asset-recovery
   diagnostics, not a baseline contingency.
19. `results/dare_buildout_architecture.md` — staged 20 t / 100 t / monthly /
   weekly / daily / every-orbit destination-mass, LOX, shuttle, power, and
   event-phasing screen.
20. `lunar_trade/dare_buildout.py` — typed shuttle, lander tanker, oxygen
   train, cadence, capital, and same-passage calculations.
21. `results/dare_buildout_phases.csv` — cumulative and incremental buildout
   ladder.
22. `results/dare_buildout_cadence.csv` — inbound/export throughput, oxygen
   plant, surface power, tether power, fleet, and installed-mass proxies.
23. `results/dare_shuttle_40t_exchange.csv` — complete shuttle composition and
   equal-mass four-port closure.
24. `results/dare_shuttle_return_sensitivity.csv` — 100/500/3,200 m/s Earth-
   arrival propellant and delivered-oxygen boundary.
25. `results/dare_lox_lander_tanker.csv` — pre-tether reusable-lander LOX
   transport fixed point.
26. `results/dare_same_pass_phasing.csv` — same-site rejection, combined 20 t
   lower event, and full-exchange event-packing falsification.
27. `results/dare_lower_terminal_trade.csv` — 10/20/40 t lower-event mass
   versus 500 m capture-adjusted fiber, rotor, and root load.
28. `results/dare_buildout_manifest.json` — buildout assumptions, limits,
   checksums, and runtime identity.
29. `results/dare_serviceability_report.md` — constructed DARE-like and
   near-side control propagation, location sensitivity, 3-D endpoints,
   lower-transfer windows, attitude bounds, and conditional schedules.
30. `lunar_trade/serviceability.py` — orbit/site-independent typed fixtures,
   endpoint mechanics, transfer/asymptote screens, local dispersions, and
   event scheduler.
31. `tests/fixtures/orbit_serviceability.py` — kernel-free reusable orbit and
   site fixtures for future locations and orbit families.
32. `results/dare_serviceability_*.csv` — orbit, opportunity, lower/upper,
   attitude, dispersion, schedule, and scheduled-event ledgers.
33. `results/dare_serviceability_manifest.json` — evidence boundary,
   assumptions, generated-file hashes, runtime identity, and kernel hashes.
34. `SOURCES.md` — source and proxy provenance.

## Reproduction

Requirements are Python 3.12 and `uv`.

```bash
make sync
make review-dare
make reproduce-dare-serviceability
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
- **Matched modular shuttle:** 40 t upper capture and throw with equal 40 t
  lower delivery and pickup; only this complete ledger receives ideal
  four-port closure.
- **Pre-tether LOX logistics:** reusable lander carries net lunar LOX from the
  surface to the orbit depot and charges its own lunar propellant and
  Earth-hydrogen loop.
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
   state may borrow nominal simultaneity. The quasi-static balance envelope is
   the initial condition, not closure of this gate.
2. Size the movable-balance actuator and the 37.69 GJ residual-energy path.
   Compare climbing hub, differential reeling, and movable ballast,
   including strokes, time, power, brakes, thermal rejection, and jam states.
   Replace the current reference coefficients with sourced designs or bounded
   hardware ranges.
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
   and collision-safe clean-miss corridors. The current lunar-asymptote screen
   supplies endpoint targets only and grants no transfer credit. Object
   recovery is optional.
7. Close the shared rotor schedule across upper capture, two lower reset
   pickups, cargo modules, inspection, carriage motion, energy reset, and
   partial safety retraction. Replace the one-event-per-pass rule with actual
   port opportunities or certify multiple independent events per passage. The
   30-day rigid schedule demonstrates distinct lower-event capacity at exposed
   delta-v caps, but every upper event remains conditional and mechanism
   occupancy is not yet included.
8. Reproduce the published DARE state in the declared high-fidelity force
   model and verify four correctionless months of the **partially retracted**
   safe configuration against terrain and state dispersions. The constructed
   180-degree seed's four-month geometry pass does not close this gate.
9. After the mechanism closes, propagate the distributed, periodically
   deployed tether through actual operations and verify local terrain,
   center-of-mass, and hub-orbit excursions.
10. Demonstrate integrated excavation-through-liquefaction output and surface
    power at the selected site. Replace linear NASA-train replication and the
    20/50/100 kg/kW power bracket before claiming monthly export readiness.
11. Close the 40 t shuttle, depot, carrier, and lower-port pipeline. Monthly
    service may use multiple passages; every-orbit service must demonstrate
    how ten independent port events, or an explicitly redesigned equivalent,
    fit without relying on nominal simultaneity for safety.

Stop the architecture if the required imported fiber, hub/replacement burden,
balance/reset hardware, accepted-loss replacement rate, recurring propellant,
or attainable cadence loses to the all-propulsive control on the same lifecycle
boundary.

## Reviewer omission and falsification checklist

- [ ] Every quoted mass says whether it includes fiber, end masses, lunar
      ballast, hub, depot, propellant, carrier, and grapple.
- [ ] Resident capital mass excludes exchanged upper and lower objects;
      loaded-reference mass adds those transient objects explicitly.
- [ ] “40 t” is interpreted as all-up captured mass, not payload alone.
- [ ] The 100 t lower terminal appears only as a sensitivity.
- [ ] A 540 t loaded shuttle is not silently returned to the nominal tether
      load case.
- [ ] The ideal continuous taper is not described as flight structure.
- [ ] The 5 km reference altitude is not described as terrain clearance.
- [ ] DARE literature evidence is not described as repository reproduction.
- [ ] The constructed far-side seed's four-month geometry pass is not
      described as reproduction of the DARE design state or as dispersed,
      local-terrain, or flexible-tether clearance.
- [ ] Parametric every-pass utilization is not described as a solved window.
- [ ] One upper capture is charged two lower reset pickups at the 10 t limit.
- [ ] The 19.61 t pickup is net surface-to-hub flow; equal downbound mass is
      subtracted from its reset credit.
- [ ] The remaining 37.69 GJ and reset time are charged to sized hardware.
- [ ] Reel, rail, radiator, storage, and power specific masses are labeled as
      assumptions until they are replaced by sourced component designs.
- [ ] One upper capture is not scheduled every DARE pass while three distinct
      event slots are required under the one-event-per-pass rule.
- [ ] The 54 unilateral or 16 matched sequences at the 500 m/s lower cap are
      described as conditional calendar capacity, not operational throughput.
- [ ] The upper-port Earth-line angle is not described as an Earth-to-Moon
      transfer, B-plane solution, navigation covariance, or clean-miss proof.
- [ ] The rigid plane-following torque is not described as actuator sizing;
      zero ideal spin-energy change does not provide natural-torque, momentum-
      dumping, or flexible-response credit.
- [ ] A second pickup one spin after perilune is not credited as the same
      surface interface; its 282 km ground-track shift and 259 m/s local
      relative speed are carried into any staged-site or ballistic-packet row.
- [ ] A 40 t matched shuttle receives zero ideal reset only when upper capture,
      lower delivery, lower pickup, and upper throw all exchange equal mass.
- [ ] Shuttle dry mass, Earth hydrogen, lunar LOX loaded, LOX consumed, and
      delivered LEO product sum at the same boundary.
- [ ] The 40 t captured object does not silently include a free Earth-
      departure/TLI stage; its mass, targeting propellant, and disposition are
      charged outside the lunar-port ledger.
- [ ] Oxygen-plant power is separated from tether reset power and surface-power
      generation/storage mass.
- [ ] The 100 t risk set is not described as monthly export capacity; its two
      reference oxygen trains provide only 21 t/y before lander transport.
- [ ] The 500 m capture row is a work-energy falsification bound, not a
      flexible-grapple validation.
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
of a 500 t full-shuttle event, an unsupported 100 t lower terminal, transient
exchange cargo, ideal taper, and parametric cadence into one apparently
selected architecture. Those are now separate alternatives and evidence
layers.
