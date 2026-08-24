# Single-site lunar mass-driver and tether-orbit optimization specification

## Purpose and governing correction

The governing system objective is **lifecycle Earth-origin mass delivered
through the declared reference LEO boundary**, not an unweighted sum of
capture and terminal Δv. Report initial EMLEO and recurring EMLEO/year
separately, then evaluate `initial + operating life × recurring`. Component
Δv is converted through its actual vehicle, specific impulse, stage dry mass,
reserve, replacement, and propellant provenance before it affects rank.

The architecture contains **one surface mass driver**, not a network of launch
sites. Every candidate solution therefore owns exactly one fixed surface site
and one fixed approximately 11 km track. An optimizer may choose that site and
track orientation, but it may not combine favorable passages from different
locations. Every counted event must return to the same surveyed asset.

The current architecture branch chooses a single **far-side**, near-equatorial
site near the repeatedly favorable DARE periselene region and orients the one
mass driver to reduce packet-to-hub targeting burden. The published DARE-like
50 x 125 km solution near longitude 180 degrees is the orbit anchor; the exact
published state must be reproduced before the optimizer receives permission to
extend that orbit family.

The earlier near-side requirement and its literature-derived candidate set are
retained as a comparison branch in
[`nearside_mass_driver_literature_review.md`](nearside_mass_driver_literature_review.md).
They are not the governing site constraint for the current far-side baseline.
The cargo flows and operating sequence are defined in
[`lunar_tether_operating_concept.md`](lunar_tether_operating_concept.md).

## Typed design variables

The optimizer must keep variables from different physical layers distinct.

### 1. Fixed surface asset

- site latitude and longitude;
- track azimuth and, if allowed, a fixed mean elevation angle;
- usable accelerated length, nominally at least 11 km;
- longitudinal grade profile, cross-slope, and vertical curvature;
- allowed cut, fill, bridging, pylon, trench, and alignment tolerances;
- lateral construction and maintenance corridor;
- downrange exclusion, abort, and missed-shot corridor;
- local terrain elevation and uncertainty in the lunar reference frame;
- illumination, thermal environment, communications visibility, and access;
- proximity to feedstock, processing, power, storage, and maintenance assets.

The initial search assumes a fixed rail. Azimuth or elevation steering must be
introduced as explicit hardware—with its mass, alignment accuracy, power, and
failure modes—not granted numerically for free.

### 2. Hub-orbit family and phase

- published or continued orbit family and cycle count;
- direct/retrograde and ascending/descending family branch;
- family continuation parameter, such as the Jacobi-like integral;
- epoch and phase within the lunar ephemeris;
- complete initial Cartesian state;
- perilune altitude and lunar latitude/longitude of perilune;
- apsidal and nodal orientation;
- ground-track repeat period and passage sequence over the one site.

The present architecture anchor is the DARE-like far-side frozen solution. The
Russell-Lara 328-cycle Orbit C family remains a comparison branch and should be
continued in the complete state rather than reconstructed from semimajor axis,
eccentricity, and inclination alone.

### 3. Tether and exchange system

- deployed hub-to-tip arm length from the shortest feasible design through an
  upper cap of 200 km, and the retracted radial envelope;
- nominal tip clearance down to 5 km above the surveyed local terrain/flex
  envelope; five kilometres above a reference sphere is not clearance proof;
- tip speed, spin direction, and acceleration;
- deployment and reel schedule around each usable passage;
- capture/release flight time and terminal-carrier state;
- capture mass, permissible relative velocity, and error box;
- surface-hopper six-degree-of-freedom capture state, compliant stroke, load
  ramp, and peak force/jerk at the accelerated endpoint;
- downbound and upbound wet mass, soft-capture overlap, and any temporary
  double-load state;
- hub/counterweight mass ratio and post-capture momentum state;
- momentum recovery method, energy, propellant, and recovery time;
- safe proximal and distal severance states.

### 4. Packet flight and operations

- muzzle speed and its permitted adjustment range;
- launch time within each repeat window;
- packet mass, dry hardware, payload fraction, and propulsion system;
- correction-burn time and vector;
- terminal match state at the hub or receiving vehicle;
- navigation and launch dispersions;
- missed-shot trajectory and disposal outcome;
- loading, launch reset, and maximum sustainable cadence.

