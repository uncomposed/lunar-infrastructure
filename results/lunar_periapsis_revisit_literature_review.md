# Literature review: lunar orbits with repeated periapsis access to one surface location

**Literature cutoff:** 24 August 2026  
**Purpose:** Identify lunar-orbit families that (1) revisit the same Moon-fixed surface location at or near periapsis, (2) minimize lunar capture and departure burns, and (3) minimize stationkeeping propellant. The surface location is an optimization variable, not a prescribed input.

## Bottom line

No known orbit simultaneously minimizes all three objectives. The literature supports three distinct Pareto corners:

1. **Highest periapsis-revisit frequency: a DARE-like, low, near-equatorial, mascon-frozen orbit.** The published baseline is approximately 50 × 125 km altitude, 1.94 h period, 1.5° inclination, and Moon-fixed periselene longitude 180°. Its periselene remains over the lunar farside and the design paper reports no nominal maintenance requirement. It therefore returns to essentially the same equatorial periselene region every revolution. This is the strongest literature match to the complete request, but it is a mission-concept result rather than a flown orbit and its direct capture/departure burns are in the low-lunar-orbit class.

2. **Highest polar revisit with flight heritage: an LRO-like 30 × 216 km quasi-frozen polar orbit.** Its periselene was designed over the lunar south pole. A mathematically exact polar orbit has the useful singular property that every meridian meets at the pole, so lunar rotation does not move the target away from the ground track. LRO demonstrated the low-maintenance dynamics in flight, although its actual inclination and eccentricity vector oscillate, so “the exact same point every revolution” requires a finite footprint tolerance or active phase control.

3. **Lowest transfer and maintenance cost: the 9:2 southern L2 near-rectilinear halo orbit (NRHO).** Its Moon-fixed three-body trajectory returns to perilune about every 6.5 days. Ballistic lunar transfers can reduce insertion to roughly 15–50 m/s in published studies, and five-year Gateway Monte Carlo analysis gives about 0.96–0.98 m/s/year orbit maintenance. Its drawback is a perilune radius around 3,200–3,500 km (roughly 1,500–1,800 km altitude), so it is not a close surface pass and its revisit is much slower than low lunar orbit.

The best first optimization is therefore **not** a generic circular polar or equatorial orbit. It is a continuation search around the DARE and LRO frozen solutions, with Moon-fixed periselene location left free, and with the NRHO retained as the transfer-cost control.

## 1. Definitions that must not be mixed

The literature uses several related but non-equivalent properties:

- **Point revisit at periapsis:** the Moon-fixed periapsis position returns within an angular footprint tolerance of one surface point after one or more anomalistic revolutions.
- **Repeat ground track (RGT):** the entire ground-track pattern closes after an integer number of orbital revolutions and lunar rotations. This is stronger than point revisit. A low lunar RGT commonly closes only after about one lunar sidereal month even though it may cross a useful location many times in between.
- **Frozen orbit:** mean eccentricity and argument or longitude of periapsis remain bounded. This minimizes altitude and apsidal drift, but it does not necessarily make the full ground track repeat.
- **Circular orbit:** at exactly zero eccentricity, periapsis direction is undefined. Operationally, every point has the same radius, so the correct metric is target-crossing altitude, not “periapsis longitude.”
- **Stable orbit:** bounded natural dynamics do not guarantee that longitude, phase, altitude, and target miss distance all remain inside operational tolerances.

The requested event should be tested directly. If \(\mathbf r_{p,k}^{BF}\) is the Moon-body-fixed position at the \(k\)-th local radius minimum, define

\[
\epsilon_k = \cos^{-1}\!\left(\hat{\mathbf r}_{p,k}^{BF}\cdot\hat{\mathbf r}_{target}^{BF}\right).
\]

A qualifying revisit requires both \(\epsilon_k\leq\epsilon_{max}\) and periapsis altitude inside its allowed band. For a circular candidate, replace the radius-minimum event with the closest angular approach to the target.

## 2. What is correct in the equatorial/polar intuition

### Equatorial circular or near-circular orbits

A circular equatorial orbiter crosses every equatorial longitude once per relative revolution. At 50–125 km altitude this is about once every two hours. Because its radius is constant, each crossing is also at the orbit's minimum altitude in the operational sense. Thus, the basic intuition is correct.

