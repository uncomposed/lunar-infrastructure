# Electric tugs and what they should burn

Adds slow solar-electric tugs to the [bootstrap plan](bootstrap_sequence.md). They run between low Earth orbit, L1 and low lunar orbit, and a trip from low orbit to L1 takes half a year, a year or two years, depending on how much power the tugs have. The plan still chooses freely between tugs, rockets, the shuttle and the tether.

## Result

- **Argon from Earth and oxygen from the Moon are close to a tie today.** At measured thruster performance, argon raises cargo-years +12% and oxygen +16%. With lunar metal it is +17% and +16%.
- **Oxygen needs light tugs.** Its thrusters are only 17% efficient, so they need about three times the power per tonne moved. At 40 t/MW oxygen gains +1% and argon still +9%.
- **Better oxygen thrusters are the prize.** At 40% efficiency the gain is +35%, about three times argon's.
- **Magnesium and aluminum are weaker.** As tested they gain +3% and +0%, and need a smelter first.
- **Tugs take over most of the shuttle's work.** Adding the shuttle is worth +5% with argon tugs and +3% with oxygen tugs, against +18% without tugs.
- **The tether still matters:** +31% with argon tugs and +47% with oxygen tugs, against +63% without.

## Propellants compared

| Propellant | From | Exhaust speed (s) | Efficiency | Gain, imported infrastructure | Gain, with lunar metal | Tugs launched (t) | Basis |
|---|---|---:|---:|---:|---:|---:|---|
| Argon, tested | Earth | 2,500 | 50% | +12% | +17% | 459 | Starlink thruster, maker's figures |
| Oxygen, tested | Moon | 2,874 | 17% | +16% | +16% | 2,437 | 2.2 kW laboratory test, 2023 |
| Oxygen, 2003 test | Moon | 1,000 | 9% | +0% | +0% | 24 | Older laboratory test |
| Oxygen, hoped | Moon | 2,874 | 40% | +35% | +34% | 1,903 | Target, not demonstrated |
| Magnesium, tested | Moon | 2,420 | 21% | needs a smelter | +3% | 518 | 2 kW-class laboratory test |
| Magnesium, hoped | Moon | 2,420 | 45% | needs a smelter | +6% | 391 | Target, not demonstrated |
| Aluminum arc, tested small | Moon | 2,360 | 10% | needs a smelter | +0% | 120 | Few-watt arc thrusters; scaling unproven |

## How good must an oxygen thruster be?

Gain over having no tug. Argon gives +12%. A second Imperial College test, on oxygen with some krypton, reached 3,118 s and 24%.

| Exhaust speed (s) | 20% efficient | 30% efficient | 40% efficient | 50% efficient |
|---:|---:|---:|---:|---:|
| 2,000 | +19% | +26% | +30% | +32% |
| 2,900 | +21% | +31% | +35% | +38% |

## What each tool adds

Gain from adding each tool last, imported infrastructure only.

| Tool | No tug | Argon tug | Oxygen tug, as tested |
|---|---:|---:|---:|
| Tether | +63% | +31% | +47% |
| Oxygen plant | +84% | +29% | +55% |
| Shuttle | +18% | +5% | +3% |

## What gets launched over 15 years

| Case | Infrastructure standing by year 15 (t) | Argon (t) | Hydrogen (t) | Oxygen from Earth (t) | Oxygen made on the Moon (t) |
|---|---:|---:|---:|---:|---:|
| No tug | 22,301 | 0 | 8,223 | 3,358 | 45,978 |
| Argon tug | 23,991 | 4,691 | 4,540 | 1,463 | 25,779 |
| Oxygen tug, as tested | 25,925 | 0 | 3,817 | 2,151 | 30,022 |

## Do the gains hold?

Gain over no tug.

| Change | Argon tug | Oxygen tug, as tested |
|---|---:|---:|
| Reference | +12% | +16% |
| Tug weighs 10 t/MW | +14% | +33% |
| Tug weighs 40 t/MW (reference 20) | +9% | +1% |
| Tug weighs 80 t/MW | +2% | +0% |
| Tug loses 15% per leg (reference 3%) | +12% | +14% |
| Tug loses 30% per year (reference 10%) | +11% | +10% |
| A tenth of the gas must come from Earth, for the cathode | - | +14% |

## Other lunar options

- **Aluminum and oxygen in a chemical rocket** has been fired at small scale and could replace some Earth hydrogen near the Moon. It is not in this model.
- **Throwing pellets with a tug-mounted mass driver** can use any soil, or frozen oxygen, which would not leave debris. NASA studied the idea in 1977. No efficiency figure was found, so it is not modeled.
- **The tether itself** is an electric tug of sorts: it trades momentum with cargo and needs no propellant beyond the hop.

## Limits

- The tether starts at year 1 in every case, the best date without tugs.
- Tug mass of 20 t/MW, thrusting 80% of the time, and speed changes of 7.0 km/s to L1 and 1.2 km/s from there to low lunar orbit are assumptions.
- The 20 t/MW figure is not sourced, and the oxygen result depends on it. Trips on one route share power, so trip times are averages.
- Each plan uses one tug propellant. Mixed fleets could do slightly better.
- Usable magnesium is set at 10% of smelter output and aluminum at 25%. Separating either to propellant purity is not costed.
- Quoted oxygen efficiency is at the anode, so it may leave out cathode gas and magnet power. Oxygen also attacks hot cathodes. Long life at high power has not been shown in any source found.
- Lab tests were at 2 to 3 kW. A tug needs hundreds of kilowatts, in clusters or larger thrusters.
- Performance figures come from search excerpts of the cited papers and need checking against the full text.

Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-electric-tugs`.
