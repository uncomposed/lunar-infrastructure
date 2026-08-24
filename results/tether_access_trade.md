# Lunar tether capture/release orbit-search rework

> **Branch status:** This report preserves the conservative full-length passive
> clearance screen for the earlier KAT/RGT orbit search. It is a comparison and
> falsification artifact, not the governing far-side DARE operating baseline.
> The current baseline separates a four-month retracted safe haven from locally
> certified deployed operations; see
> [`lunar_tether_operating_concept.md`](lunar_tether_operating_concept.md).
>
> The four-month finalist tables below preserve the earlier long-arm passive-
> clearance validation. The current operational rescreen caps the arm at
> 200 km, includes 5/10/20 km tips and 12--66-cycle high-apolune families, and
> is coupled to lifecycle EMLEO in
> [`emleo_tether_access_frontier.md`](emleo_tether_access_frontier.md). The
> regenerated detailed CSV contains 366 rows; it must not be described by the
> historical 206-row/finalist counts below.

## Outcome

The old 144-cycle, 100 km-perilune / 73 km-tether concept is not safe as an
uncontrolled rotating system. Its saved six-month hub minimum is 53.6 km,
which puts the full-length nadir envelope below the lunar reference sphere.
The same failure affects every previously promoted tether length: hub safety
was incorrectly substituted for tip safety.

The expanded replacement search evaluated 5,340 orbit/tether rows, explicitly
solved 206 shortlists in both directions, and propagated eight finalists for four
sidereal lunar months (109.29 days) without maintenance burns under degree-50
GRGM1200B lunar gravity, DE440 Earth/Sun perturbations, and DE440 lunar
orientation. Three generated near-circular rows pass the passive tip-clearance
gate and have at least one bidirectional exchange below 500 m/s; two eccentric
rows pass the same safety gate with bidirectional exchanges below 750 m/s.

No validated finalist produces a bidirectional exchange below 300 m/s. The
old 300 m/s terminal budget should therefore be rejected for this architecture.

### Current short-arm operational rescreen

At 500 t/y and 15 t/event, the lowest conditional solved-access/EMLEO row is
the two-body `n30/hp100/tip5` seed: a 95 km arm, 100 × 14,748 km hub orbit,
253 m/s ideal capture, 398 m/s solved terminal P95, and three paired sub-500
m/s exchanges per lunar month. Its 47.8 m/s² endpoint acceleration and only
602 t/y of ideal event capacity place it on two active constraints. Four-month
GRGM1200B/DE440 propagation subsequently falsifies it: its hub intersects the
Moon. The `n36/hp150/tip5` and `n48/hp100/tip10` alternatives also impact.

The first surviving retracted-safe families are `n66`, `n72`, and `n73`.
After filtering their four-month opportunities for at least 5 km local tip
clearance, their 95/195/195 km arms retain 6/7/7 sub-500 m/s exchanges. At
15 t/event that is approximately 301/351/351 t/y, below the 500 t/y target.
The `n72/hp200/tip5` row is the present sub-500 carry-forward because its
195 km arm has 115 km of retracted clearance margin and needs approximately
21.4 t per successful exchange to close 500 t/y.

The user-permitted shorter-arm check uses 140 km arms on the `n72/n73` family.
The selected windows remain about 35 km above the reference sphere and each row
retains four sub-500 and 25 sub-750 m/s exchanges over four months. Shortening
the arm therefore improves the deployment geometry but reduces strict
sub-500 throughput to about 200 t/y at 15 t/event; it would require roughly
37.4 t/event, multiple tethers, or acceptance of the higher terminal-Δv class.
All surviving cases assume retraction outside certified windows. Flexible
dynamics, retrieval time, local terrain, and both severance trajectories remain
hard gates.

## Model of the decision

The search keeps six typed layers separate:

1. **Orbit state:** hub position and velocity in J2000 under the selected force
   model.
2. **Tether design:** full length, retrograde tip rotation speed, and rigid-body
   tip acceleration. Structural taper and flexible dynamics are not inferred.
3. **Exchange event:** a nadir tip position and velocity, not a ground-track
   crossing. The screen assumes tether phase can schedule nadir at each tested
   opportunity; phase control and reset time are not yet solved.
4. **Terminal carrier:** separate release and capture Lambert arcs to/from a
   spherical KAT target rotating with the Moon; event cost is the worse of the
   two summed departure-plus-arrival Δv values.