The difficulty is maintenance: lunar mascons normally create eccentricity and apsidal drift. The valuable exception is the DARE family, where the nonspherical lunar field naturally locks the periselene longitude near the center of the farside.

### Polar orbits

Successive polar ground tracks arrive along different meridians because the Moon rotates under the orbital plane. Only the exact poles are common to every meridian. Therefore:

- an exactly polar circular orbit revisits either pole every revolution at constant altitude;
- an exactly polar eccentric orbit with argument of periapsis near 90° or 270° can place periapsis over one pole every revolution;
- a near-polar orbit revisits a small polar region every revolution, but not one mathematical surface point unless its inclination, node, apsidal direction, and phase are controlled.

Away from the poles, a polar orbit gives dense coverage but not two-hour same-point revisit.

## 3. Candidate-family comparison

| Family | Representative literature case | Moon-fixed low-point revisit | Capture/departure | Maintenance evidence | Assessment |
|---|---|---|---|---|---|
| **Mascon-frozen near-equatorial LLO** | DARE: \(a=1825.9\) km, \(e=0.0205\), \(i=1.5°\), 50 × 125 km, periselene longitude 180° | Approximately every 1.94 h at the same farside equatorial region | High, like other LLOs | Design propagation reports altitude and orientation nearly fixed indefinitely without maintenance; stable longitude band about 150°–220° | **Best complete match; primary search seed.** Concept, not flight-proven; revalidate with GRGM1200 and modern ephemerides. |
| **Quasi-frozen polar LLO** | LRO: about 30 × 216 km, periselene over south pole | Approximately every 2.0 h over the polar region; exact-point quality depends on inclination and eccentricity-vector oscillation | High, like other LLOs | Flown. The 50 km circular phase needed monthly maintenance; the frozen extended-mission orbit used small occasional resets. Published reset costs were 2.7, 3.9, and 5.8 m/s in 2013–2015. | **Best flight-proven high-revisit comparator.** Strong polar candidate. |
| **Low-altitude full-potential RGT** | Russell–Lara Orbit C: \(a=1861.8\) km, \(e=0.0211\), \(i=93.0°\), 328 cycles in 27.35 d | Full track, including periselene, repeats about monthly; not each 2 h revolution except at a polar singularity | High | Low-altitude near-circular families were linearly stable over broad inclination ranges; exact ephemeris repeat degrades and must be tuned | Valuable stable seed, but **monthly exact periselene repeat is not “high” point revisit.** |
| **Eccentric full-potential RGT** | Russell–Lara Orbit B: \(a=4996.6\) km, \(e=0.5384\), 73 cycles in 26.76 d; about 569 × 5,950 km | Periselene occurs every 8.8 h, but the same Moon-fixed periselene point returns only with the monthly RGT cycle | Moderate | Stable eccentric member of the RGT family; high-altitude ephemeris closure is less exact | Useful transfer/revisit compromise, but fails the strict frequent same-point test. |
| **Elliptical lunar frozen orbit (ELFO)** | 12 h example: 200 × 8,609 km, \(e=0.6845\), \(i=55.619°\), \(\omega=90°\) or 270° | Periselene every 12 h, but the Moon turns beneath the plane; coverage repeats in about 28 d rather than returning to one low point each orbit | Low to moderate | Gravitationally frozen with no secular \(e\)-\(\omega\) drift in high-fidelity studies; phase/mean-anomaly control may still be needed | Excellent low-energy, low-maintenance comparator; **not a strict high-frequency same-periapsis-point orbit.** |
| **9:2 NRHO** | Gateway reference: about 3,200–3,500 km perilune radius, about 71,000 km apolune radius, 6.5 d period | The rotating-frame perilune geometry returns about every 6.5 d | Very low with BLT; moderate on fast transfers | Approximately 0.96–0.98 m/s/year in five-year Monte Carlo studies | **Best low-burn/low-maintenance corner**, but slow revisit and high perilune. |
| **Distant retrograde orbit (DRO)** | Stable distant three-body families | Repeating Moon-relative motion, but no useful close periapsis surface pass | Potentially low | Naturally stable regions exist, though solar perturbations shrink them | Reject for this objective unless “surface pass” can be very distant. |

## 4. Capture and departure comparison

