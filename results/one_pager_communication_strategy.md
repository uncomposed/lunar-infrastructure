# Communication strategy for the lunar logistics one-pager

## Diagnosis

The current one-pager begins at the evaluation layer: optimized performance,
reference-orbit identifiers, and comparison against a direct-MDR surrogate. A
new reader has not yet built the mechanism model needed to interpret any of
those results. The comparison therefore creates cognitive debt before it
creates value.

The redesigned page should answer, in order:

1. What physical problem forces this architecture?
2. What does each component do, and where does its energy come from?
3. How can the system be built before the mass driver exists?
4. What changes after the mass driver reaches high-rate operation?
5. Which elements are core, which are optional, and which are still hypotheses?

## Reader model

### Primary readers

- **Space-interested generalist:** knows rockets and lunar resources, but not
  momentum-exchange tethers. Needs a plain-language mechanism and a visible
  energy ledger.
- **Aerospace or ISRU practitioner:** will test the trajectory, power, process,
  and mass-accounting claims. Needs typed assumptions, interfaces, and explicit
  open gates.
- **Capital, program, or policy reader:** asks what must be deployed first, what
  becomes reusable, what is optional, and what failure would invalidate the
  thesis. Needs a bootstrap sequence and stopping rules.

### Required mental-model transitions

| Reader starts with | Page must establish | Evidence of success |
|---|---|---|
| “A mass driver is a cheap launcher.” | It is an electrically powered throughput machine; every launched kilogram consumes driver energy and production capacity. | Reader can explain why packet propellant and expendable hardware are costly even if made on the Moon. |
| “A tether is a cable elevator.” | A rotating tether is a momentum-exchange flywheel/crane: a catch or release changes the tether's spin/orbit, so the cycle must be balanced or reboosted. | Reader asks where the counterflow or reboost comes from. |
| “Build the driver, then exports begin.” | A lunar tether can import complex equipment with a low terminal-velocity interface and lift early lunar mass before the driver is complete. | Reader can state the bootstrap loop without referring to the mature system. |
| “ISRU means manufacture everything on the Moon.” | Work should be located by comparative advantage: move only as much unwanted mass as necessary, but shift power-intensive or high-complexity work when continuous power, maintainability, or terrestrial supply chains dominate. | Reader distinguishes mining/beneficiation, refining, manufacturing, and electronics. |
| “Tethers provide free propulsion.” | The surface driver, onboard propellant, mass counterflows, and aerobraking supply or remove energy; tethers transfer momentum rather than creating it. | Reader can identify the source or sink for each velocity change. |
| “Both tethers are required.” | The lunar tether is the bootstrap/reuse interface; the Earth tether is an optional propellant-saving extension with its own recharge stream and closure risk. | Reader can remove the Earth tether and still describe the core architecture. |

## Typed architecture model

### Resources and constraints

- Surface electrical power, duty cycle, production rate, imported precision
  hardware, propellant, tether material, orbital solar availability, and thermal
  rejection.
- Long lunar nights make high-duty-cycle surface processing expensive unless a
  polar illumination, storage, or nuclear-power architecture closes.
- At fixed injection speed, mass-driver energy is linear in launched mass:
  `E_electrical/m = v^2/(2η)`. This is the causal reason to minimize propellant
  and expendable flight hardware in each packet.

### Mechanisms

- The mass driver supplies the dominant packet velocity electrically.
- Small packet propulsion corrects launch and timing errors and matches the
  lunar node.
- The lunar tether exchanges momentum between inbound complex equipment,
  outbound lunar mass, and returned packet hardware.
- The shuttle aggregates cargo and isolates the bulk packet system from the
  Earth-transfer vehicle.
- Aerobraking can remove loaded-shuttle orbital energy near Earth.
- The optional Earth tether exchanges lunar recharge mass for the empty
  shuttle's Moonward throw.

### Work types and locations