5. **Evidence gates:** one-month injection-position correction, four-month
   correctionless propagation, global passive terrain clearance, and explicit
   300/500/750 m/s event counts.
6. **Lunar transfer interface:** ideal impulsive capture and departure burns
   are evaluated separately at 0.6/0.8/1.0 km/s Moon-relative \(v_\infty\).
   Capture plus terminal Δv is also reported as a trajectory proxy, but is not
   treated as a mass-optimal scalar because the burns may belong to different
   vehicles.

The passive gate is intentionally independent of tether attitude:

\[
  c_{\rm passive} = r_{h,\min} - L
  - \left(R_{\rm Moon} + 10.78\ {\rm km} + 5\ {\rm km}\right) \ge 0.
\]

The 10.78 km term is the LOLA/USGS global high-point envelope above the
1,737.4 km reference radius. The additional 5 km is an exposed engineering
reserve. This gate guarantees that no orientation of a rigid tether reaches
mapped terrain during the correctionless window; event count cannot compensate
for a failure.

## Four-month finalists

| Candidate | Seed perilune × apolune | Inclination | Tether / tip speed | Minimum hub altitude | Residual passive clearance* | Paired events ≤300 / ≤500 / ≤750 m/s | ≤500 m/s P50 / P95 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| n300/tip30 maximum-cadence diagnostic | 200 × 273 km | 9.378° | 170 km / 1.546 km/s | 155.8 km | **−29.9 km** | 0 / 157 / 310 | 443.6 / 491.3 m/s | Reject: tip-terrain envelope |
| n264/tip60 short-tether frontier | 400 × 424 km | 9.378° | 340 km / 1.459 km/s | 365.1 km | **+9.3 km** | 0 / 26 / 267 | 491.4 / 497.3 m/s | Pass, provisional |
| n240/tip60 cadence frontier | 550 × 556 km | 9.378° | 490 km / 1.405 km/s | 520.4 km | **+14.6 km** | 0 / 46 / 244 | 494.6 / 499.0 m/s | Pass, provisional |
| n228/tip60 high-margin fallback | 600 × 665 km | 9.378° | 540 km / 1.399 km/s | 580.5 km | **+24.8 km** | 0 / 11 / 216 | 485.6 / 497.8 m/s | Pass, provisional |
| n240 legacy-inclination control | 550 × 556 km | 24.4° | 520 km / 1.405 km/s | 531.8 km | **−4.0 km** | 0 / 29 / 80 | 432.7 / 493.1 m/s | Reject: tip-terrain envelope |
| n240 published-inclination control | 550 × 556 km | 52.207° | 520 km / 1.405 km/s | 537.6 km | +1.8 km | 0 / 15 / 40 | 410.1 / 480.5 m/s | Reject: one-month position target missed |

*Residual beyond the global 10.78 km terrain envelope and 5 km reserve, not
altitude above the reference sphere.

The n240/tip60 row leads on validated sub-500 m/s event count. The n264/tip60
row is the shorter-tether alternative. The n228/tip60 row buys more passive
margin but is dominated on event count and P95 terminal Δv; it remains useful
as a safety-margin sensitivity.

## Capture/departure versus terminal Δv

At the 0.8 km/s ranking \(v_\infty\), near-circular orbits require roughly
741–768 m/s for lunar capture and the same ideal impulsive burn for departure.
That interface burn is larger than their 486–499 m/s sub-500 terminal-carrier
events. Eccentric orbits raise hub speed at perilune and cut capture/departure
to roughly 374–422 m/s, but their safe 120 km tip altitude raises terminal Δv
to roughly 698–748 m/s.

| Candidate | Four-month events and terminal cap | Terminal P50 / P95 | Capture or departure at 0.8 km/s \(v_\infty\) | Combined one-way P50 / P95 | Passive margin |
|---|---:|---:|---:|---:|---:|
| n73, 300 × 6,353 km, 180 km tether | 13 ≤750 m/s | 702 / 748 m/s | 374 m/s | **1,076 / 1,122 m/s** | 52.3 km |
| n95, 300 × 4,722 km, 180 km tether | 15 ≤750 m/s | 698 / 746 m/s | 422 m/s | **1,120 / 1,168 m/s** | 68.8 km |
| n228, 600 × 665 km, 540 km tether | 11 ≤500 m/s | 486 / 498 m/s | 741 m/s | 1,226 / 1,238 m/s | 24.8 km |
| n240, 550 × 556 km, 490 km tether | **46 ≤500 m/s** | 495 / 499 m/s | 755 m/s | 1,249 / 1,254 m/s | 14.6 km |
| n264, 400 × 424 km, 340 km tether | 26 ≤500 m/s | 491 / 497 m/s | 768 m/s | 1,259 / 1,265 m/s | 9.3 km |