Capture cost is not a property of the lunar orbit alone. It also depends on arrival \(v_\infty\), lunar approach direction, epoch, inclination/plane matching, time of flight, and whether solar and Earth gravity are used for ballistic capture.

For a two-body, impulsive burn at periapsis,

\[
\Delta v_{cap}=\sqrt{v_\infty^2+\frac{2\mu_M}{r_p}}-
\sqrt{\mu_M\left(\frac{2}{r_p}-\frac{1}{a}\right)}.
\]

The ideal departure burn is symmetric if the outbound orbit and desired \(v_\infty\) are symmetric. The following values are screening calculations using \(\mu_M=4902.8001\) km³/s² and lunar reference radius 1737.4 km. They omit plane change, finite-burn loss, navigation correction, rendezvous, and reserve.

| Orbit | Period | Ideal burn per leg at \(v_\infty=0\) | Ideal burn per leg at \(v_\infty=0.8\) km/s |
|---|---:|---:|---:|
| DARE-like 50 × 125 km | 1.94 h | 669 m/s | 802 m/s |
| LRO-like 30 × 216 km | 2.00 h | 649 m/s | 781 m/s |
| 100 km circular control | 1.96 h | 677 m/s | 811 m/s |
| Russell–Lara Orbit C, about 85 × 164 km | 2.00 h | 662 m/s | 796 m/s |
| Russell–Lara Orbit B, about 569 × 5,950 km | 8.80 h | 254 m/s | 403 m/s |
| 12 h ELFO, 200 × 8,609 km | 12.00 h | 185 m/s | 323 m/s |

These numbers explain the fundamental trade: raising apolune while retaining a low periapsis makes the target orbit's periapsis velocity closer to escape velocity, reducing the insertion and departure impulse. But the known ELFO and eccentric RGT families do not return to the same Moon-fixed periapsis point every orbit.

For multibody transfers, use literature values instead of the two-body estimate:

- A 100 km circular LLO has a published theoretical BLT insertion floor of about **632 m/s**.
- Published BLTs to the 9:2 NRHO require roughly **15–50 m/s** insertion for favorable families.
- NASA architecture studies use about **450 m/s** for a fast TLI-to-NRHO/Gateway insertion architecture. This is a different transfer-time and geometry assumption, not a contradiction.

Thus, “minimize burn” must be stated together with maximum transfer time. A months-long BLT and a five-day crew transfer are different products.

## 5. Stationkeeping and lunar mass concentrations

At low altitude, the optimization cannot use only \(J_2\), \(J_3\), or zonal harmonics. Sectoral and tesseral terms associated with mascons can dominate the eccentricity vector and Moon-fixed apsidal longitude. GRAIL-derived GRGM models now extend to degree and order 1200; the 2020 GRGM1200 family resolves the global field at roughly 4.5 km spatial scale at the equator.

The mascons are not merely a disturbance to suppress. They are the mechanism that creates the DARE stable island and contributes to the LRO low-altitude frozen behavior. Leaving the target location free is therefore useful: the optimizer should be allowed to choose the lunar longitude/latitude where the natural gravity field locks the eccentricity vector.

There is a regime change with altitude:

- **Very low/low lunar orbit:** high-degree lunar gravity dominates; topography and local mascons set clearance and eccentricity-vector behavior.
- **Several hundred to several thousand kilometers:** lunar harmonics weaken and Earth third-body perturbations become increasingly important.
- **High lunar and cislunar three-body orbits:** Earth, Sun, resonance, invariant manifolds, and lunar physical libration define the useful families; a Keplerian “frozen orbit” description becomes incomplete.

The stationkeeping metric should be total annual maneuver \(\Delta v\) required to satisfy all four control boxes: (1) terrain/periapsis altitude, (2) Moon-fixed target miss distance, (3) orbit phase/revisit time, and (4) bounded state/no escape. Protecting only perilune altitude is not enough.

## 6. Recommended optimization program

### Decision variables

Keep these layers distinct:

- **Orbit state:** epoch, \(a,e,i,\Omega,\omega,M\), prograde/retrograde branch.
- **Target output:** Moon-fixed latitude and longitude; do not prescribe them initially.
- **Transfer topology:** direct/fast, weak-stability-boundary or BLT, optional lunar flyby, arrival \(v_\infty\), maximum time of flight.
- **Control policy:** maneuver opportunities, target control box, minimum executable impulse, navigation and execution errors.
- **Force-model fidelity:** GRGM1200 truncation, Earth/Sun ephemerides, lunar orientation/physical libration, solar radiation pressure, relativity if needed.

