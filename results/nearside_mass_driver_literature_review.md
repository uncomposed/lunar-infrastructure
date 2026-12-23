# Near-side lunar mass-driver literature review and starting set

> **Branch status:** The baseline is near side again, launching to an
> Earth-Moon L1 hub rather than a low-orbit catcher; see
> [`l1_industry.md`](l1_industry.md). Its flat-track screen lands in the
> `OP` region below (equatorial Oceanus Procellarum), not at J1-J3, which were
> chosen for packets staying in low lunar orbit.

## Decision in scope

The architecture has **one fixed mass driver, one approximately 11 km track,
and one near-side site**. The search may choose that site's latitude,
longitude, elevation, and track azimuth, but it may not aggregate opportunities
from several sites. A literature location is a seed for a coupled surface,
packet, orbit, and tether solve—not a selected site.

For the first search, define nominal near side in the lunar Mean-Earth frame by

\[
\cos \phi\cos \lambda > 0,
\]

where \(\phi\) and \(\lambda\) are site latitude and longitude. This geometric
test is necessary but not sufficient for communications. Each candidate must
also pass a time-dependent Earth-elevation calculation with ephemeris,
libration, local terrain, and a stated link margin. For example, an equatorial
site at 78.58 degrees east has only about 11.42 degrees nominal geometric Earth
elevation before those effects. That value is an inference from spherical
geometry, not a published communications assessment.

## What the literature actually gives us

