# Sources and assumption provenance

This repository separates published or externally maintained inputs from
planning proxies and new calculations. A citation is not a claim that the
reference design is flight-ready; it identifies the source or scaling anchor.

## Orbit dynamics and planetary data

- Russell, R. P., and Lara, M., “Long-Lifetime Lunar Repeat Ground Track
  Orbits,” *Journal of Guidance, Control, and Dynamics*, 30(4), 982–993,
  2007. [doi:10.2514/1.27104](https://doi.org/10.2514/1.27104). Published
  73- and 328-cycle families are catalog anchors. States reconstructed from
  scalar elements in this repository are controls, not reproductions of the
  papers’ Cartesian initial states.
- NASA GSFC, [GRGM1200B lunar gravity products](https://pgda.gsfc.nasa.gov/products/50).
  Production propagation truncates the model at degree and order 50; selected
  convergence runs compare higher truncations.
- JPL/NAIF, [generic SPICE kernels](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/).
  DE440s supplies Earth/Sun ephemerides and the DE440 lunar orientation
  kernels define the principal-axis and Mean-Earth frames. Kernel filenames
  and SHA-256 checksums are pinned in `lunar_trade/high_fidelity.py`.
- Meng et al., high-elliptical lunar frozen-orbit reference,
  [doi:10.7527/S1000-6893.2023.29926](https://hkxb.buaa.edu.cn/EN/10.7527/S1000-6893.2023.29926).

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
  The first-order Lunavator exchanges a 2.5 t payload using an 11.765 t tether,
  15 t central facility, and 15 t counterbalance. Linear scaling to the 15 t
  reference event gives approximately 70.6 t cable-only, 160.6 t cable plus
  central facility, a 90 t counterbalance, and 250.6 t total. The lifecycle
  reference rounds the Earth-supplied cable-plus-facility allocation to 161 t
  and records the 90 t counterbalance as lunar ISRU stock. This linear scaling
  is a repository inference and architecture anchor, not a completed structural
  design.
- Sorensen, K. F., *Momentum eXchange Electrodynamic Reboost (MXER) Tether
  Technology Assessment Group Final Report*, NASA, 2005.
  [NASA NTRS PDF](https://ntrs.nasa.gov/api/citations/20060004772/downloads/20060004772.pdf).
  Used to anchor Earth-tether mass/cadence sensitivities. The repository has
  not yet solved a 400 km, 28.5° Earth-tether trajectory.

## Planning proxies—not validated designs

The following remain exposed assumptions or sensitivities rather than sourced
vehicle designs:

- oxygen-plant output and replacement rate;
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