### Seed families

1. **Primary:** continue the DARE island over \(a=1805\)–1836 km, \(e=0.015\)–0.034, \(i=0.5°\)–3.5°, and all Moon-fixed periselene longitudes. The published stable region near longitude 150°–220° is a seed, not a constraint.
2. **Primary polar branch:** continue LRO-like 20–100 km perilune, 150–300 km apolune, \(i=87°\)–93°, and \(\omega\) near 90°/270°, while allowing the pole and nearby polar surface to compete.
3. **Transfer-cost control:** scan the 9:2 NRHO family and adjacent resonances, with both northern/southern branches and explicit BLT/fast-transfer options.
4. **Compromise controls:** scan 4–24 h eccentric RGT/ELFO families. They should only survive if direct propagation demonstrates frequent Moon-fixed periselene return, not merely frozen \(e\)-\(\omega\).
5. **Circular controls:** include low circular equatorial and polar cases, scored by target-crossing altitude because periapsis direction is singular.

### Objectives and hard gates

Optimize a Pareto vector rather than a single weighted sum:

\[
\left[T_{revisit},\; \Delta v_{capture}+\Delta v_{departure},\;
\Delta v_{SK}/year,\; h_{target},\; \epsilon_{95}\right].
\]

Suggested hard gates, to be replaced by mission requirements:

- no terrain violation with at least 10–20 km navigation/topography reserve;
- 95th-percentile target miss within the instrument, rendezvous, or access footprint;
- no skipped target revisits beyond the maximum allowed gap;
- bounded orbit over the design life after realistic state, OD, and maneuver errors;
- capture/departure numbers reported at a common transfer-time ceiling and common \(v_\infty\)/launch boundary.

## 7. Audit, falsification, and stopping rules

### Comparison alternatives

Every promoted solution must beat at least one of these controls on the same boundary: DARE, LRO frozen, 100 km circular equatorial/polar, 12 h ELFO, Russell–Lara 73/328-cycle RGT, and 9:2 NRHO.

### Omission checks

- Verify the Moon reference frame: principal-axis gravity coefficients and cartographic Mean-Earth coordinates are not interchangeable without transformation.
- Converge gravity truncation. At low altitude compare at least degree/order 50, 100, 200, and a higher GRGM1200 truncation appropriate to clearance tolerance.
- Include Earth and Sun as moving third bodies and use a modern lunar orientation model, not an exactly synchronous rigid Moon.
- Test solar radiation pressure, spacecraft area-to-mass ratio, eclipses, and maneuver quantization.
- Evaluate lunar topography at every low-altitude passage, not only a spherical reference altitude.
- Keep insertion, phasing/plane change, rendezvous, and stationkeeping impulses in separate ledgers.

### Falsification tests

Reject a candidate if any of the following occurs:

1. its claimed “revisit” is only an orbit-plane crossing or broad polar convergence rather than a Moon-fixed periapsis event;
2. its exact ground track closes monthly but the requested point is not reached at periapsis at the required cadence;
3. it is frozen in \(e\)-\(\omega\) but its Moon-fixed periselene longitude drifts outside the footprint;
4. it survives only under a low-degree/zonal gravity model;
5. small epoch, state, or maneuver errors move it out of the stable island;
6. low capture cost is obtained by silently allowing a much longer transfer than the comparator;
7. altitude-only maintenance hides unbounded phase or target-longitude drift.

### Stopping rules

A solution is ready for preliminary mission trade only when:

- a full-state, Moon-fixed return map closes to the required position and velocity tolerances;
- target miss, altitude, and phase remain bounded for at least the mission duration in a full ephemeris model;
- the Pareto ranking is unchanged under the next gravity-fidelity level and under start-epoch/solar-phase sweeps;
- a Monte Carlo set including OD, injection, and maneuver errors produces stable 50th/95th-percentile annual stationkeeping budgets;
- transfer costs are recomputed end-to-end from a common Earth-side boundary.