This produces two operational regimes rather than one winner:

- **Minimum combined trajectory Δv:** n73, accepting a 750 m/s terminal-carrier
  class and about 3.25 validated events per lunar month.
- **Maximum lower-terminal-Δv cadence:** n240, retaining a 500 m/s carrier
  class and about 11.5 validated events per lunar month, but spending about
  173 m/s more combined Δv at the median.
- **Intermediate eccentric trade:** n95 buys 0.5 more events per lunar month
  and 16.5 km more passive margin than n73 for about 44 m/s more combined
  median Δv.

The ideal capture/departure burns are symmetric because the comparison assumes
the same incoming and outgoing \(v_\infty\). Transfer-window targeting, powered
flybys, staging, payload mass, and propellant choice can break that symmetry and
must remain separate inputs in the lifecycle model.

## Literature precedent and what was retained

- Hoyt's Lunavator treats delivery/pickup as a synchronized position-and-
  velocity exchange and explicitly adjusts tether mass distribution and spin
  after capture. Its 1 km, zero-surface-relative-velocity example is a design
  precedent, not evidence that a 250 km ground corridor is usable.
- Ziegler and Cartmell identify tip/payload position-and-velocity matching,
  capture-duration, capture error, post-capture dynamics, and failsafe design
  as controlling problems. This search implements only the first state-match
  layer and leaves the others as promotion gates.
- Russell and Lara show that lunar RGTs must be differential-corrected in a
  high-degree gravity plus third-body model. Their near-circular families
  become stable/near-stable in the relevant higher-cycle region, but the
  generated 9.378° rows here are not published periodic states.
- NASA's tether transportation survey warns that lunar spinning-tether timing,
  placement, trajectory flexibility, and payload size constrain operations.
  The explicit two-direction event solve reflects that warning.

## Audit and falsification record

- **Prior failure caught:** hub non-impact did not imply tether-tip non-impact.
  The full-length passive envelope rejects the old concept and two new
  apparently attractive controls.
- **Proxy falsified:** geometric passages are much more numerous than usable
  state-matched exchanges. They are no longer an optimizer objective.
- **Budget falsified:** all six finalists have zero paired events at 300 m/s.
- **Drift disclosure:** the generated seeds are only position-corrected after
  one lunar month and have four-month end-state velocity mismatches of roughly
  194–474 m/s (the uncorrected published-inclination control is 344 m/s).
  Their four-month event totals may benefit from non-repeat ground-track drift
  and must not yet be annualized.
- **Comparison alternatives:** the current CSV includes 5/10/20/30/60/90/120/
  160 km nominal tip altitudes, 12--328 cycles/month, multiple literature and
  diagnostic inclinations, a 200 km operational arm cap, and 300/500/750 m/s
  service caps. The historical four-month validation files retain longer-arm
  falsification controls.
- **Omission check:** lowering the resonance from n240 to n228 increased
  clearance but reduced sub-500 m/s cadence; raising it to n264 shortened the
  tether but also reduced cadence.

## Stopping and promotion rules

The current rows may support architecture sensitivity studies, but no orbit is
flight-promoted. Promotion stops until all of the following exist:

1. a six-state periodic or controlled-repeat solution in the same
   GRGM1200B/DE440 model, rather than position-only monthly shooting;
2. four-month Monte Carlo clearance under injection, gravity, orientation,
   length, spin-phase, and navigation dispersions;
3. LOLA ray/terrain clearance along the actual flexible-tether shape, not only
   the conservative rigid-length envelope;
4. finite-burn terminal trajectories with divert/abort reserves and local KAT
   terrain;
5. six-degree-of-freedom tether libration, capture load, reel/control, momentum
   recovery, fatigue, severance, and disposal analysis;
6. event reset-time and payload-throughput closure.

Machine-readable results are in `tether_access_all_candidates.csv`,
`tether_access_detailed_candidates.csv`, and
`tether_four_month_validation.csv`. The eccentric validation is in
`tether_four_month_eccentric_validation.csv`, and the consolidated comparison
is `tether_interface_frontier.csv`; the run manifests pin the force model,
epoch, kernels, safety envelope, and known omissions.
