# End-to-end cislunar logistics network trade

## Outcome

This run closes mass accounting and sizes the Earth-tether recharge stream
against separate orbital-energy and angular-momentum equations. It does **not**
yet prove tether geometry, aerocapture, fixed-rail packet targeting, or reliable
operations. Results are accounting-feasible architecture hypotheses.

The reusable designs deliver 7,766–755,451 primary t/year
in the searched grid; direct MDR cases deliver 75,391–154,947 primary t/year.
The Earth-tether surrogate requires recharge catch mass equal to 9.2%–46.7%
of primary shuttle cargo per cycle. This is a system driver, not a rounding term.

## Common scenario

- Lunar electrical power: 300 MW
- Mass-driver duty cycle: 60%
- Surface production ceiling: 1,000,000 t/year
- Shuttle Isp: 450 s
- Packet/recharge Isp: 230 s
- Earth tether handoff altitude: 1200 km
- Recharge targeting allowance: 200 m/s
- Direct-MDR cadence surrogate: 100 t packets × 24/day over 350 days/year
- Earth cargo allocation: 50% LEO, 20% MEO-transfer, 30% GTO

## Run accounting

- Evaluated: 8,757 designs ({'direct_mdr': 9, 'reusable_network': 8748})
- Accounting-feasible: 2,925
- Rejected by closure gates: 5,832
- Rejection reasons: {'Earth-tether angular-momentum balance does not close': 2916, 'Earth-tether energy balance does not close': 2916}
- Nondominated: 29 ({'direct_mdr': 1, 'reusable_network': 28})
- Reusable-network bottlenecks: {'shuttle_fleet': 2700, 'surface_production': 216}

## Representative solutions

| Selection | Architecture | Lunar node / baseline | Primary t/year | Driver kWh/primary kg | Lunar propellant kg/primary kg | Recharge/primary | Orbital infrastructure t* | P95 latency d | Bottleneck |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| Direct Min Propellant | direct_mdr | original_GitHub_CAM_surrogate | 154,947 | 5.11 | 3.99 | — | 1,000 | 9.4 | MDR_launch_cadence |
| Network Max Throughput | reusable_network | rgt_seed_n95_hp150 | 755,451 | 1.05 | 0.16 | 9.2% | 8,394 | 31.7 | surface_production |
| Network Min Energy | reusable_network | rgt_seed_n144_hp100 | 547,500 | 0.99 | 0.18 | 9.4% | 5,899 | 41.0 | shuttle_fleet |
| Network Min Infrastructure | reusable_network | rgt_seed_n144_hp100 | 18,250 | 1.05 | 0.19 | 14.9% | 1,420 | 41.0 | shuttle_fleet |
| Network Constrained Compromise | reusable_network | rgt_seed_n144_hp100 | 109,500 | 0.99 | 0.18 | 9.4% | 1,820 | 41.0 | shuttle_fleet |

*Infrastructure mass is a sizing proxy. Tether taper, structural dynamics,
shielding, docking hardware, TPS qualification, and spares are not closed.

### Representative design variables

| Selection | Shuttle payload t | Shuttle dry/payload | Fleet | Aerobrake d | Earth-tether energy efficiency | Angular efficiency | Tether/payload mass ratio | Direct case |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Direct Min Propellant | — | — | — | — | — | — | — | 3000 m/s onboard; 2.33 km/s driver |
| Network Max Throughput | 5,000 | 8% | 12 | 3 | 0.95 | 0.95 | 5 | — |
| Network Min Energy | 5,000 | 8% | 6 | 3 | 0.95 | 0.95 | 5 | — |
| Network Min Infrastructure | 500 | 8% | 2 | 3 | 0.60 | 0.60 | 5 | — |
| Network Constrained Compromise | 500 | 8% | 12 | 3 | 0.95 | 0.95 | 5 | — |

## Interface ledger

| Flow | Source | Sink | Accounted quantities | Remaining physical solve |
|---|---|---|---|---|
| Bulk cargo | Lunar surface | Lunar node | launched mass, packet propellant, driver energy, wait | fixed-rail numerical rendezvous and covariance |
| Aggregated load | Lunar node | Earth-transfer shuttle | cargo packaging, shuttle departure propellant | docking, loading, finite burns |
| Loaded shuttle | Lunar node | Earth distribution | transfer time, aerobrake time, TPS replacement | six-DOF aerocapture and thermal life |
| Customer cargo | Shuttle | LEO/MEO/GTO interfaces | distribution packet propellant and hardware | release states and destination-specific transfers |
| Empty shuttle | Earth orbit | Lunar transfer | tether energy and angular-momentum demand | tether dynamics, catch window, throw targeting |
| Recharge cargo | Lunar surface | Earth tether | driver energy, targeting propellant, catch mass | Moon-to-catch trajectory and post-catch disposition |
| Fragile hardware | Surface ↔ lunar node | Lunar tether | flow rate and tether mass proxy | bidirectional capture and momentum restoration |
| Returning shuttle | Lunar transfer | Lunar node | lunar capture propellant | numerical lunar arrival and docking |

## What the model falsifies already

1. The Earth tether cannot be treated as free propulsion. In the symmetric
   surrogate, recharge catch mass is approximately empty-shuttle throw mass
   divided by transfer efficiency. Shuttle dry fraction and retained return
   propellant therefore directly set the recharge stream.
2. The lowest packet-cleanup Δv does not automatically maximize network
   throughput. Fleet cycle time, shuttle dry fraction, Earth-tether efficiency,
   surface production, and driver power can each become the active constraint.
3. Aerobraking is propellant-light but not operations-free. Increasing the
   aerobraking allowance increases fleet inventory and can move the bottleneck
   from lunar production or power to shuttle cadence.
4. Credited recharge cargo is reported separately. Primary throughput cannot
   be inflated by calling momentum-balancing mass customer cargo.
5. Of the searched reusable cases, mismatched energy and angular-momentum
   transfer efficiencies fail the algebraic closure gate. Equal efficiencies
   are not a physical claim; they identify the catch/throw coupling that the
   next signed-trajectory solve has to reproduce or actively manage.

## Audit and stopping rules

- Mass closure residual must remain below numerical precision.
- Earth-tether energy and angular-momentum residuals must each be below 1e-9
  in this algebraic model; later trajectory models must use dimensional tolerances.
- Direct MDR hardware is excluded from primary cargo and shown only in credited delivery.
- A reusable design is not promoted on these results alone. It next needs a
  signed Earth-tether catch/throw trajectory and thermal aerocapture feasibility.
- If the numerical Earth-tether solver cannot close both balances with a
  useful post-catch recharge trajectory, the Earth-tether return loop is rejected.
- If fixed-rail packet targeting cannot achieve the lunar-node capture envelope
  over the required powered windows, that node orbit is rejected regardless of
  its analytic packet propellant result.
- One-at-a-time scenario sensitivity for lunar power, driver duty cycle,
  surface production, direct-MDR cadence, recharge targeting, and TPS
  replacement is recorded in `network_sensitivity.csv`.

## Next fidelity promotions

1. Earth-tether signed catch/throw geometry and hub-state cycle closure.
2. Loaded-shuttle aerocapture corridor, TPS mass, cooling, and release-orbit sequence.
3. Fixed-rail numerical packet targeting against the maintained lunar ephemeris.
4. Lunar arrival/capture for the empty shuttle.
5. Discrete-event queues, failures, spares, missed catches, and disposal states.
