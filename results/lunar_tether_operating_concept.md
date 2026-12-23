# Lunar cargo-tether operating concept and safety hierarchy

> **Branch status:** Superseded as the governing baseline. The launch site has
> moved to the near side to serve an Earth-Moon L1 hub, and the tether is now
> optional; see [`l1_industry.md`](l1_industry.md). This document still governs
> the far-side tether comparison branch.

## Governing architecture

This document is the architecture-level source of truth for the current lunar
tether branch. Numerical result files may evaluate other sites and orbit
families, but they do not silently replace this operating concept.

- The system is cargo-only. Crew use a separate propulsive transportation
  system and do not ride the momentum-exchange tether.
- One fixed approximately 11 km lunar mass driver launches packets from a
  far-side site toward a low-lunar-orbit hub or staging node. The current orbit
  anchor is the published DARE-like 50 x 125 km, near-equatorial frozen-orbit
  solution with periselene near far-side longitude 180 degrees.
- Mass-driver packets rendezvous sedately with the hub or, preferably, a depot
  or receiving vehicle attached to the hub. They do not directly catch the
  rotating tether tip.
- Reusable packet flight modules, equipment, or other downbound hardware move
  from the hub toward the tether endpoint for delivery toward the surface.
- A separate lunar surface exchange stream brings LOX, products, or ordinary
  lunar ballast to the endpoint. That upbound mass must rendezvous with and be
  captured by the moving tip.
- Ordinary equipment exchange is wet-mass neutral at the endpoint:

  \[
  m_{up,\,wet} \simeq m_{down,\,wet}.
  \]

  Wet mass includes payload, carrier or hopper hardware that remains attached,
  terminal propellant, and capture hardware. Equal payload mass alone does not
  close the exchange. A separate **net surface-pickup reset mode** intentionally
  violates this equality: lunar cargo moves from the surface to the hub and
  remains there for loading into a propulsively departing shuttle. An equal
  downbound mass would cancel that reset credit.
- The baseline tether has a fixed nominal operating length and spins in the
  orbital plane. It retains limited partial safety-retraction capability, but does not
  depend on long, independently variable arms for routine operation. A tilted
  spin plane remains a research branch until its three-dimensional dynamics
  and fault containment are demonstrated.
- The leading cislunar-transfer branch is geometrically asymmetric: a nominal
  45 km surface arm and an approximately 21.3 km upper transfer arm at the
  0.8 km/s arrival reference. Lunar-derived dumb mass may balance the shorter
  arm, but the full tapered-cable, facility, carriage, and payload first moment
  must place the instantaneous rotation center at the system center of mass.
  The leading transition uses a climbing hub plus differential arm reeling to
  move between unloaded-catch and loaded-transfer geometries. A movable ballast
  carriage is an alternate actuator. A same-mass dummy is not credited unless
  its release trajectory or full double-load transition is certified.

The architecture therefore has three intentionally separate rendezvous problems:

1. fixed-rail packet to hub/depot, with modest terminal acceleration and a
   potentially long phasing interval; and
2. surface hopper or exchange mass to rotating tip, with near-zero desired
   relative velocity but high endpoint acceleration and a short capture window;
   and
3. an Earth-arriving empty shuttle or other all-up object of approximately
   40 t or less to an upper transfer port, with hyperbolic state matching, a
   several-second grapple window, and a collision-safe clean-miss trajectory on
   which loss of the uncrewed object is accepted. A loaded approximately 540 t
   shuttle is not a baseline rotating-port event.

## Upper cislunar shuttle port

At the 0.8 km/s Moon-relative arrival reference, a port approximately 21.3 km
above the hub is about 71.3 km above the lunar reference surface, moves at
approximately 2.462 km/s, and has about 3.0 g of rotational acceleration. It
can ideally replace the approximately 802 m/s chemical DARE insertion burn for
a matched empty shuttle or modular object. The baseline does not use it to
throw a loaded shuttle; loaded departure is propulsive or uses a separately
traded tug/assist. Slower and faster transfer energies require different
working radii, so an adjustable grapple carriage competes with a permanently
short arm.

Large depots and processing facilities remain at the hub. The accelerated port
carries only the capture/release hardware, local navigation, a compliant or
low-tension payout mechanism, and the carriage needed to bring a captured
object inward. The current structural reference is a 40 t all-up upper object,
a 10 t lower exchanged packet/terminal before its tether-side interface, and
lunar dumb balance mass. Exchange objects are excluded from resident capital
after their supporting structure has been sized. The 10 t lower limit is a
target pending bottom-up design; the earlier 100 t hopper was an unsupported
sensitivity, not a requirement.