Mass-driver packet rendezvous with the hub and surface-hopper rendezvous with
the tether tip are separate interfaces. The current architecture does not use a
direct mass-driver-to-tip handoff. Their Δv, loads, risks, and event counts must
not be combined or double-counted.

## Hard gates—never traded for score

A candidate receives no ranking score until all applicable gates pass.

### Surface and track

- the site lies in the declared far-side DARE-periselene search corridor in the
  stated lunar reference frame;
- relay visibility, occultation, local terrain mask, and link margin pass the
  communications requirement; direct Earth visibility is not assumed;
- one continuous 11 km alignment satisfies grade, cross-slope, curvature, and
  construction-corridor limits;
- local DEM resolution and uncertainty are adequate for the current design
  phase;
- no unmitigated crater, boulder, scarp, shadow, or line-of-fire obstruction;
- nominal launches and defined abort/missed-shot cases respect the exclusion
  corridor;
- the fixed track azimuth/elevation can serve every counted packet window.

### Orbit and correctionless safety

- complete force-model integration succeeds without impact;
- the retracted system clears the global terrain-plus-margin envelope for at
  least four correctionless lunar months;
- the minimum altitude and clearance are positive under gravity-degree,
  ephemeris-epoch, initial-state, and navigation sensitivities;
- exact ground-track closure is not required, but cumulative track-normal
  drift over the four-month campaign must fit within a separately declared
  packet correction allocation;
- every month in the four-month interval has at least one usable return to the
  same site;
- independent continuous propagation confirms any multiple-shooting solution
  that is claimed to be periodic.

### Deployed tether operations

- local terrain plus uncertainty and engineering margin are cleared throughout
  each deployment/retraction interval, not merely at the nominal exchange;
- retrieval time closes with detection, decision, reel, settling, and time
  reserve included;
- tip acceleration and structural-load caps pass;
- both capture and release trajectories clear terrain;
- proximal and distal severance outcomes are safe;
- the surface hopper can establish soft capture, transfer load, and divert on a
  miss without an uncertified full double-payload load at the endpoint;
- flexible response and capture-error limits eventually pass before promotion.

### Packet and control

- the packet follows the one fixed track state at launch;
- nominal packet coast and correction arcs clear terrain;
- position and velocity rendezvous both close;
- off-nominal launch and missed-shot outcomes are safe;
- hub orbit control converges with executable finite burns and reserves;
- capture momentum and tether reset do not exceed control authority or cadence.

## Quantities to calculate for every passing candidate

### Productive service

- complete bidirectional exchange windows in four months under 500 and 750
  m/s terminal-carrier Δv;
- release count and capture count separately;
- packet-to-hub rendezvous count under selected onboard propellant caps;
- intersection count: windows in which the surface, packet, hub, and tether
  timelines all close;
- maximum, P95, and median wait between complete service windows;
- net delivered payload tonnes per lunar month and per year;
- maximum sustainable cadence after reel, tether reset, packet loading, hub
  control, and maintenance downtime.

### Propulsion and propellant

- packet correction and terminal-match Δv, separately and total;
- terminal-carrier capture and release Δv, separately and total;
- hub stationkeeping Δv and propellant;
- tether momentum-recovery propellant, if used;
- abort, disposal, and navigation-reserve allocations;
- direct chemical lunar capture/departure Δv and propellant for the same
  payload service as the comparison baseline;
- total propellant by source, type, vehicle, event, four-month campaign, and
  delivered payload tonne.

Total propellant is an excellent gut check only when the denominator and
boundary are fixed. The primary propellant metric should be

\[
m_{p,\mathrm{system}} / m_{\mathrm{net\ delivered}},
\]

with identical payload, cadence, reserve, and accounting boundaries for every
candidate. Also report total campaign propellant so a low-throughput design
cannot appear superior merely by doing less work.

Δv alone is not sufficient because different burns use different propulsion
systems, specific impulses, dry masses, staging, and reserve rules. Propellant
must be calculated through the rocket equation for each actual carrier. Mass-
driver muzzle energy and tether reel/momentum energy are reported separately;
they must not be mislabeled as zero-cost because they consume no propellant.