The repository's existing 95- and 144-cycle KAT-oriented seeds illustrate why these gates matter: some required no perilune-altitude maintenance for twelve lunar months, but none passed the full-state periodic-velocity closure gate. They are maintained access orbits, not yet evidence of repeat periapsis over one point; see the [high-fidelity validation summary](high_fidelity_summary.md).

## 8. Is a high-eccentricity, Moon-fixed continuation likely to exist?

There is a real dynamical reason to search, but the probability depends on what counts as success. The following ranges are engineering priors inferred from the published family structure, not statistical confidence intervals:

| Success definition | Prior probability | Basis |
|---|---:|---|
| A nearby DARE/LRO descendant with modestly higher apolune, useful target locking, and low stationkeeping | **50–70%** | Low-altitude frozen solutions occupy finite regions rather than one isolated state, so local continuation should usually find additional bounded cases. |
| A materially useful compromise—at least about 100 m/s lower capture per leg, periselene returning within tens of kilometres each revolution, and less than about 10 m/s/year stationkeeping | **20–35%** | Surface-locking and high-e frozen mechanisms both exist, but are demonstrated in different dynamical regimes. Controlled quasi-periodic solutions may bridge part of the gap. |
| A transformative passive solution—perilune below about 200 km, apolune above about 5,000 km, essentially the same surface point every orbit, and near-zero stationkeeping | **5–15%** | No published family demonstrates all properties together; the DARE stable island is narrow, high-altitude RGT closure degrades in full ephemerides, and known ELFOs freeze the eccentricity vector without locking periselene to one surface longitude each orbit. |

The affirmative evidence is that the two necessary ingredients have been observed separately:

1. DARE demonstrates that high-order lunar gravity can lock a low periselene to a Moon-fixed longitude.
2. Russell–Lara continuation shows periodic families changing from near-circular low-altitude members into stable eccentric members, and ESMO/ELFO studies independently demonstrate highly eccentric frozen lunar orbits with low insertion cost.

The negative evidence is the altitude-dependent mechanism. The Russell–Lara analysis places approximate equality between lunar-harmonic and Earth-tidal perturbing accelerations near 2,000 km altitude. Above that transition, the high-degree mascon terms that supply surface-longitude locking weaken rapidly, while Earth third-body dynamics dominate. Published high-e solutions therefore tend to freeze eccentricity and apsidal orientation relative to the Earth–Moon geometry, not relative to one point on the rotating lunar surface. Exact repeat-ground-track behavior also deteriorates more strongly in full ephemeris models at higher altitude.

The search is nevertheless worthwhile because it can be stopped cheaply. Start with numerical continuation from DARE and LRO states, increasing apolune in 100–250 km increments while solving a one-revolution Moon-fixed periselene return map. Stop a branch when target-longitude error grows monotonically across three continuation steps, the required correction exceeds 10 m/s per revolution, the monodromy instability time falls below five revolutions, or no solution survives a GRGM1200/ephemeris correction. This would determine whether a bridge exists before committing to a global optimization.

### 8.1 Initial continuation result

A bounded numerical campaign has now tested the simple DARE-like equatorial element continuation from 125 to 2,000 km apolune. Under a 30-day GRGM1200B degree-50/DE440 validation, the literature-oriented 50×125 km control remained within 154 km of its initial periapsis point, but every raised-apolune control circulated nearly to the lunar antipode. The 750 km case was the first to save more than 100 m/s per direct capture/departure leg and had a 5,432 km maximum periapsis miss. Low-degree, short-horizon screen winners also reversed ranking at full fidelity. The simple branch therefore met the three-step stopping rule; detailed methods, audit files, and revised probability estimates are in the [continuation findings](periapsis_continuation_findings.md).

## 9. Recommendation

For the next numerical campaign, rank the families as follows:

1. **DARE-like mascon-frozen equatorial family** — most likely overall winner if two-hour revisit is more valuable than approximately 0.8 km/s-per-leg direct lunar capture/departure.
2. **LRO-like polar quasi-frozen family** — best high-revisit, flight-heritage solution and the strongest polar alternative.
3. **9:2 NRHO family with BLT and fast-transfer variants** — transfer/stationkeeping lower bound and likely winner when propellant dominates revisit and altitude.
4. **High-eccentricity RGT/ELFO continuation** — search for an as-yet-unproven bridge that combines a Moon-fixed low point with a high apolune. This is the most valuable discovery space because it could lower insertion/departure without surrendering frequent periapsis revisit.