The structural reference containing a 40 t upper object is a loaded state, not
the pre-capture geometry. Before arrival, the climbing hub and differential
reel place the unloaded rotor into a separately certified catch state computed
from its actual center of mass. Capture then causes a real COM/orbit step; the
hub/reel controller must contain that transient and reconfigure as the carriage
moves the object inward. Applying the loaded geometry while the upper object is
missing and the lower design object remains supported produces a roughly
6.7 km rotor-only COM offset in the one-variable analytic screen. The coupled
sequential ready state removes both exchange objects and therefore has a
different offset.
A same-mass dummy would avoid that unloaded state but creates a roughly 4.1 km
opposite offset if both masses become supported, so it receives no baseline
credit.

A direct TLI gives one uncrewed object one nominal lunar-perilune catch even
though the DARE hub revisits perilune roughly every 116.6 minutes. The baseline
accepts loss of the arriving object after a clean miss and does not carry a full
chemical lunar-capture contingency. The mandatory outcomes are:

1. a clean nominal upper-port capture;
2. a clean miss whose complete dispersion clears the Moon, tether, facility,
   and protected lunar assets, even if the object is lost; and
3. a contained partial-capture failure such as rebound, lanyard contact, or a
   single-point latch.

A free return, bound rescue, or Earth recovery may be traded later to improve
asset availability, but receives no baseline mass or reliability credit. A
bound rescue orbit is not automatically another nominal tether attempt because
it returns more slowly than the hyperbolic-matched port. Optional two-body
diagnostics are in
[`dare_shuttle_architecture.md`](dare_shuttle_architecture.md).

Upper-port utilization is governed by a common event queue. Empty-shuttle
captures, inbound cargo modules, any outbound modules, inspection, and reset
all consume opportunities. Parametric every-pass, daily, and weekly rows are
sensitivities until calendar-aware transfers to separate phased-LEO,
MEO-transfer, and GTO interfaces are solved.

The preliminary coupled screen now separates exchanged objects from resident
capital and conservatively permits one independently certified event per DARE
pass. Because one upper capture requires two lower pickups, this rule limits
upper captures to one per three passes even when a one-orbit energy-reset plant
is installed. Multiple events in one passage receive no throughput credit
until their guidance, balance, and failure independence are demonstrated.

Three quasi-static balance allocations are carried forward. Under the declared
reference mass coefficients, reel-dominant balance adds 16.85 t of mobile
ballast and needs a maximum 3.90 km rotor-only equivalent balance-node shift;
hybrid adds 28.08 t and needs 2.11 km; ballast-dominant adds 33.69 t and needs
0.74 km.
The corresponding resident rotating-capital proxies are 162.8, 190.1, and
219.0 t. These are iterative architecture screens, not qualified mechanism
masses or time-domain dynamic results.

Daily reset requires 0.436 MW average mechanical conversion for the 37.69 GJ
residual. With the explicit reference assumptions of 90% conversion, 75% use
of recovered electricity, 500 W/m2 net radiator rejection, and provisional
specific masses, the central power proxy is 13.8 t with 284 m2 of radiator.
The coefficients are exposed in the DARE manifest and must be replaced by
sourced hardware ranges before promotion.

## What "capture at 6 g" means

The incoming surface mass does not nominally hit the tip at 6 g of relative
deceleration. It matches the tip's six-dimensional position and velocity state,
then becomes part of an endpoint that is already accelerating around the hub.
For the provisional DARE-periselene example with a 50 km hub altitude, a 45 km
radial arm, and a 5 km lowest tip altitude, the endpoint values are approximately
1.67 km/s tip speed and 6.3 g centripetal acceleration.

That distinction does not make capture easy. Once load transfer begins, every
tonne added to the endpoint contributes about 62 kN of steady radial load before
capture shock, tether elasticity, guidance error, or bending is included. Near
the bottom of the tip trajectory, the local height change is approximately

\[
\Delta h \simeq \tfrac12 a_{tip}t^2.
\]

At 6.3 g the tip moves about 1 m above its minimum in 0.18 s and 10 m in 0.57 s.
Those are useful scale estimates, not a capture-envelope proof. Instrumentation
and precise guidance improve reliability, but they do not replace compliant
capture stroke, load-path design, abort authority, or flexible-tether analysis.

