# DARE-like 3-D orbit/site/tether serviceability screen

> **Decision boundary:** The hub propagation uses GRGM1200B/DE440, lower-port rows use rigid-tip impulsive Lambert transfers, upper-port rows are lunar incoming-asymptote diagnostics, and plane-control rows are kinematic rigid-rotor bounds. No row is a flexible capture, Earth-to-Moon transfer, terrain, or clean-miss proof.

## Outcome

This run replaces the every-perilune availability assumption with an explicit calendar of rigid upper/lower endpoint states. Lower events receive solved screening credit only when both directions clear the spherical terminal-altitude floor and meet the selected delta-v cap. Upper events remain conditional because an unbound lunar tip state and Earth-line angle do not close a finite Earth-to-Moon transfer or collision-safe miss corridor.

The DARE publication describes a 50 x 125 km, 0-3 degree frozen family with far-side perilune bounded near 180 +/- 20 degrees, but it does not provide a complete epoch-tagged Cartesian state for direct reproduction. This run therefore tests an explicitly constructed 1.5 degree, 180 degree seed rather than claiming exact reproduction.

## Force model and reusable fixtures

- Epoch: `2039 JAN 01 00:00:00 TDB`.
- Propagation: 109.29 days, GRGM1200B degree/order 50, DE440 Earth/Sun and lunar orientation.
- Operational calendar: first 30.00 days.
- Safety interval: 4.00 lunar months using the partially retracted radial extent recomputed from propagated minimum hub altitude.
- Orbit ephemerides and surface sites are independent fixtures. The same runner includes a 20-degree-offset far-side site and, unless disabled, an equal-energy near-side longitude control.
- Rotor inertia: 1.084e+14 kg m2, obtained by scaling the point-end/uniform-arm 166.49 t structural proxy to the 190.04 t capture-adjusted rotor. This is not a flexible structural model.

## Orbit safety

| Orbit | Role | Min/max hub altitude | First sampled impact | Pericenters | Partial-retraction stroke | Configured safety-interval geometry gate |
|---|---|---:|---:|---:|---:|---:|
| dare_constructed_farside | architecture anchor | 49.35 / 123.97 km | no_sampled_impact d | 1346 | 11.43 km | True |
| same_geometry_nearside_control | same-energy longitude control | -22.63 / 196.21 km | 10.437020328631338 d | 1350 | 45.00 km | False |

This is a global reference-sphere/terrain-envelope gate. It does not include a local DEM, flexible tether excursion, reel jam, or initial-state propagation dispersion.

## Site access and terminal transfers

| Orbit / site | Events | within 25/50/100/250 km | Lower bidirectional delta-v min/P50/P95 | Qualified at 100/250/500/750 m/s | Upper vinf P50/P95 | Earth-line angle P50/P95 |
|---|---:|---:|---:|---:|---:|---:|
| dare_constructed_farside / farside_180 | 370 | 66 / 254 / 282 / 370 | 145.49309586591883 / 510.9249929677012 / 972.5919941795116 m/s | 0 / 8 / 163 / 275 | 0.7983340217761972 / 0.8003693224672206 km/s | 36.9347451711686 / 40.84214745301739 deg |
| dare_constructed_farside / farside_160_offset | 370 | 0 / 0 / 0 / 0 | unavailable / unavailable / unavailable m/s | 0 / 0 / 0 / 0 | 0.7983340217761972 / 0.8003693224672206 km/s | 36.9347451711686 / 40.84214745301739 deg |
| same_geometry_nearside_control / nearside_0_control | 129 | 1 / 1 / 2 / 5 | 145.49310963045556 / 848.5195233887925 / 1149.4306296077252 m/s | 0 / 1 / 1 / 2 | 0.8277202867713235 / 0.8453545442223974 km/s | 142.60057504413325 / 173.35617098124183 deg |

The Earth-line angle is diagnostic only. A large angle is not an automatic rejection and a small angle is not a transfer solution; the arrival B-plane, finite corrections, navigation covariance, and clean-miss corridor remain open.

## Plane-following control bound

