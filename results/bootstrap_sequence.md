# What to build first on the Moon

Starts with nothing on the Moon. An oxygen plant, aerobraking shuttle and lunar tether compete with plain cargo for the same launches. Oxygen earns nothing unless an engine burns it. **This replaces the early build-out in [l1_industry.md](l1_industry.md), which began with 5,000 t already landed and gave the tether no role.**

## Result

- **The three work best together.** They land 22,301 t of infrastructure in 15 years, against 7,573 t with landers alone, from the same 36,875 t launched.
- **Order:** landers bring the first oxygen plant right away. The tether starts work after year 1. The shuttle carries real traffic after year 1.5. Nearly everything landed in the first three years is oxygen plant, not cargo.
- **The oxygen plant matters most, then the tether.** Added last, the plant raises the total 84%, the tether 63% and the shuttle 18%.
- **The shuttle needs the other two.** Alone it does little, because it has no lunar oxygen to bring back.
- **Lunar metal is the next big step.** Combined with Earth-made parts, it raises the year-15 total from 22,301 t to between 51,426 and 73,677 t, if lunar machines run at between a tenth and two fifths of the design pace. At a 25th it does not pay.
- **Refine on the Moon at first.** Allowed to refine at L1, the plan gains only 0.5%. A mass driver changes that; see below.

Percentages compare cargo-years: tonnes landed times the years they have to work.

## What each tool is worth

| Tools | Landed by year 5 (t) | By year 10 (t) | By year 15 (t) | Cargo-years against landers only |
|---|---:|---:|---:|---:|
| landers only | 1,476 | 4,492 | 7,573 | 1.00x |
| tether | 2,016 | 6,233 | 10,539 | 1.38x |
| shuttle | 1,517 | 4,617 | 7,783 | 1.03x |
| shuttle + tether | 2,074 | 6,407 | 10,832 | 1.42x |
| plant | 1,366 | 7,277 | 12,826 | 1.54x |
| plant + tether | 2,604 | 10,340 | 17,833 | 2.22x |
| plant + shuttle | 1,380 | 7,568 | 13,365 | 1.60x |
| plant + shuttle + tether | 1,930 | 12,427 | 22,301 | 2.61x |

| Tool | Gain used alone | Gain added last |
|---|---:|---:|
| plant | +54% | +84% |
| shuttle | +3% | +18% |
| tether | +38% | +63% |

## What waiting costs

| Delay | Loss in cargo-years |
|---|---:|
| plant waits to year 3 | 7.8% |
| shuttle waits to year 3 | 0.7% |
| tether waits to year 3 | 3.8% |
| tether waits to year 6 | 15.8% |

## The plan over time

| Year | Cargo landed (t) | Oxygen plant (t) | Oxygen made (t/y) | Oxygen from Earth (t/y) | Tether hardware (t) | Soil ballast (t) | Through Earth's air (t/y) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 47 | 18 | 280 | 60 | 0 | 20 |
| 2 | 0 | 433 | 262 | 382 | 60 | 192 | 97 |
| 3 | 0 | 1,138 | 1,418 | 233 | 101 | 192 | 1,019 |
| 4 | 293 | 2,056 | 3,231 | 0 | 101 | 192 | 2,269 |
| 5 | 1,930 | 1,954 | 4,750 | 0 | 119 | 192 | 2,543 |
| 7 | 6,063 | 1,766 | 4,293 | 0 | 128 | 192 | 3,354 |
| 10 | 12,427 | 1,517 | 3,688 | 275 | 128 | 192 | 2,659 |
| 15 | 22,301 | 1,178 | 2,826 | 511 | 128 | 192 | 2,056 |

## Why oxygen is exported

`Worth` is how many tonnes of Earth launch one more tonne of oxygen would save there, averaged over years 5 to 10. Where it is low, oxygen is already plentiful.

| Place | Worth with landers only | Worth in the full plan | Oxygen burned there over 15 years (t) |
|---|---:|---:|---:|
| Low Earth orbit | 1.00 | 0.86 | 22,905 |
| Transfer ellipse (GTO) | 1.86 | 0.71 | 5,049 |
| High Earth ellipse | 2.17 | 0.66 | 4,760 |
| L1 | 2.48 | 0.57 | 3,835 |
| Low lunar orbit | 2.71 | 0.48 | 6,603 |
| Lunar surface | 1.96 | 0.21 | 6,184 |

The Moon makes 45,978 t in 15 years. The tether lifts 36,010 t of it, with 192 t of plain soil to balance the rest and add ballast. Landers lift 3,784 t. Earth still launches 3,358 t of oxygen, and all the hydrogen.

## When the tether pays