A free hopper can match the endpoint's position and velocity at one instant but
cannot remain beside it without thrust. Including approximately 1.62 m/s2 of
downward lunar gravity, following the endpoint near the bottom requires about
63.5 kN of upward thrust per tonne of hopper mass, equivalent to 6.5 Earth g of
thrust-to-mass. If the hopper instead remains ballistic while a capture line
takes up the relative motion, the ideal local separation from the circular tip
path grows approximately as follows:

| Load-acquisition time | Ballistic-to-tip separation | Ideal 450 s-Isp powered-match propellant |
|---:|---:|---:|
| 0.1 s | 0.32 m | 0.14% of matched mass |
| 0.2 s | 1.27 m | 0.29% |
| 0.5 s | 7.9 m | 0.72% |
| 1.0 s | 31.7 m | 1.43% |

The propellant fraction is not the likely first problem; engine thrust-to-mass,
six-g cargo structure, tether stroke, latch timing, and peak transient load are.
The powered-landing analogy is therefore useful for navigation and commit/abort
logic, but it is not evidence that this accelerated capture interface is easy.

The tip interface is not promoted until all of the following are demonstrated:

- a six-degree-of-freedom position, velocity, attitude, and timing capture box;
- coupled hopper-guidance and flexible-tether Monte Carlo performance;
- peak force, jerk, bending, latch rebound, and load-ramp limits;
- a missed-capture trajectory that clears the tether, surface, and facility;
- capture-abort authority after the last safe commit point;
- endpoint and tether sizing for every permitted overlap state; and
- repeatable inspection, reset, and fault-detection at the required cadence.

## Preferred surface exchange sequence

The preferred sequence is **soft-capture before release, but not full double-load
before release**:

1. The downbound empty module or equipment package is secured to the tether
   endpoint. The endpoint is phased for the certified local exchange corridor.
2. A reusable surface hopper rises early, acquires the endpoint, and targets a
   ballistic state match at the planned contact instant. The hopper may
   aggregate several small returned modules or surface cargo lots, but the
   mass attached to the tether endpoint is limited by the certified lower-end
   structural case. A large surface hopper does not imply a large permanent
   tether terminal.
3. A long-stroke capture line or end effector makes soft capture. A short
   high-thrust pulse may reduce the required stroke, but sustained endpoint
   tracking is not assumed. Capture confirmation and abort logic must operate
   inside the sub-second-to-seconds geometry above.
4. The exchange mechanism transfers load progressively: the downbound item is
   accepted and supported by the hopper as the upbound item's tensile load is
   ramped onto the tether. A two-berth end effector or exchange frame is the
   leading topology because it permits continuous positive retention. The
   permitted capture stroke and hopper thrust are explicit trade variables.
5. Hard capture of the upbound mass is confirmed before the hopper releases it.
   The downbound mass separates only after its receiving latch and load path are
   confirmed.
6. The hopper diverts from the tether corridor and returns the recovered packet
   modules or equipment to the far-side facility. The tether retracts or returns
   to its non-operating configuration and the hub closes the signed momentum,
   energy, and mass ledgers before another event.

If the incoming full mass is allowed to become fully tether-supported before
the outgoing mass unloads, the endpoint briefly carries roughly twice the
reference payload. That can be a valid make-before-break design, but the tether,
endpoint, and spin controller must be sized for the double-load case. It is not
credited by default. The preferred design uses a verified soft-capture overlap
and an approximately constant-load transfer.

A hopper that collects several returned modules can reduce powered hop cadence,
but it creates inventory and common-cause consequences. The trade must expose
hopper payload, number of modules per trip, loiter reserve, missed-event divert,
turnaround time, and the loss of one aggregated load. It should compare at least
one-module, several-module, and maximum-capacity cases rather than assuming that
the largest hopper is best.

## Net surface-pickup reset sequence

Ordinary wet-mass-neutral exchange does not reset an upper capture. For the
40 t upper reference, the analytic signed ledger instead calls for about
19.61 t of **net** lunar cargo to move from the surface to the hub. At the 10 t
lower handled-mass limit this is two approximately 9.81 t pickup events. The
mass stays at the hub boundary and may later become payload or propellant in
the independently propulsive loaded shuttle departure.

The two pickups cancel the upper capture's signed angular momentum in the
two-body ledger but remove only about 28.84 GJ of its 66.53 GJ energy increment.
The remaining 37.69 GJ must be converted, used, stored, or rejected. Closing it
within one 116.6-minute hub orbit requires about 5.39 MW average mechanical
power before conversion loss and thermal sizing.