| Orbit / site | Frame | Max/P95 plane step | Max/P95 average torque | Ideal spin-energy change |
|---|---|---:|---:|---:|
| dare_constructed_farside / farside_180 | J2000_inertial | 0.020703 / 0.020632 deg | 2.073e+05 / 2.066e+05 N m | 0.0 GJ |
| dare_constructed_farside / farside_180 | MOON_ME_body_fixed | 0.019207 / 0.019139 deg | 1.923e+05 / 1.916e+05 N m | 0.0 GJ |
| dare_constructed_farside / farside_160_offset | J2000_inertial | 0.020703 / 0.020632 deg | 2.073e+05 / 2.066e+05 N m | 0.0 GJ |
| dare_constructed_farside / farside_160_offset | MOON_ME_body_fixed | 0.019207 / 0.019139 deg | 1.923e+05 / 1.916e+05 N m | 0.0 GJ |
| same_geometry_nearside_control / nearside_0_control | J2000_inertial | 0.024630 / 0.023510 deg | 2.478e+05 / 2.364e+05 N m | 0.0 GJ |
| same_geometry_nearside_control / nearside_0_control | MOON_ME_body_fixed | 0.052604 / 0.051793 deg | 5.277e+05 / 5.196e+05 N m | 0.0 GJ |

The zero ideal spin-energy change is the important conceptual result: changing the angular-momentum direction does not require spinning the rotor down and back up. The reported torque is the full sampled normal-following requirement before natural gravity-gradient torque is credited, and it is not yet an actuator mass or power design.

## Calendar-aware schedules

| Orbit / site | Valid horizon | Lower cap | Sequence | Complete cycles | Events/cycle | Max event gap | Conditional upper evidence | Promoted |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| dare_constructed_farside / farside_180 | 30.00 d | 100 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 100 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 250 m/s | unilateral_40t_import_two_lower_pickups | 2 | 3 | 0.08 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 250 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.08 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 500 m/s | unilateral_40t_import_two_lower_pickups | 54 | 3 | 5.03 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 500 m/s | matched_40t_10t_lower_terminal | 16 | 10 | 5.03 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 750 m/s | unilateral_40t_import_two_lower_pickups | 91 | 3 | 0.08 d | True | False |
| dare_constructed_farside / farside_180 | 30.00 d | 750 m/s | matched_40t_10t_lower_terminal | 27 | 10 | 0.08 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 100 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 100 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 250 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 250 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 500 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 500 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 750 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| dare_constructed_farside / farside_160_offset | 30.00 d | 750 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 100 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 100 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 250 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 250 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 500 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 500 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.00 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 750 m/s | unilateral_40t_import_two_lower_pickups | 0 | 3 | 0.08 d | True | False |
| same_geometry_nearside_control / nearside_0_control | 10.44 d | 750 m/s | matched_40t_10t_lower_terminal | 0 | 10 | 0.08 d | True | False |

Every scheduled event occupies a distinct propagated perilune opportunity before any sampled impact. The matched 40 t exchange uses one upper capture, four 10 t lower deliveries, four 10 t lower pickups, and one upper throw. The unilateral case uses one upper capture and two lower pickups. No schedule receives simultaneous-event credit.

## Local event dispersion

The best geometric opportunity for each orbit/site pair was dispersed 1000 times using 0.1 km one-sigma position, 0.1 m/s one-sigma velocity, and 0.05 degree one-sigma spin phase. These rows test endpoint sensitivity and random-seed reproducibility only; they do not receive long-horizon initial-state propagation credit.

## Falsification and next gates

- Stop treating the constructed seed as the DARE orbit if a recovered paper/design state fails GRGM1200B/DE440 degree and epoch sweeps, or if no locally corrected state reproduces the reported bounded far-side perilune family.
- Reject a fixed surface site at a chosen vehicle budget when the propagated calendar cannot supply the required independent lower events with charged P95 correction propellant.
- Do not promote matched cycles until a common Earth-interface multiple-shooting solve verifies the upper arrival/throw states and collision-safe clean misses.
- Replace the rigid plane-following torque bound with a distributed flexible model including natural gravity-gradient torque, capture impulse, reel motion, actuator saturation, and momentum dumping.
- Replace the local event dispersion with propagated initial-state, navigation, launch, and capture Monte Carlo plus missed-shot terrain footprints.
- Compare the far-side seed, near-side equal-energy control, offset sites, and future orbit fixtures on identical event, propellant, safety, and evidence boundaries.
