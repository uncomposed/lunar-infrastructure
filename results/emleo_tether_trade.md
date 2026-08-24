# Conditional lunar-tether EMLEO orbit/arm trade

## Decision boundary

The objective is ten-year Earth-origin mass delivered through reference LEO for 500 t/y of useful surface equipment. Initial and recurring EMLEO remain separate. The arm is a decision variable from 25 to 200 km; 200 km is a cap, not a requirement.

No row is operationally promoted. `conditional_only_high_fidelity_gates_open` means only the analytic geometry, theoretical periapsis count, and retracted global-clearance proxy pass. Same-site access, finite-thrust orbit control, local terrain, flexible dynamics, momentum reset, and severance disposal remain open hard gates.

## Lowest conditional lifecycle EMLEO in each propulsion sensitivity

| Stationkeeping | Assumed control Δv/y | Arm / tip altitude | Hub orbit | Capture Δv | Terminal Δv | Initial EMLEO | Recurring EMLEO | 10-y EMLEO / surface tonne |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| imported_xenon_ep | 25 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 437 t | 1245 t/y | 2.578 |
| imported_xenon_ep | 100 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 437 t | 1248 t/y | 2.583 |
| imported_xenon_ep | 300 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 437 t | 1254 t/y | 2.595 |
| lunar_oxygen_ep | 25 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 448 t | 1245 t/y | 2.580 |
| lunar_oxygen_ep | 100 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 448 t | 1245 t/y | 2.580 |
| lunar_oxygen_ep | 300 m/s | 100 / 5 km | 105 × 20000 km | 227 m/s | 126 m/s | 448 t | 1245 t/y | 2.580 |

These minima are conditional comparisons, not selected orbits. A high-apolune row can win the analytic EMLEO screen by lowering capture mass while failing the real same-site or control problem.

## Active-constraint sensitivity

The conditional minimum sits close to the 50 m/s² tip-acceleration cap and at the largest tested apolune. Tightening either assumption materially changes the preferred arm/orbit, so neither boundary may be treated as a settled optimum.

| Tip-acceleration cap | Lowest-EMLEO arm / tip / apolune | Actual acceleration | Capture Δv | 10-y EMLEO / surface tonne |
|---:|---:|---:|---:|---:|
| 20 m/s² | 200 / 5 / 5000 km | 18.4 m/s² | 405 m/s | 2.723 |
| 30 m/s² | 150 / 10 / 20000 km | 30.0 m/s² | 230 m/s | 2.605 |
| 40 m/s² | 125 / 5 / 20000 km | 36.6 m/s² | 228 m/s | 2.592 |
| 50 m/s² | 100 / 5 / 20000 km | 46.5 m/s² | 227 m/s | 2.583 |

| Maximum tested apolune | Lowest-EMLEO arm / tip / apolune | Tip acceleration | Capture Δv | 10-y EMLEO / surface tonne |
|---:|---:|---:|---:|---:|
| 2000 km | 75 / 5 / 2000 km | 45.4 m/s² | 551 m/s | 2.785 |
| 5000 km | 100 / 5 / 5000 km | 39.4 m/s² | 397 m/s | 2.690 |
| 10000 km | 100 / 5 / 10000 km | 43.5 m/s² | 297 m/s | 2.626 |
| 20000 km | 100 / 5 / 20000 km | 46.5 m/s² | 227 m/s | 2.583 |

## Mass model

`Lifecycle EMLEO = initial EMLEO + lifetime × recurring EMLEO`.

Recurring EMLEO contains inbound equipment and its TLI/capture stages, Earth-origin terminal kits and terminal propellant, imported stationkeeping propellant, and Earth-origin hardware replacements. Lunar terminal and stationkeeping propellant demand is reported separately and is not silently counted as free production capacity.

The cable-mass proxy is anchored to Hoyt's 200 km, 11.765 t cable for a 2.5 t event, scaled to the 15 t event. Cable mass then varies as `arm length × tip speed²`; the central facility remains fixed. This is an exposed ranking proxy, not a taper or flexible-structure solution.

The terminal case assumes lunar LOX with Earth-origin fuel, so one seventh of ideal terminal propellant is charged to Earth and six sevenths becomes lunar oxygen demand. The oxygen-electric case charges no recurring Earth feed mass for stationkeeping, but requires shared lunar oxygen capacity and remains a research-technology branch.

## Audit and falsification

- Re-run every conditional Pareto row in the perturbed same-site event search; reject rows that cannot provide the required complete annual events.
- Replace the assumed 25/100/300 m/s-y stationkeeping sensitivities with solved finite-thrust control, including thrust-time, power, momentum-reset, and attitude authority.
- Replace the cable proxy with a tapered, flexible, fatigue- and capture-load-qualified tether mass. Reject the architecture if replacement EMLEO erases capture/terminal savings.
- Close local five-kilometer clearance against surveyed terrain, navigation error, flex envelope, retrieval time, and safe severance trajectories.
- Gate lunar-oxygen EP on measured efficiency and life; compare the same orbit against imported xenon rather than granting oxygen zero Earth-mass cost by assumption.

Machine-readable rows: `emleo_tether_trade.csv`. Assumptions and run identity: `emleo_tether_trade_manifest.json`.