These pickups change lower-end mass and may not assume a simultaneous upper
event. The movable ballast, climbing-hub, or differential-reel controller must
contain the intermediate first moment after upper capture only, lower pickup
only, clean miss, and every allowed event ordering. If equal downbound mass is
exchanged during a pickup, its opposing ledger contribution must be included;
the event then provides less or no net reset.

## Orbit and clearance policy

The published DARE solution is the baseline orbit anchor because its natural
far-side periselene locking is the reason to accept a far-side facility. The
simple repository experiment that raised DARE apolune did not preserve that
locking. Orbit changes outside the published neighborhood are therefore not
credited until the exact DARE state is reproduced and a numerical continuation
passes the same force-model and duration gates.

The 15.78 km value used in the repository is not a claim that every deployed tip
must remain 15.78 km above local terrain. It is the sum of the 10.78 km global
LOLA high-point envelope above the 1,737.4 km reference radius and a separate
5 km engineering reserve. It is used for an orientation-independent partially
retracted safe-haven test:

\[
r_{hub,min}-L_{retracted}-R_{Moon} \ge 15.78\ \mathrm{km}
\]

for four correctionless lunar months. Scheduled deployed operation instead
uses the actual local terrain corridor, tether shape, navigation uncertainty,
and an explicit event reserve. This split permits lower operational tip
clearance without pretending that the deployed geometry is globally passive.

At a nominal 50 km minimum hub altitude, the formula permits 34.22 km of radial
extension. The 45 km lower arm therefore needs at least 10.78 km of clearance-
driven reel stroke; the 21.28 km upper arm already fits inside the nominal
envelope. This is not full reeling. The certified stroke must be recomputed from
the dispersed minimum hub altitude, and its changing balance, spin, brake
energy, power, thermal load, and one-sided jam states remain open.

## Layered fault containment

Reliability claims must be attached to functions, not merely to a count of
boxes. The intended hierarchy is:

1. **Nominal:** redundant hub orbit-control strings keep the orbit inside its
   certified control box; the tether is deployed only for scheduled exchanges.
2. **Degraded control:** loss of one maneuvering string stops exchange
   operations. The surviving string maintains the control box while the tether
   is returned to the safe configuration.
3. **Loss of orbital-control function:** if maneuvering authority is no longer
   available, the reels pull only the required arm length inside the four-month
   correctionless safe-haven envelope.
4. **Compounded control-plus-reel failure:** if orbital-control recovery and the
   commanded safe retraction are both unavailable, redundant severance is the
   last-resort containment action. Both resulting fragment trajectories and
   uncertainty footprints must be certified in advance.

Severance is therefore not a routine response and is not evidence that nominal
clearance is safe. It is a mitigation invoked only after the preceding
protective functions have failed. A fault-tree model must state whether a
"failure" means loss of one component, one redundant string, or an entire
protective function; otherwise statements such as "two independent failures"
cannot be audited.

## Verification sequence

1. Replace the quasi-static first-moment allocation with a time-domain
   hub/reel/ballast model covering COM, inertia, spin, tension, torque, hub
   orbit, and every unilateral jam state.
2. Replace the provisional reel, rail, power, buffer, and thermal specific
   masses with sourced designs or bounded hardware ranges, then rerun the
   iterative mass closure and all-propulsive control.
3. Replace the 10% carriage and 10 t exchanged lower-packet assumptions with
   bottom-up mass and load paths.
4. Replace the one-event-per-pass scheduler with actual upper/lower port
   opportunities, inspection times, energy sinks, and failure recovery; test
   whether multiple independently safe events fit in one passage.
5. Simulate ballistic intercept, compliant capture, and load transfer with a
   rigid tether first, then a flexible tether and dispersed hopper guidance.
6. Solve calendar-aware Earth-interface arrivals and collision-safe clean-miss
   corridors. Optional recovery trajectories are availability trades only.
7. Reproduce the exact published DARE state and propagate the partially
   retracted geometry for four lunar months under gravity-degree, epoch, state,
   and maneuver-outage sensitivities.
8. Once the mechanism and event sequence close, add the distributed,
   periodically deployed tether to the high-fidelity propagation and ray-trace
   the local operating corridor. This remains a promotion gate but is not the
   immediate sizing task.

The branch stops if the event state machine cannot contain unilateral events,
the balance actuator or energy reset loses to the all-propulsive control, exact
DARE reproduction or the four-month partially retracted safe haven fails, the
local deployed corridor cannot be certified, the capture system requires
uncontrolled full double-load overlap, or clean-miss and severed-fragment
footprints cannot be contained.