| Reference | Reusable contribution | Architecture mismatch or unresolved issue | Action in this trade |
|---|---|---|---|
| [Heppenheimer and Kaplan (1977)](https://ntrs.nasa.gov/citations/19770047055) | Treats launch-site position, launch error, arrival velocity, target point, and catcher behavior as one guidance problem in the lunar restricted three-body setting. It also shows that site placement can be used to suppress selected arrival-error components. | Passive packets target a catcher near Earth-Moon L2, not a low lunar-orbit tether; force and terrain models are historical. | Reuse the problem decomposition and dispersion treatment, not the trajectory solution. Make site, fixed-rail state, packet correction, and hub state simultaneous variables. |
| [Janhunen (2024 preprint; 2025 JBIS)](https://arxiv.org/abs/2410.09616) | Modern full-lunar-gravity search for equatorial, prograde, near-side launches. It uses a degree/order-1200 GRAIL model, lunar rotation, and LOLA-derived collision checks, and reports concrete east-nearside candidate coordinates. It also demonstrates that truncating the gravity field too aggressively can change the result. | Optimizes uncorrected packet orbital lifetime for an equatorial catcher, not an 11 km fixed track, Orbit C, or tip capture. Its local access test permits slopes up to 10 degrees, which is far too loose to certify a precision accelerator alignment. | Reproduce the three reported points, test gravity-degree convergence, then independently fit 11 km lines and solve packet-to-hub rendezvous. |
| [Ehresmann et al. (2017)](https://doi.org/10.1016/j.actaastro.2017.02.007) | A modular mass-driver system study using an equatorial Oceanus Procellarum site and a roughly 16 km launcher. It supplies a mare-based constructability counterpoint to crater-rim gravity-assisted sites. | Its payload destination and launcher concept differ from this tether architecture; the paper's regional terrain characterization is not an 11 km surveyed alignment. | Search equatorial Oceanus Procellarum as an independent western-nearside region and verify every terrain claim from DEM data. |
| [Nottke and Bilby (1990)](https://ntrs.nasa.gov/citations/19900012490) | Parametric electromagnetic launcher, power, and support-system sizing for delivering lunar oxygen to low lunar orbit. | Historical quenchgun technology and no modern site/orbit optimization. | Use later as a launcher-energy and cadence cross-check, not as a trajectory seed. |
| [McNab and McGlasson (2022)](https://doi.org/10.1109/TPS.2022.3176218) | Modern initial assessment of a lunar electromagnetic mass accelerator. | Launcher-engineering study, not proof of a safe repeat-ground-track/tether interface. | Use for acceleration, efficiency, alignment, and hardware ranges after the trajectory screen. |
| [Russell and Lara (2007)](https://doi.org/10.2514/1.27104) and [Lara and Russell's full-state RGT method](https://repository.gatech.edu/entities/publication/e71c8f4d-baf6-4282-b99b-635fc559a2b5) | Published complete rotating Cartesian periodic states and differential-correction/continuation methods for lunar repeat-ground-track families in high-fidelity gravity. | Does not choose a surface launcher site or solve packet/tip rendezvous. | Continue the published 328-cycle Orbit C family in full state and phase it against each single candidate track. Do not rebuild the orbit from osculating elements. |
| [GRGM900C](https://doi.org/10.1002/2014GL060027), [SLDEM2015](https://pgda.gsfc.nasa.gov/products/54), and [SLDEM slope products](https://pgda.gsfc.nasa.gov/products/67) | Modern gravity and approximately 60 m/pixel equatorial topography/slope products for global screening. | Global grids cannot certify boulders, small scarps, bearing capacity, or final rail alignment. | Use for first-stage orbit/terrain rejection; require local stereo products and eventually site survey before promotion. |

The older NASA lunar mass-transportation studies are also useful architectural
precedent: a near-side mass driver and ballistic packet catcher were explicitly
considered in [the 1978 lunar mass transportation system study](https://ntrs.nasa.gov/api/citations/19780013237/downloads/19780013237.pdf),
and site/catcher selection was treated as a dispersion problem in
[Initial Lunar Operations](https://ntrs.nasa.gov/api/citations/19790024054/downloads/19790024054.pdf).
They establish precedent, not validation of the present orbit or safety case.

## Candidate starting set

The initial set intentionally contains dynamically favored and
construction-favored alternatives. Each row is a separate one-site
architecture.

| ID | Fixed candidate/region | Why it is included | Immediate falsification test |
|---|---|---|---|
| J1 | 0 degrees N, 66.852 degrees E, between Maclaurin and Mare Spumans | Janhunen reports about 7.0 days of passive packet lifetime and more than 14 km maximum perilune, with access to mare and highland terrain. | Find any continuous 11 km line meeting precision grade/curvature limits; then reproduce the packet result in the repository force model. |
| J2 | 0 degrees N, 69.0547 degrees E, eastern rim of Maclaurin X | The paper identifies an approximately 15 km long, narrow low-slope access path and about 7.5 days packet lifetime. This is the closest published east-side candidate to the requested track length. | The paper's maximum-10-degree access condition is not a rail condition. Reject if DEM line fitting cannot meet the actual rail tolerance or if surrounding high terrain compromises launch/abort clearance. |
| J3 | 0 degrees N, 78.57734 degrees E, between Jenkins and Schubert J | Best passive packet result in the paper: about 9.54 days lifetime and more than 20 km maximum perilune. | Reject or penalize if time-varying Earth elevation/link availability is inadequate; independently test track terrain and limb-side navigation geometry. |
| OP | Equatorial Oceanus Procellarum; longitude and azimuth selected by the optimizer | Independent flat-mare/constructability baseline from Ehresmann et al.; avoids assuming gravity-assisted rim sites will support a precision rail. | Search the region for terrain-feasible lines, then reject those without four-month same-site orbit access or acceptable packet rendezvous cost. |
| KAT-control | 9.378 degrees N, 34.775 degrees W | Preserves the current site as a control so the relaxed requirement has a measurable benefit. It is not privileged in scoring. | Apply exactly the same terrain, orbit, packet, communications, and safety gates as every other site. |

Janhunen identifies roughly 30 to 90 degrees east as the interesting near-side
longitude range for gravity-assisted passive packet perilune growth. That does
not make the entire band a requirement, and it does not show that the best
packet-lifetime site is the best tether-system site. Oceanus Procellarum is
kept as an independent comparison specifically to catch that framing error.

## Search implementation implied by the evidence

1. **Reproduce before extending.** Reproduce the J1-J3 packet trajectories at
   the published launch assumptions and verify lifetime/perilune trends. Run
   gravity truncations at degree 20, 60, 120, and the available high-degree
   reference; a promising site that changes identity without convergence is
   not a valid seed.
2. **Generate one fixed track per candidate.** Around J1-J3 and throughout the
   OP region, enumerate 11 km geodesic line segments over azimuth. Calculate
   best-fit rail vertical residual, maximum/RMS longitudinal grade,
   cross-slope, curvature, cut/fill proxy, and launch/abort terrain envelope.
3. **Apply the near-side and communications gates.** Use the actual
   body-fixed frame and ephemeris to compute Earth elevation and occultation
   over the campaign. Store minimum elevation and outage duration; do not use
   longitude alone as a link proof.
4. **Continue and phase Orbit C.** Search complete full-state Orbit C family
   members, ascending/descending crossings, perilune argument, epoch, and
   phase against each surviving fixed line. Require independent four-month
   propagation and retracted clearance.
5. **Solve packet and tether interfaces separately.** First solve the fixed-
   rail packet launch, optional correction, and full hub-state rendezvous.
   Then solve tether deployment, tip capture/release, terminal-carrier burns,
   momentum reset, and hub recovery. Count an event only when both timelines
   close at the same site and passage.
6. **Compare with chemical service.** For identical delivered payload and
   reserve rules, report packet propellant, terminal-carrier propellant, hub
   stationkeeping/momentum-recovery propellant, and direct lunar
   capture/departure propellant. Preserve the Pareto frontier before applying
   the weighted score.

## Audit and stopping rules

- Do not turn J1-J3 into three launch sites. They are mutually exclusive seeds
  for the single asset.
- Do not claim a track exists from a regional or rover-access slope statement.
  The 11 km alignment must pass line-specific grade, curvature, earthwork, and
  obstruction limits.
- Do not equate passive packet lifetime with rendezvous quality. Position,
  velocity, timing, navigation dispersion, correction authority, and safe
  missed-shot disposition all have to close.
- Do not call a location communications-safe merely because it lies between
  90 degrees west and 90 degrees east.
- Do not promote a result whose event count disappears under gravity-degree,
  epoch, DEM, or initial-state sensitivity.
- Stop a site branch immediately on failed four-month retracted safety, no
  feasible fixed track, unsafe nominal/missed-shot packet arcs, or absent
  same-site monthly access. Stop after three continuation steps without Pareto
  improvement unless a stated physical assumption changes.

## Recommended first computation

The most informative next run is a **terrain-plus-reproduction screen**, not a
global orbit optimization. Evaluate J1-J3, KAT-control, and a coarse equatorial
Oceanus Procellarum grid with the same 11 km line fitter; in parallel within
that run, reproduce Janhunen's passive packet trajectories and their gravity-
degree sensitivity. This cheaply answers two questions that can otherwise
invalidate the whole trade: whether any literature seed supports the physical
track, and whether the claimed dynamical advantage survives our force model.
Only the survivors should enter the expensive Orbit C continuation and
multiple-shooting search.
