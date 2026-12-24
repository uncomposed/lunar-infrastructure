# Sources and assumption provenance

This repository separates published or externally maintained inputs from
planning proxies and new calculations. A citation is not a claim that the
reference design is flight-ready; it identifies the source or scaling anchor.

## Orbit dynamics and planetary data

- Plice, L., Galal, K., and Burns, J. O., "DARE Mission Design: Low RFI
  Observations from a Low-Altitude Frozen Lunar Orbit," 2017,
  [NASA NTRS](https://ntrs.nasa.gov/citations/20170010155). Used as the current
  far-side orbit anchor: approximately 50 x 125 km altitude, 1.5 degrees
  inclination, and a naturally bounded periselene near far-side longitude 180
  degrees in the authors' design model. It is not evidence that an approximate
  element reconstruction, a longer tether, or a higher-apolune continuation is
  safe.
- Russell, R. P., and Lara, M., “Long-Lifetime Lunar Repeat Ground Track
  Orbits,” *Journal of Guidance, Control, and Dynamics*, 30(4), 982–993,
  2007. [doi:10.2514/1.27104](https://doi.org/10.2514/1.27104). Published
  73- and 328-cycle families are catalog anchors. Table 1 normalization and
  the complete rotating Cartesian initial states from Table 2 are transcribed
  in `lunar_trade/catalog.py`; their GRGM1200B/DE440 propagation is kept
  separate from KAT-oriented states because the force models and frames differ.
- NASA GSFC, [GRGM1200B lunar gravity products](https://pgda.gsfc.nasa.gov/products/50).
  Production propagation truncates the model at degree and order 50; selected
  convergence runs compare higher truncations.
- JPL/NAIF, [generic SPICE kernels](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/).
  DE440s supplies Earth/Sun ephemerides and the DE440 lunar orientation
  kernels define the principal-axis and Mean-Earth frames. Kernel filenames
  and SHA-256 checksums are pinned in `lunar_trade/high_fidelity.py`.
- Meng et al., high-elliptical lunar frozen-orbit reference,
  [doi:10.7527/S1000-6893.2023.29926](https://hkxb.buaa.edu.cn/EN/10.7527/S1000-6893.2023.29926).
- Beckman, M., “Mission Design for the Lunar Reconnaissance Orbiter,”
  AAS-07-057, 2007, [NASA NTRS](https://ntrs.nasa.gov/citations/20070021535).
  Used as operational evidence for a low, eccentric **polar** quasi-frozen
  lunar orbit: approximately 30 by 216 km, eccentricity 0.043, with argument
  of perilune 270 degrees and perilune over the south pole. It is not evidence
  for a fixed low perilune over an arbitrary nearside site.
- Mesarch, M. A., “An Observational Approach to Low Lunar Frozen Orbit
  Design,” AAS-23-238, 2023,
  [NASA NTRS](https://ntrs.nasa.gov/citations/20230010945). Used as precedent
  for high-fidelity differential correction of eccentricity-vector and
  argument-of-perilune growth, and for judging quasi-frozen behavior by the
  bounded spread in perilune altitude rather than by assuming an analytical
  frozen condition.

## Lunar landers and chemical stages

- Eagle Engineering, *Lunar Transportation Systems*, NASA-CR-192029, 1992.
  [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/19930008974/downloads/19930008974.pdf?attachment=true).
  The reference reusable lander uses the cited 15 t payload, 9.8 t dry mass,
  24.6 t propellant capacity, LOX/LH2, and 450 s specific impulse. This model
  enlarges the tanks to close the selected reserve and conservatively scales
  added tank-system dry mass at 9.8/24.6 t per tonne of added capacity. That
  dry-mass rule is a repository planning proxy, not a value published in the
  report.
- Robertson et al., reusable lunar-lander dynamics and mass breakdown,
  [NASA NTRS](https://ntrs.nasa.gov/api/citations/20210024335/downloads/scitech_robertson2022dyreqt.pdf).
  Used as a comparison anchor, not as a source for every lifecycle proxy.

## Momentum-exchange tethers

- Hoyt, R. P., *Cislunar Tether Transport System*, NIAC Phase I final report,
  1999. [NIAC PDF](https://www.niac.usra.edu/files/studies/final_report/7Hoyt.pdf).
  The first-order Lunavator exchanges a 2.5 t payload using a 200 km,
  11.765 t tether,
  15 t central facility, and 15 t counterbalance. Linear scaling to the 15 t
  reference event gives approximately 70.6 t cable-only, 160.6 t cable plus
  central facility, a 90 t counterbalance, and 250.6 t total. The lifecycle
  reference rounds the Earth-supplied cable-plus-facility allocation to 161 t
  and records the 90 t counterbalance as lunar ISRU stock. This linear scaling
  is a repository inference and architecture anchor, not a completed structural
  design.
  The report also provides direct architecture precedent for a lunar tether
  catching Earth-arriving payloads, delivering them to the surface, and
  picking up lunar return mass. Its separate 200 km Lunavator simulations
  reported roughly 25 m/s average targeting corrections and proposed paying
  out several hundred metres of low-tension grapple tether to extend the
  capture window. These values are reproduction anchors, not evidence for the
  DARE 45/21 km geometry.
  Appendix A supplies the optimally tapered rotating-tether mass equation used
  by `lunar_trade/dare_shuttle.py`. The structural sensitivity uses the
  report's high-quality Spectra 2000 anchor of 4.0 GPa ultimate strength and
  970 kg/m3 density and its detailed-design safety factor of 3.5. The equation
  is an ideal continuous taper; the report itself warns that stepwise taper
  and a finite central facility produce higher, more realistic masses.
- Sorensen, K. F., *Momentum eXchange Electrodynamic Reboost (MXER) Tether
  Technology Assessment Group Final Report*, NASA, 2005.
  [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20060004772/downloads/20060004772.pdf).
  Used to anchor Earth-tether mass/cadence sensitivities. The repository has
  not yet solved a 400 km, 28.5° Earth-tether trajectory.
- Ziegler, S. W., and Cartmell, M. P., “In-plane payload capture using
  tethers,” *Acta Astronautica*, 57(10), 772–787, 2005,
  [doi:10.1016/j.actaastro.2005.03.069](https://doi.org/10.1016/j.actaastro.2005.03.069).
  Used to define capture as a position-and-velocity rendezvous problem and to
  keep capture error, post-capture dynamics, and failsafe design as explicit
  downstream gates rather than treating a ground-track passage as a capture.

- NASA, *Space Tethers Programmatic Infusion Opportunities*, 2005,
  [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20060004770/downloads/20060004770.pdf).
  Used as a cautionary precedent for lunar spinning-tether pickup/delivery:
  trajectory flexibility, timing, placement, and payload size constrain the
  usable opportunities.
- Levin, E. M., Pearson, J., and Oldson, J. C., *Dynamics Simulation Model for
  Space Tethers*, NASA/CR-2006-214432, 2006,
  [NASA NTRS](https://ntrs.nasa.gov/citations/20060051891). Used to justify
  keeping reel commands, flexible tip prediction, and capture targeting out of
  a rigid-clearance proof; the report develops a high-fidelity MXER model to
  predict tip position at rendezvous.
- Canfield, S. L., *Developing Capture Mechanisms and High-Fidelity Dynamic
  Models for the MXER Tether System*, NASA/CR-2007-215076, 2007,
  [NASA NTRS](https://ntrs.nasa.gov/citations/20080002099). Used as precedent
  for treating capture-error space and elastic tether response as explicit
  verification evidence rather than assuming an exact rigid-tip encounter.
  Its capture-mechanism criteria explicitly include attempts per payload,
  reliability, positive grasp, release, payload hardware, and dynamic effects;
  the DARE shuttle trade keeps those as separate gates.
- Tomlin, D. D., et al., *Space Tethers: Design Criteria*, NASA-TM-108537,
  1997, [NASA NTRS](https://ntrs.nasa.gov/citations/19970027081). Used to keep
  strength, severing by micrometeoroid/debris impact, dynamics, safety,
  quality, and reliability as separate structural verification requirements.
- Finckenor, M. M., *Comparison of High-Performance Fiber Materials
  Properties in Simulated and Actual Space Environments*, NASA/TM-2017-219634,
  2017, [NASA NTRS](https://ntrs.nasa.gov/citations/20170006996). Used as
  evidence that fiber selection must include vacuum, ultraviolet, radiation,
  thermal, and coating/environment degradation rather than coupon tensile
  strength alone.

## Earth-Moon transfer and retry trajectories

- Jesick, M., and Ocampo, C., "Optimal Lunar Orbit Insertion from a Variable
  Symmetric Free-Return Trajectory," *Journal of Guidance, Control, and
  Dynamics*, 2011, [doi:10.2514/1.53826](https://doi.org/10.2514/1.53826).
  Used only as evidence that lunar insertion and free-return targeting can be
  designed together; it does not solve a DARE tether retry.
- Casoliva, J., Mondelo, J. M., Villac, B. F., Mease, K. D., Barrabes, E., and
  Olle, M., "Two Classes of Cycler Trajectories in the Earth-Moon System,"
  *Journal of Guidance, Control, and Dynamics*, 2010,
  [doi:10.2514/1.46856](https://doi.org/10.2514/1.46856). Used as trajectory-
  family precedent for a possible comparable-speed second lunar encounter;
  no cycler has yet been targeted to the DARE port in this repository.

## Lunar-tether electric propulsion

- Marrese et al., *Oxygen-Propellant Plasma Thrusters for Cis-Lunar Electric
  Propulsion Missions*, NASA Technical Reports Server,
  [NTRS record](https://ntrs.nasa.gov/citations/20210004967). Used to justify
  retaining lunar-oxygen electric propulsion as a research sensitivity, not
  as a flight-qualified baseline.
- Polzin et al., *Gateway Refueling Architecture and In-Space Propellant
  Transfer Capabilities*, NASA Technical Reports Server,
  [NTRS record](https://ntrs.nasa.gov/citations/20230009613). Used as the
  flight-relevant xenon Hall-thruster comparison branch.
- The EMLEO tether screen's 1,500/2,000 s specific impulses, 15/20 t installed
  propulsion allocations, replacement fractions, and 25/100/300 m/s-year
  stationkeeping cases are exposed repository sensitivity assumptions. They
  are not values established by either source and must be replaced by a solved
  finite-thrust design before promotion.

## Lunar mass-driver packet targeting

- Heppenheimer, T. A., and Kaplan, D., “Guidance and Trajectory Considerations
  in Lunar Mass Transportation,” *AIAA Journal*, 15, 1977,
  [NASA NTRS](https://ntrs.nasa.gov/citations/19770047055). Used as precedent
  for coupling launch-site geometry, ballistic targeting, launch dispersion,
  arrival velocity, catcher orbit, and stationkeeping. The repository's new
  fixed-rail phase scan is a screening implementation of that problem class,
  not a reproduction of the paper's L2 catcher design.
- Janhunen, P., “Launching Mass from the Moon Helped by Lunar Gravity
  Anomalies,” preprint 2024; *Journal of the British Interplanetary Society*,
  78, 2025, [arXiv:2410.09616](https://arxiv.org/abs/2410.09616),
  [doi:10.59332/jbis-078-08-0290](https://doi.org/10.59332/jbis-078-08-0290).
  Used for three explicit east-nearside equatorial site seeds, a full-GRAIL
  passive-packet reproduction target, and the gravity-degree convergence
  test. Its maximum-10-degree surface access criterion is not treated as proof
  of an approximately 11 km precision mass-driver track.
- Ehresmann, M., et al., “Lunar Based Massdriver Applications,” *Acta
  Astronautica*, 134, 2017,
  [doi:10.1016/j.actaastro.2017.02.007](https://doi.org/10.1016/j.actaastro.2017.02.007).
  Used to define equatorial Oceanus Procellarum as an independent mare-based
  constructability region, not as a prequalified site.
- Nottke, T. E., and Bilby, C. C., *A Superconducting Quenchgun for Delivering
  Lunar Derived Oxygen to Lunar Orbit*, NASA-CR-185161, 1990,
  [NASA NTRS](https://ntrs.nasa.gov/citations/19900012490). Used as a later
  launcher power, cadence, and support-system cross-check; its technology and
  trajectory are not the current design.
- McNab, I. R., and McGlasson, B. T., “Lunar Electromagnetic Mass Accelerator
  (LEMMA): An Initial Concept Assessment,” *IEEE Transactions on Plasma
  Science*, 2022,
  [doi:10.1109/TPS.2022.3176218](https://doi.org/10.1109/TPS.2022.3176218).
  Used for modern launcher-engineering parameter ranges after trajectory and
  terrain screening.

## Lunar topography and passive tip clearance

- Neumann, G. (2024), *LOLA MOON_PA gridded dataset*, NASA Goddard Planetary
  Geodesy Data Archive, [doi:10.60903/LOLA_PA](https://pgda.gsfc.nasa.gov/products/95).
  The dataset defines elevations relative to the 1737.4 km lunar reference
  radius. The tether-access safety screen uses the global 10.78 km high-point
  envelope reported in the LOLA-derived USGS lunar topographic map, plus a
  separate 5 km engineering reserve.
- Hare, T. M., Hayward, R. K., Blue, J. S., Archinal, B. A., Robinson, M. S.,
  Speyerer, E. J., Wagner, R. V., Smith, D. E., Zuber, M. T., Neumann, G. A.,
  and Mazarico, E. (2015), *Image Mosaic and Topographic Map of the Moon*,
  USGS Scientific Investigations Map 3316,
  [doi:10.3133/sim3316](https://doi.org/10.3133/sim3316). Its LOLA-derived
  elevation scale runs from about −9.13 to +10.78 km relative to the reference
  sphere.
- Barker, M. K., Mazarico, E., Neumann, G. A., Zuber, M. T., Haruyama, J., and
  Smith, D. E., *SLDEM2015: A 60 m/pixel global lunar digital elevation model*,
  [NASA PGDA](https://pgda.gsfc.nasa.gov/products/54), with derived
  [slope and azimuth products](https://pgda.gsfc.nasa.gov/products/67). Used
  for first-pass 11 km alignment screening. Global grids do not replace local
  stereo products or a final site survey.

## Lunar oxygen buildout anchor

- Sanders, G. B. (2022), *NASA ISRU Plans*, COSPAR presentation,
  [NASA NTRS 20220008799](https://ntrs.nasa.gov/api/citations/20220008799/downloads/NASA%20ISRU%20Plans_Sanders_COSPAR-Final.pdf).
  The staged DARE buildout uses the published 10.5 t oxygen/year plant point:
  4,142 kg total plant mass and 21,510 W operating power, including the table's
  excavation, processing, liquefaction, and thermal-control allocation. Whole
  train replication is a repository planning rule. The source does not
  validate linear scaling to hundreds or thousands of trains, continuous site
  power, lunar-night storage, plant availability, spares, or depot capacity.

- The buildout's reusable LOX tanker retains the Robertson et al. 15 t payload,
  9.8 t dry mass, 24.6 t propellant-capacity, 450 s, LOX/LH2 lander anchor
  already listed above. Its surface-to-orbit oxygen and Earth-hydrogen fixed
  point is a repository calculation, not a result quoted by Robertson et al.

## L1 compute and power loop

The values below are anchors for `lunar_trade/l1_loop.py`. Every other input
there is an authored planning value.

- Turyshev, S. G., *Orbital Data Centers: Spacecraft Constraints and Economic
  Viability*, 2026, [arXiv:2604.27197](https://arxiv.org/abs/2604.27197).
  About 34-59 kg per kW of delivered compute; the model uses 40 t/MW. Read
  through its abstract and secondary coverage, not the full derivation.
- [Energy model of lunar oxygen production](https://publikationen.bibliothek.kit.edu/1000180152/157902327):
  24.3 +/- 5.8 kWh per kg of liquid oxygen at 10 wt% ilmenite. The Sanders
  train above implies about 18 kWh/kg. The model's 50 kWh/kg of finished goods
  is an authored allowance above these; no source for finished lunar solar
  cells or satellites was found.
- Metzger et al., *Affordable, Rapid Bootstrapping of the Space Industry and
  Solar System Civilization*, 2013,
  [arXiv:1612.03238](https://arxiv.org/abs/1612.03238). Modeled growth of about
  threefold per year, used only to compare the reference doubling time.
- NASA surface laser power-beaming poster,
  [NTRS 20240004581](https://ntrs.nasa.gov/api/citations/20240004581/downloads/Surface%20Laser%20LSIC%20poster-with%20affiliations.pdf):
  1.07 micrometer fiber laser at 40% electrical-to-optical efficiency. Capture
  (90%) and receiver (50%) efficiency are authored.
- Transport factors reuse this repository's `reusable lander + lunar LOX at
  LEO` lifecycle row and its 2.49 t/t chemical lunar-interface factor.

## Near-side industry by building type

Anchors for `lunar_trade/l1_industry.py`. The two chip fabs' plant mass, energy
and chip needs are authored; no source was found for them.

- Metzger et al., *Affordable, Rapid Bootstrapping of the Space Industry and
  Solar System Civilization*, [arXiv:1612.03238](https://arxiv.org/abs/1612.03238),
  Table 2 (full text read): masses, electronics, power and rates for
  excavators, chemical plants, metals refinery, solar-cell manufacturer,
  printers and robonauts, plus 2,000 kg of power distribution per 7.7 t set.
  The paper uses a "crudeness factor" of 2.5 for Generations 2.0 and 2.5, 40%
  operation at equatorial sites, and calls its 0.5 kg/h printing rate high.
- IEA PVPS Task 12, *Life Cycle Inventories and Life Cycle Assessments of
  Photovoltaic Systems*, 2020,
  [report](https://iea-pvps.org/wp-content/uploads/2020/12/IEA-PVPS-LCI-report-2020.pdf):
  11 kWh/kg metallurgical silicon (1.13 kg used per kg), 49 kWh/kg solar-grade
  silicon (China row), 32 kWh/kg Czochralski ingot, 0.595 kg silicon per m2,
  4.92 kWh/m2 wafering and 17.7 kWh/m2 cells. That is about 78 kWh/m2. At an
  authored 20% efficiency and 10 t/MW a panel is 2.7 kg/m2, so about
  29 kWh/kg.
- Refining uses 25 kWh/kg, rounded from the lunar-oxygen energy model above
  (24.3 kWh/kg of oxygen) and applied to metal and silicon as an allowance. It
  replaces the lower figure implied by Metzger's table (about 5 kWh/kg).
- Oxygen plant: Ikeya et al., [arXiv:2408.04936](https://arxiv.org/abs/2408.04936),
  10 t of oxygen a year from a 4,265 kg, 79.5 kW carbothermal plant, 30% margins,
  power and radiators excluded, about 200 working days a year, south pole. Table
  values were read through an automated summary and should be rechecked.
- Aerobrake at 15 to 20% of entering mass:
  [NASA TP-3065](https://ntrs.nasa.gov/api/citations/19910005995/downloads/19910005995.pdf)
  and [NASA TM-102854](https://ntrs.nasa.gov/api/citations/19910013894/downloads/19910013894.pdf),
  from search excerpts, not the full reports.
- Total tether system under 30 times payload: Hoyt and Forward,
  [US patent 6,173,922](https://patents.justia.com/patent/6173922), from a search excerpt.
- Tug thrusters, all read from search excerpts, not the papers:
  argon, 2,500 s and 50%, [SpaceX figures via ISPreview](https://www.ispreview.co.uk/?p=33808);
  oxygen, 2,874 s and 17% at 2,238 W with 27.0 mN measured,
  [Acta Astronautica 203, 2023](https://www.sciencedirect.com/science/article/pii/S0094576522006713)
  (thrust, speed and power agree with 17%);
  oxygen with krypton, 3,118 s and 24.4% at 3,200 W,
  [AQUAHET](https://www.sciencedirect.com/science/article/pii/S0094576525003935);
  oxygen, about 1,000 s and 9%, [JSASS 2003](https://ui.adsabs.harvard.edu/abs/2003JSASS..51..606N/abstract);
  magnesium, 2,420 s and 21%, [Hopkins and King](https://digitalcommons.mtu.edu/michigantech-p/13979);
  vacuum arc, 2,360 s and 10%, [Acta Astronautica 2020](https://www.sciencedirect.com/science/article/abs/pii/S0094576520301405),
  cathode metal not stated in the excerpt.
- Aluminum-oxygen hot-fire tests: [NASA 1994](https://ntrs.nasa.gov/citations/19940017287).
- HITRAN line list, [hitran.org](https://hitran.org): oxygen A-band
  (12,950-13,200 per cm), carbon dioxide (2,280-2,400) and water vapor
  (5,250-5,450), main isotopologues. Fetched by `lunar_trade/beam_safety.py`,
  not redistributed here; file hashes are in the manifest. Atmosphere is the
  1976 US Standard Atmosphere.
- Fraunhofer ISE,
  [68.9% laser power cell](https://www.ise.fraunhofer.de/en/press-media/press-releases/2021/record-efficiency-68-9-percent-for-gaas-thin-film-photovoltaic-cell.html),
  gallium arsenide at 858 nm. The model keeps a 50% receiver.
- Fab outputs, tug mass and exhaust speed, miss rate, chase effort and L1 yard
  protection are authored.
- The equatorial Oceanus Procellarum launcher study is Ehresmann et al. (2017),
  cited in the near-side literature review.

## Planning proxies—not validated designs

The following remain exposed assumptions or sensitivities rather than sourced
vehicle designs:

- oxygen-plant availability, replacement rate, and linear scaling beyond the
  sourced 10.5 t/y train point;
- surface-power generation/storage specific mass and site darkness closure;
- oxygen shuttle and depot dry mass, turnaround, TPS loss, and aerocapture;
- transfer-stage dry/propellant ratios and cryogenic losses;
- lunar tether terminal kit, replacement rate, reset time, absolute taper and
  catch-load sizing;
- Earth-tether hub mass, event mass, efficiency, reset and replacement rate;
- mature mass-driver, mining/refining, power and surface-support masses;
- failure rates, spares, learning curves, costs and schedules.

Every reference run writes these values into its manifest or result tables.
They should be perturbed or replaced before using the model for design
commitments.