### Earth-origin mass through LEO

- initial tether, hub, receiver, power, propulsion, reel, carrier, depot, and
  ISRU equipment EMLEO;
- recurring Earth-origin propellant by vehicle and operation;
- recurring thruster, tether, carrier, avionics, and plant replacement EMLEO;
- lunar propellant demand and the production/transport capacity that supplies
  it, kept outside EMLEO but never treated as unconstrained;
- annual inbound capture-stage and terminal-carrier EMLEO;
- lifecycle EMLEO at declared 5/10/20-year horizons and the crossover year
  against direct propulsive alternatives;
- lifecycle EMLEO per net useful tonne delivered to the surface.

Imported xenon/krypton, lunar-oxygen electric propulsion, and chemical
lunar-oxygen/Earth-fuel momentum reset are separate provenance cases. Electric
stationkeeping receives no credit until thrust-time, power, life, and
momentum-reset authority close.

### Energy and power

- mass-driver kinetic energy per packet and wall-plug energy after efficiency;
- peak driver power, recharge time, and storage mass;
- tether deployment/retraction and momentum-reset energy;
- communications, tracking, processing, and thermal loads;
- energy per net delivered tonne and peak coincident power.

### Safety and robustness margins

- minimum retracted clearance over four months;
- minimum deployed clearance and time to violation;
- minimum packet-arc altitude and missed-shot footprint clearance;
- burn authority and reel-time margins;
- Monte Carlo success probability under launch, navigation, ephemeris, and
  capture dispersions;
- sensitivity to gravity degree, epoch, site-location error, DEM error, and
  component outage;
- cumulative track-normal and along-track drift, kept separate, with the
  packet delta-v equivalent of the track-normal component;
- safe-stop state after loss of driver, reel, tether spin control, or one of
  the redundant hub maneuvering systems.

### Surface constructability and logistics

- maximum and RMS longitudinal grade and cross-slope;
- maximum vertical curvature and required rail support adjustment;
- cut/fill volume, largest bridge/pylon span, and estimated construction mass;
- terrain roughness at progressively finer DEM scales;
- feedstock haul distance and elevation change;
- power-transmission and communications distance;
- illumination/thermal duty cycle and dust environment;
- accessibility for construction, inspection, repair, and replacement.

