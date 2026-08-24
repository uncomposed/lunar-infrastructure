# Literature-grounded lunar RGT family search

## Decision

Use Russell and Lara's published low-altitude 328-cycle Orbit C as the next
continuation seed. Do not spend more optimization budget on the tested
KAT-perilune 73/95-cycle reconstructions or on published eccentric Orbit B for
this tether architecture.

Orbit C is not yet a promoted design. It is the first seed to combine four
correctionless months of retracted safety, frequent KAT access, and useful
tip-transfer costs in the same high-fidelity run.

## Model and evidence layers

The trade keeps five different quantities separate:

1. **Orbit state and force model.** The Russell-Lara Table 2 six-state vector
   is converted from the published Moon-fixed LU/TU coordinates into J2000
   with a SPICE six-state transform. The validation force model is
   GRGM1200B degree/order 50 with DE440 Earth, Sun, and lunar orientation.
2. **Correctionless safety.** The hub propagates uncontrolled for four lunar
   sidereal months. The retracted system uses a 10 km radial envelope and must
   clear the global LOLA 10.78 km high point plus 5 km margin.
3. **Deployed operations.** A tether may be deployed only at a KAT window
   whose modeled nadir tip clears the same global terrain-plus-margin
   envelope. This is not permission to leave the tether deployed through the
   orbit's absolute low point.
4. **Terminal service.** Capture and release are separate two-impulse Lambert
   transfers between a 1 km terminal carrier and the rigid nadir tip. A
   bidirectional window passes only when both directions meet the cap.
5. **Packet and orbit control.** Fixed-rail packet rendezvous and hub
   stationkeeping are separate propulsion ledgers. A geometric overflight is
   not counted as either one.

The source model is not silently treated as the validation model. Russell and
Lara used LP150Q 50x50 plus a circular Earth-Moon RTBP; the repository uses
GRGM1200B and DE440. Their paper explicitly reports that Table 2 states were
applied in the IAU Moon-fixed frame for its ephemeris tests and that Orbit B
lost exact RGT closure in that model.

## Four-month results

| Quantity | Orbit B, 180 km tip | Orbit B, best long-tip screen | Orbit C, selected screen |
|---|---:|---:|---:|
| Cycles per published period | 73 | 73 | 328 |
| Initial osculating altitude range, km | 569–5,949 | same | 85–164 |
| Four-month hub altitude range, km | 290–6,245 | same | 73–174 |
| Impact | no | no | no |
| KAT passages inside 250 km | 36 | 36 | 122 |
| Tether length / tip speed | 180 km / 1.901 km/s | 1,300 km / 1.375 km/s | 70 km / 1.5 km/s |
| Tip acceleration | 20.1 m/s² | 1.45 m/s² | 32.14 m/s² |
| Complete windows below 750 m/s | 0 | 0 | **33** |
| Directional events below 750 m/s | 0 | 2 captures | **33 releases + 34 captures** |
| Complete-window terminal Δv P50 / P95 | 3,444 / 4,045 m/s | 1,222 / 1,447 m/s | **738 / 923 m/s** |
| Minimum verified deployed-window clearance | n/a | 0.69 km | **41.49 km** |
| Four-month retracted clearance | 264.28 km | 264.28 km | **47.54 km** |

Orbit C's 70 km tether would miss the global clearance gate by 12.46 km if it
were left deployed through the absolute low point. That is not the operating
case credited here. The event grid retracts between operations and only counts
the 61 close KAT passages with positive deployed-window clearance; 33 of those
support complete service below 750 m/s.

## Contrast with direct lunar capture/departure

For Orbit C's initial osculating apsides and a Moon-relative transfer excess
speed of 0.8 km/s:

- ideal direct lunar capture or departure: **796.24 m/s one way**;
- ideal direct capture plus departure: **1,592.49 m/s round trip**;
- selected tether complete-window terminal P50: **738.14 m/s**, 58.10 m/s
  below the direct one-way burn;
- selected tether complete-window terminal P95: **923.12 m/s**, 126.87 m/s
  above the direct one-way burn.