| Case | Tether starts (year) | Gain from having a tether |
|---|---:|---:|
| Flat budget of 50 t/y to low orbit | 4.5 | +5% |
| Flat budget of 100 t/y to low orbit | 2.5 | +31% |
| Flat budget of 300 t/y to low orbit | 1.5 | +52% |
| Flat budget of 1,000 t/y to low orbit | 1 | +60% |
| Flat budget of 3,000 t/y to low orbit | 1 | +60% |
| oxygen plant 4x heavier | 1 | +65% |
| oxygen plant runs all night | 1 | +64% |
| heat shield 30% of mass | 1 | +47% |
| tether 3x heavier | 1.5 | +56% |
| tether hop 900 m/s | 1 | +42% |
| tether cannot reach L1 | 1 | +53% |
| tether catches 1 day in 5 | 1 | +52% |

## Lunar metal with Earth-made parts

Nothing here is fully lunar or fully imported. The Moon supplies bulk metal for structure and conductors; Earth supplies electronics and precision parts: 30% of solar panels and general infrastructure, 40% of smelters and mass drivers, 50% of oxygen plants and workshops. Those shares are chosen, so they are varied. `Pace` slows lunar machines against the one design study behind them.

| Case | Smelter starts (year) | Panel-making starts (year) | Standing by year 5 (t) | By year 10 (t) | By year 15 (t) | Earth-made parts used (t) | Gain from having a tether |
|---|---:|---:|---:|---:|---:|---:|---:|
| Everything from Earth | - | - | 1,930 | 12,427 | 22,301 | - | +63% |
| study pace / 2.5 | 1 | 1.5 | 5,008 | 39,671 | 73,677 | 25,442 | +64% |
| study pace / 10 | 2 | 4 | 0 | 20,616 | 51,426 | 21,601 | +63% |
| study pace / 25 | never | never | 2,000 | 12,485 | 22,325 | 0 | +64% |
| study pace / 10, 1.5x Earth share | 1.5 | 2.5 | 0 | 17,780 | 38,175 | 22,466 | +63% |
| study pace / 10, a third of Earth share | 3.5 | 7.5 | 0 | 10,190 | 96,480 | 15,637 | +64% |

**Solar:** first panels come from Earth (44 to 285 t), then most are assembled on the Moon (1,169 to 766 t). Banning lunar panel-making costs 5% at the fast pace and 1% at the slower one, so it helps but is not the bottleneck.

## When a mass driver pays

Lunar metal that must reach L1 every year from year 10, at the fast pace. The driver is 60% lunar metal and starts in year 9.5. Numbers are infrastructure standing on the Moon, in cargo-years; the best in each row is what to build.

| Export demand | Tether and landers only | With 1,000 t driver | With 5,000 t driver |
|---|---:|---:|---:|
| 500 t/y to L1 | 414,619 | 413,960 | 381,965 |
| 2,000 t/y to L1 | 409,376 | 410,058 | 378,089 |
| 5,000 t/y to L1 | 398,866 | 401,403 | 369,535 |
| 20,000 t/y to L1 | 341,704 | 356,367 | 322,598 |

Driver capacity is set at 25 t a year per tonne of driver, so the small one tops out at 25,000 t/y. Mass and capacity are both assumptions.

## Where to refine

- **Before a mass driver: on the Moon.** Shipping soil means lifting 4 t for every tonne of oxygen, which uses up tether traffic and hop propellant. The plan puts at most 29 t of plant at L1, against 2,027 t on the Moon.
- **After a mass driver: at L1, for things used in space.** Throwing 4 t of soil takes about 4.3 kWh per kg of oxygen, and extracting it about 38. Constant sunlight at L1 also halves the plant needed. The price is 4 times the driver traffic, unless the leftover metal and slag are used too.
- **Always on the Moon:** oxygen and metal that will be used there.

This second step is energy arithmetic, not a growth plan. Weightless refining would need spinning plants, which is not costed.

## Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Launches to low orbit | 500 t/y rising to 3,000 by year 6 | Chosen |
| Oxygen plant | 2.34 t/y per tonne of plant | Published 10 t/y design, 4.27 t of plant; panels counted separately at 10 t/MW |
| Heat shield | 17% of mass entering the air | NASA lunar vehicle studies: 15 to 20% |
| Tether | 12 t of hardware per tonne of daily payload, 30 t with ballast | Hoyt: 161 t plus receiver for 15 t; patent: under 30 times payload |
| Smallest tether | 60 t | Chosen |
| Hop to meet the tether | 466 m/s | This project's orbit screen, median pass |
| Traffic | One lift and one landing a day, 350 days a year | Assumed; no lunar tether has flown |
| Engines | Hydrogen and oxygen at 450 s; hydrogen always from Earth | Standard |

## Limits

- Every tool is assumed ready when wanted. Development time, crew, spares and failed catches are not counted.
- Flows are fractions of vehicles. Oxygen can be made and used within the same half-year, and hydrogen does not boil off.
- The hybrid cases use one factory study and chosen Earth shares. They ignore labor, maintenance crews and learning. Electric tugs are left out here; [electric_tugs.md](electric_tugs.md) shows they take over most of the shuttle's work.
- Lunar factories multiply without limit except Earth-made parts and time, so later totals are upper bounds.
- The plan knows the future. The tether's reach to L1 is an assumed 150 m/s, not a solved trajectory.

Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-bootstrap`.