Global SLDEM2015 slope data are suitable for first-pass screening at roughly
60 m/pixel near the equator, giving about 180 samples along an 11 km alignment.
Final certification requires higher-resolution stereo/LOLA products and local
survey data. Dataset precedent: [NASA SLDEM2015](https://pgda.gsfc.nasa.gov/products/54)
and [global slope/azimuth products](https://pgda.gsfc.nasa.gov/products/67).

## Recommended decision method

### Step 1: preserve the Pareto frontier

Do not begin with a single weighted score. Preserve every nondominated
candidate across at least these primary axes:

1. complete service events per four months;
2. maximum complete-window gap;
3. initial EMLEO;
4. recurring EMLEO per year;
5. lifecycle EMLEO per net delivered tonne at the declared horizon;
6. lunar propellant and energy capacity demand per net delivered tonne;
7. solved hub-control thrust-time and Δv per year;
8. minimum safety/abort margin;
9. surface construction burden.

This exposes whether a weight choice is hiding a real architecture trade.

### Step 2: use a transparent 100-point down-selection score

After all hard gates pass, use the following provisional score to order the
Pareto set for expensive follow-on analysis:

| Component | Weight | Contents |
|---|---:|---|
| Productive service | 25 | complete-window count, net throughput, maximum gap |
| Lifecycle EMLEO | 25 | initial, recurring, replacement, and horizon-normalized EMLEO |
| Operational robustness | 15 | dispersion success, epoch/gravity sensitivity, control/reel authority |
| Orbit and access quality | 15 | stationkeeping, closure, regularity, same-site month coverage |
| Surface constructability | 10 | grade, curvature, earthwork, access, infrastructure distance |
| Lunar resource burden | 5 | lunar propellant, production, storage, and hub-delivery demand |
| Energy and peak power | 5 | driver/reel energy per tonne, peak power, recharge margin |

Safety compliance itself has no positive weight because it is mandatory.
Additional clearance, abort time, and control authority appear in operational
robustness only after the safety gates pass.

For each scored metric, define an auditable good and bad anchor before viewing
the final candidates. A minimizing metric uses

\[
u(x)=\operatorname{clip}\left(\frac{x_{bad}-x}{x_{bad}-x_{good}},0,1\right),
\]

and a maximizing metric reverses the numerator. The component score is the
weighted mean of its utilities. Store the anchors and weights in the run
manifest and always publish the raw metrics next to the score.

Initial anchors should be set from explicit requirements or comparison
architectures, not from whichever candidate happens to win. In particular:

- propellant anchors should use the direct chemical architecture for the same
  net service and campaign as the `bad/reference` boundary;
- throughput anchors should use the required annual delivered mass and maximum
  acceptable wait, not raw orbit-cycle count;
- construction anchors should follow an explicit allowable earthwork and
  support-system concept;
- robustness anchors should use required Monte Carlo success probability and
  minimum control/abort margins.

### Step 3: mandatory gut-check table

Every shortlisted candidate must show, on one line:

- net delivered tonnes/year;
- complete events/year and maximum gap;
- initial EMLEO, recurring EMLEO/year, selected-horizon lifecycle EMLEO, and
  lifecycle EMLEO/net delivered tonne;
- total propellant/year and propellant/net tonne;
- direct-chemical baseline propellant for identical service;
- packet, terminal carrier, hub control, momentum reset, and reserve shares;
- driver/reel energy per tonne and peak power;
- four-month retracted and minimum deployed clearance;
- track grade/curvature and construction burden;
- score, rank, and Pareto status.

If the weighted score ranks a candidate above another while its total
propellant, throughput, safety margin, and construction burden are all worse,
the scoring implementation or accounting boundary is wrong.

## Search sequence

1. Reconstruct and reproduce the exact published DARE full state, force model,
   epoch, and far-side periselene behavior. Do not extend the orbit family from
   a merely similar element seed.
2. Within the reproduced DARE stability neighborhood, screen terrain-feasible
   approximately 11 km far-side line segments and relay geometry. Search the
   site and track azimuth jointly rather than prescribing an exact facility
   coordinate first.
3. Propagate each orbit/site pair and retain only candidates whose four-month
   target drift fits the declared packet and tip-intercept correction boxes.
4. Reject candidates lacking four-month retracted safety or same-site monthly
   coverage.
5. Solve rigid-tip and hopper capture/load-transfer geometry and deployment
   clearance at every passage.
6. Solve fixed-track packet targeting only for surviving orbit/site pairs.
7. Solve hub stationkeeping and capture momentum recovery.
8. Evaluate terrain at higher resolution and run launch/capture dispersion
   Monte Carlo only on the Pareto set.
9. Apply the scalar score only to prioritize the surviving Pareto candidates
   for flexible-tether, structural, and detailed surface engineering.

## Falsification and stopping rules

- Do not count events from more than one surface location.
- Do not rotate the fixed track between events unless steering hardware is in
  the candidate mass and reliability model.
- Do not use a geometric passage as a packet rendezvous or tether capture.
- Do not use successful packet-to-hub docking as evidence that the surface
  hopper can capture the tip at load.
- Do not use terminal Δv as a proxy for propellant without the vehicle state
  and specific impulse.
- Do not omit mass-driver/reel energy because it is not propellant.
- Stop an orbit/site branch after three continuation steps without Pareto
  improvement, or immediately on impact, negative retracted clearance, absent
  monthly site coverage, unsafe missed shots, or non-converged control.
- Reopen a rejected branch only when a stated physical assumption changes,
  such as allowable track grading, propulsion performance, or tether design.

Mass-driver trajectory precedent explicitly treats launch-site location,
arrival dispersion, launch errors, and catcher targeting as coupled variables:
[Heppenheimer and Kaplan, NASA NTRS 19770047055](https://ntrs.nasa.gov/citations/19770047055).
The provisional drift-cost screen and Orbit C experiment are documented in
[`groundtrack_drift_experiment.md`](groundtrack_drift_experiment.md).