- **Lunar surface:** excavation, sorting, beneficiation, compaction, rugged
  feedstock preparation, and only those refining steps justified by discarded
  mass or a surface-specific process advantage.
- **Lunar orbit/libration:** candidate location for power-intensive separation,
  refining, and aggregation when illumination continuity and maintainability
  beat the cost of transporting feedstock and rejecting heat.
- **Earth supply chain:** low-mass, high-complexity electronics, sensors,
  actuators, bearings, and precision spares until lunar manufacturing is
  demonstrably competitive.

The aluminum-oxide example must be labeled a process-location hypothesis. Real
lunar feedstock is mixed regolith, so beneficiation yield, gangue mass, oxygen
and metal recovery, thermal rejection, and product demand determine whether
surface concentration plus orbital reduction beats surface refining or raw
regolith shipment.

## Recommended page narrative

1. **Lead with the governing trade:** driver energy and throughput scale with
   every kilogram launched, including propellant and flight hardware.
2. **Explain the division of labor:** mine and concentrate on the Moon; test
   energy-intensive refining in orbit; import complex low-mass parts from Earth.
3. **Show the bootstrap before the mature loop:** an Earth-supplied lunar tether
   lowers equipment and lifts early mass; lunar-derived fibers can expand it
   only after material and manufacturing tests pass.
4. **Show the steady-state core:** driver to low-mass packet to orbital node;
   return the separable flight kit to the surface; aggregate cargo into a shuttle.
5. **Place the Earth tether in a dashed optional branch.** Its benefit is lower
   return propellant; its cost is structure, catch risk, stationkeeping, and a
   dedicated lunar recharge stream.
6. **End with evidence boundaries:** assumptions, open tests, and rejection
   criteria, not a benchmark against an unfamiliar competing design.

## What the one-pager should omit

- Direct-MDR benchmark ratios in the headline. They can return in a technical
  appendix after the reader understands both architectures.
- Orbit-family shorthand such as “95/150” without a plain-language function.
- High-density tables of burns and annual flows. Keep only the numbers that
  establish the causal model; move the rest to the model report.
- Any wording that implies orbit automatically has more power. The defensible
  claim is that some orbital or libration-point sites can offer more continuous
  solar access, subject to eclipse, thermal, pointing, maintenance, and transfer
  costs.
- Any wording that calls tether momentum exchange free energy.

## Audit, falsification, and stopping rules

### Comprehension audit

Test the page with five readers who have not seen the comparison architecture.
After 90 seconds, ask each to answer: (1) where the packet energy comes from,
(2) why launched propellant is costly, (3) what the lunar tether does before
the driver exists, (4) which hardware returns, and (5) whether the Earth tether
is required. Revise if four of five cannot answer all five without coaching.

### Technical omission audit

Every arrow must identify mass, energy/momentum, or reusable hardware. Every
tether throw must have a visible counterflow or an explicit reboost requirement.
Every performance number must be labeled as model output, scenario assumption,
or external evidence.

### Falsification tests

- Reject a lunar-node concept if fixed-rail packet targeting cannot meet the
  hub/staging-node rendezvous envelope with modeled dispersion and missed-burn cases.
- Reject a tether interface if six-degree-of-freedom catch/release, structural
  taper, fatigue, or momentum-cycle closure fails at useful cadence.
- Keep refining on the surface when the delivered cost per kilogram of desired
  product, including night power/storage and waste rejection, beats the orbital
  alternative.
- Do not claim reusable flight-kit savings until cycle life, inspection,
  contamination, refurbishment, and return logistics are demonstrated.
- Remove the Earth tether if its recharge mass, structure, operations, or
  failure cost exceeds the propellant it saves.

## GIF/PDF recommendation

Standard PDF viewers do not reliably animate embedded GIFs. Rich-media PDFs
are viewer-specific and often disabled. Use one strong static architecture
diagram in the PDF, distribute the GIF alongside it, and add a public link or
QR code only when the animation has a stable hosted URL. The static page must
remain complete when printed or viewed offline.