The expected optimal locations are indeed likely to cluster near **the equator and poles**, but for different reasons: geometric degeneracy for circular/polar access, and Moon-fixed gravity-field equilibria for mascon-frozen eccentricity vectors. The location must remain an output because the farside equatorial DARE island demonstrates that the Moon's gravity field can select a non-obvious preferred longitude.

## 10. Principal literature

- Plice, Galal, and Burns, “DARE Mission Design: Low RFI Observations from a Low-Altitude Frozen Lunar Orbit,” 2017. [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20170010155/downloads/20170010155.pdf); [arXiv record](https://arxiv.org/abs/1702.00286).
- Beckman, “Stationkeeping for the Lunar Reconnaissance Orbiter,” 2006/2008. [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20080012683/downloads/20080012683.pdf).
- Mesarch, “An Observational Approach to Low Lunar Frozen Orbit Design,” AAS 23-238, 2023. [NASA NTRS](https://ntrs.nasa.gov/citations/20230011564).
- Vondrak et al., “Introduction to special section on Results of the Lunar Reconnaissance Orbiter Mission,” *JGR Planets* 117, 2012. [Article](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2012JE004298).
- Russell and Lara, “Long-Life Lunar Repeat Ground Track Orbits,” *Journal of Guidance, Control, and Dynamics* 30(4), 982–993, 2007. [DOI](https://doi.org/10.2514/1.27104); [NASA record](https://ntrs.nasa.gov/search.jsp?R=20060051524).
- Ely, “Stable Constellations of Frozen Elliptical Inclined Lunar Orbits,” *Journal of the Astronautical Sciences* 53(3), 301–316, 2005. [DOI](https://doi.org/10.1007/BF03546355).
- Ely and Lieb, “Constellations of Elliptical Inclined Lunar Orbits Providing Polar and Global Coverage,” 2005/2006. [NASA NTRS](https://ntrs.nasa.gov/citations/20060042653).
- Folta and Quinn, “Lunar Frozen Orbits,” 2008. [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20080041459/downloads/20080041459.pdf).
- Gibbings et al., “Optimal Design of Low-Energy Transfers to Highly Eccentric Frozen Orbits around the Moon,” IAC 2010. [Strathclyde record and preprint](https://strathprints.strath.ac.uk/44158/).
- Meng et al., “Trajectory design and optimization for elliptical lunar frozen orbit mission,” *Acta Astronautica*, 2025. [Article](https://www.sciencedirect.com/science/article/abs/pii/S0094576525005673).
- Parrish et al., “Ballistic Lunar Transfers to Near Rectilinear Halo Orbit: Operational Considerations,” 2020. [NASA NTRS](https://ntrs.nasa.gov/citations/20200011549).
- Scheuerle, Howell, and Davis, “Low Thrust Augmentation for Ballistic Lunar Transfers,” AAS 23-229, 2023. [Purdue PDF](https://engineering.purdue.edu/people/kathleen.howell.1/Publications/Conferences/2023_AAS_SchHowDav.pdf).
- Smith, “The Physics Driving Lunar Architecture Choices,” NASA Human Exploration and Operations Committee, 2019. [NASA PDF](https://www.nasa.gov/wp-content/uploads/2016/05/20191030-nac-heoc-smith-v3_tagged.pdf).
- Zimovan-Spreen et al., “Baseline Orbit Generation for Near Rectilinear Halo Orbits,” 2023. [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20230010734/downloads/AASAIAA_BigSky_2023%20-%20ExportCopy.pdf).
- Davis et al., “Orbit Maintenance and Navigation of Human Spacecraft at Cislunar Near Rectilinear Halo Orbits,” AAS 17-269, 2017. [Purdue PDF](https://engineering.purdue.edu/people/kathleen.howell.1/Publications/Conferences/2017_AAS_DavBhaHowJanWhiClaGuzZimBar.pdf).
- Goossens et al., “High-Resolution Gravity Field Models from GRAIL Data,” *JGR Planets*, 2020. [Article](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2019JE006086); [NASA GRGM1200 products](https://pgda.gsfc.nasa.gov/products/50).