These numbers are trajectory interfaces, not vehicle propellant-optimal mass
results. The tether number is the terminal carrier's two-impulse total and
does not yet include flexible capture, reel work, momentum reset, navigation
reserve, or missed-capture disposal. The direct burn is ideal impulsive Δv and
does not include finite-burn loss or reserve.

## Closure and stationkeeping evidence

After one published 27.3541 day period in the degree-50 DE440 validation
model, Orbit C misses its initial Moon-fixed state by **21.44 km and 10.65
m/s**. The four-month trajectory remains safely bounded and visits KAT in all
four months, but that does not prove a repeat orbit or establish a
stationkeeping budget.

A naive reset of only the 10.65 m/s velocity mismatch once per published
period would scale to about 142 m/s/year. This is a diagnostic, not a budget:
it does not remove the 21.44 km position error, optimize burn placement, or
include the state-transition sensitivity. A bounded local finite-difference
corrector was stopped because repeated 328-revolution Jacobian propagations
were computationally disproportionate even at degree 10. No value from that
unfinished solve is used.

## Packet-to-hub evidence

The completed one-month fixed-rail screen used a six-hour launch-phase grid,
five muzzle-speed samples, and four flight-time samples against the numerical
Orbit C hub ephemeris. Its best nominal solution required:

- 1.7687 km/s mass-driver muzzle speed;
- 514.19 m/s packet correction;
- 647.40 m/s terminal velocity match;
- **1,161.59 m/s total onboard packet Δv**.

The nominal point-mass arc clears the spherical surface, but missed-shot
disposition is unverified. A one-hour widened brute-force refinement exceeded
the stopping-time rule and was terminated without writing or promoting a
partial result. The completed coarse result therefore remains the current
screening bound, not a final optimum.

## Next solver, objectives, and stopping rules

The next run should follow the published family-generation method rather than
resume free-form orbital-element guessing:

1. Integrate the state-transition matrix with the trajectory and reproduce the
   Russell-Lara full-state, event-terminated differential correction in the
   source model as a regression test.
2. Homotopy the converged state through gravity and ephemeris layers:
   LP150Q/RTBP → GRGM1200B/RTBP → GRGM1200B/DE440, using sparse multiple
   shooting and SVD at each step.
3. Continue the 328-cycle family in the Jacobi-like family parameter and epoch,
   retaining only states that satisfy all of: four-month retracted clearance,
   positive deployed-window clearance, no impact, and KAT access in every
   month.
4. Optimize a Pareto vector rather than a single score:
   complete windows under 500/750 m/s; terminal P50/P95; ideal lunar-interface
   Δv; solved stationkeeping Δv/year; packet correction plus terminal Δv;
   minimum retracted/deployed clearance; and maximum access gap.
5. Around only the best packet basins, replace brute force with a continuous
   launch-time/speed/flight-time optimizer and a full-force packet arc. Add
   rail azimuth/elevation as design variables and require a safe missed-shot
   footprint.

Stop a family branch when any of the following holds: impact or negative
retracted clearance; no KAT month coverage; no complete sub-750 m/s windows;
stationkeeping above the direct-interface alternative after comparable
reserve assumptions; three continuation steps without Pareto improvement; or
failure to converge both node continuity and an independently propagated
continuous return.

## Promotion blockers and omission checks

No candidate is promoted until all of the following are affirmative:

- variational multiple-shooting convergence and independent continuous
  closure;
- four-month degree-50 retracted safety at the selected epoch;
- reel-rate, detection, decision, and settling-time abort margin;
- both proximal and distal severance trajectories;
- flexible-tether capture loads, spin recovery, and momentum bookkeeping;
- finite-burn navigation dispersions for terminal carriers;
- full-force packet rendezvous and safe missed-shot disposition;
- gravity-degree, ephemeris-epoch, and terrain-corridor sensitivity.

Primary literature: Russell and Lara, “Long-Lifetime Lunar Repeat Ground
Track Orbits,” *Journal of Guidance, Control, and Dynamics* 30(4), 2007,
[doi:10.2514/1.27104](https://doi.org/10.2514/1.27104); public preprint record,
[NASA NTRS 20060051524](https://ntrs.nasa.gov/search.jsp?R=20060051524).

