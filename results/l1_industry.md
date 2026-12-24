# Near-side lunar industry by building type

A near-side site mines, refines and makes parts. A mass driver sends them to Earth-Moon L1, where a protected yard assembles satellites. Chips for satellites ship from Earth straight to L1. A linear program chooses what to build, run and import every half-year, to deliver the most compute over 30 years. **It has perfect foresight and most plant sizes come from one 2013 design study, so read results as upper bounds, not forecasts.**

**Superseded for the early years.** This plan starts with 5,000 t already on the Moon and lunar oxygen flowing, so its verdict on the tether is wrong for a bootstrap. Use [bootstrap_sequence.md](bootstrap_sequence.md) for that. The oxygen laser colour below also needs replacing: no high-power laser has been shown to hold it.

## Result

- **Two kinds of chip, two kinds of independence.** If Earth supply stops at year 20, industry with no fab cannot maintain itself. With a machine-chip fab it can, but compute falls from 19 to 4 GW in ten years as satellites wear out.
- **A compute-chip fab pays only if it is productive.** At the authored 0.03 t of chips per tonne of plant a year, the plan barely builds one (63 t). At 0.1 it reaches 35 GW at year 30 and still has 20 GW ten years after the cutoff. No source was found for either fab's mass.
- **Oxygen in the air can make the laser harmless at the ground.** At 0.7609 microns it is blocked at every altitude aircraft use. The colour must hold to 0.009 nm. The carbon-dioxide band near 4.27 microns allows about 64 nm, but makes a wider spot and needs unusual cells.
- **Packets must almost never miss.** At a miss rate of 1 in 1,000 the plan loses 126 t of packets a year by year 25 to 30. Output barely changes, so the limit is safety, not production: 27% of packets that die at launch hit the Moon within a year. 0% came within geostationary distance of Earth.
- **Beamed night power** changes compute delivered by +3% with no fab and +6% with both.

## What changes the answer

| Changed | Value | Compute delivered (GW-years) | Year 30 (GW) | Against Earth-built rival | Gain from beam | Industry survives import cutoff | Compute at cutoff, and 10 years on (GW) |
|---|---|---:|---:|---:|---:|---|---:|
| reference | no fab | 400 | 19.8 | 9.3x | +3% | no | 18.5, - |
| reference | machine-chip fab from year 10 | 413 | 21.5 | 9.6x | +6% | yes | 19.4, 4.4 |
| reference | both fabs, from years 10 and 15 | 413 | 21.5 | 9.6x | +6% | yes | 19.4, 4.6 |
| machine fab output (t/t-y) | 0.02 | 400 | 19.8 | 9.3x | +3% | no | 18.5, - |
| machine fab output (t/t-y) | 0.05 | 400 | 20.1 | 9.3x | +3% | no | 18.6, - |
| machine fab output (t/t-y) | 0.2 | 418 | 21.5 | 9.7x | +3% | yes | 19.6, 4.5 |
| compute fab output (t/t-y) | 0.01 | 413 | 21.5 | 9.6x | +6% | yes | 19.4, 4.5 |
| compute fab output (t/t-y) | 0.06 | 417 | 27.6 | 9.7x | +7% | yes | 18.8, 11.1 |
| compute fab output (t/t-y) | 0.1 | 446 | 35.5 | 10.4x | +14% | yes | 19.1, 19.9 |
| packet miss rate | 0 | 400 | 19.8 | 9.3x | +3% | no | 18.5, - |
| packet miss rate | 0.01 | 399 | 19.8 | 9.3x | +3% | no | 18.5, - |
| packet miss rate | 0.1 | 390 | 19.5 | 9.1x | +3% | no | 18.1, - |
| tugs | chase only, packets stop themselves | 398 | 19.8 | 9.3x | +3% | no | 18.4, - |
| tugs | twice as heavy | 399 | 19.8 | 9.3x | +3% | no | 18.5, - |
| laser cap (GW of light) | 0 | 389 | 21.1 | 9.1x | +0% | no | 18.5, - |
| laser cap (GW of light) | 0.3 | 412 | 21.5 | 9.6x | +6% | yes | 19.3, 4.5 |
| laser cap (GW of light) | 4 | 413 | 21.5 | 9.6x | +6% | yes | 19.4, 4.6 |
| L1 yard protection | 1x robot-yard mass | 403 | 19.9 | 9.4x | +3% | no | 18.6, - |
| L1 yard protection | 5x robot-yard mass | 389 | 19.5 | 9.1x | +3% | no | 18.0, - |
| machine slowdown | 1 | 462 | 20.9 | 10.7x | +0% | no | 19.8, - |
| machine slowdown | 5 | 323 | 18.3 | 7.5x | +16% | no | 16.4, - |
| machine slowdown | 10 | 207 | 15.3 | 4.8x | +113% | no | 11.8, - |
| machine slowdown | 25 | 32 | 3.0 | 0.7x | +54% | no | 1.8, - |
| robot slowdown | 10 | 302 | 17.6 | 7.0x | +12% | no | 15.5, - |
| robot slowdown | 30 | 135 | 12.8 | 3.1x | +96% | no | 7.3, - |
| satellite chip share | 2% | 814 | 43.4 | 18.9x | +5% | no | 39.4, - |
| satellite chip share | 10% | 218 | 10.4 | 5.1x | +1% | no | 9.7, - |
| satellite chip share | 30% | 79 | 3.6 | 1.8x | +0% | no | 3.4, - |
| satellite chip share | 50% | 49 | 2.2 | 1.1x | +0% | no | 2.1, - |
| machine chip share | x2 | 372 | 18.5 | 8.7x | +6% | no | 17.2, - |
| machine chip share | x4 | 327 | 16.6 | 7.6x | +13% | no | 15.2, - |
| tether | 17% more cargo landed per EMLEO | 406 | 20.0 | 9.5x | +2% | no | 18.7, - |

The rival spends the same Earth-launched mass on finished satellites in low Earth orbit. `Survives` tests the plan that delivers most compute; a `no` with a fab allowed can mean building one did not pay. Laser caps are tested on the plan with both fabs.

## Where chips go

| Over 30 years, after the seed | No fab | Machine-chip fab | Both fabs |
|---|---:|---:|---:|
| Compute chips from Earth (t) | 151,048 | 158,083 | 158,083 |
| of which landed on the Moon (t) | 0 | 0 | 0 |
| Machine chips and precision parts from Earth (t) | 20,025 | 14,377 | 14,377 |
| Other goods from Earth (t) | 12,233 | 12,154 | 12,154 |
| Machine-chip fab at year 30 (t) | 0 | 6,446 | 6,450 |
| Compute-chip fab at year 30 (t) | 0 | 0 | 63 |
| L1 yard at year 30 (t) | 9,767 | 10,611 | 10,614 |
| Tugs at year 30 (t) | 957 | 878 | 888 |
| Peak laser light (GW) | 0.7 | 0.7 | 0.7 |
| Packets launched, years 25-30 (t/y) | 126,043 | 137,799 | 137,713 |

## Laser rules

Clear-air absorption straight down, line by line from HITRAN. Optical depth 14 means about a millionth gets through; every extra 2.3 is another factor of ten. Water uses very dry air (1 mm).

| Blocked by | Wavelength (microns) | Depth to ground | To 12 km | To 20 km | To 40 km | Allowed colour error (nm) | Share of band blocked | Spot on Moon, 1 m lens (m) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oxygen | 0.7609 | 583 | 237 | 84.8 | 4.31 | 0.009 | 5% | 104 |
| Carbon dioxide | 4.2736 | 1,856 | 84.1 | 6.77 | 0.0156 | 63.831 | 100% | 587 |
| Water vapor | 1.8540 | 430 | 21.5 | 9.98 | 0.586 | 0.131 | 11% | 255 |

Motion between L1 and a point on Earth (up to about 0.6 km/s allowed here) shifts the oxygen colour by 0.0015 nm, inside the allowed error but using part of it.

Air protects nothing above it. Average brightness in the beam, in multiples of sunlight, at the oxygen wavelength:

| Laser station | At the Moon | Geostationary orbit | Above Earth's air |
|---|---:|---:|---:|
| at the cap: 1 GW, unlinked 1 m lenses, one target | 85.7 | 3.4 | 2.7 |
| cheat: 1 GW, 100 linked 1 m lenses | 8,569 | 336 | 265 |
| cheat: 1 GW, one 10 m lens | 8,569 | 336 | 265 |

| Rule | Setting | Check |
|---|---|---|
| Colour | 0.7609 microns, held to 0.009 nm | Any ground telescope that sees the beam has caught a violation |
| Lens | 1 m at most | Radar or camera satellite nearby |
| Light leaving L1 | 1 GW at most | Radiator heat, solar panel area |
| Linking lenses | Not allowed | In-beam sensors during tests; radar cannot see this |

## Tugs and lost packets

- **Sunlight, not lasers, should power the tugs.** Under the 1 m lens rule, a 1 MW beam gives a tug's panels less power than sunlight beyond about 21,269 km. A tug covers about 12,013 km while matching speed with a packet, so a beam helps only by spending megawatts on a tug that needs 50 kW.
- A tug as heavy as its packet takes 2.9 days per catch and burns 5.7% of the packet's mass in lunar oxygen. Packets that stop themselves deliver 81% of launched mass; caught ones 94%. The best no-fab plan catches 99% by tug.
- Every missed packet is charged 10 normal catches of tug time, and its cargo is lost.

Fate over one year of 200 packets that die at launch, with no steering or arrival burn (planar, no Sun):

| Outcome | Share |
|---|---:|
| Hits the Moon | 27% |
| Leaves Earth-Moon space | 34% |
| Still loose after a year | 38% |
| Passes within 1,000 km of L1 at least once | 86% |
| Comes within geostationary distance of Earth | 0% |

## Launch site

The site is about 49 degrees west on the equator, in Oceanus Procellarum. A flat track there reaches L1 in 7.1 days after one distant lunar flyby. The quick 1.5-day shot needs a far-side track near 150 degrees west. Speeds are relative to the ground; L1 stays fixed over the site, so a window is always open in this model.

| Track | Speed (km/s) | Site longitude | Days | Lunar flybys | Lowest flyby (km) | Arrival speed (m/s) | L1 elevation | Unsteered miss (km per m/s) | Steering p95 (m/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| east | 2.335 | 150.4 W (far side) | 1.7 | 0 | none | 239 | -61 deg | 49 | 1.0 |
| east | 2.335 | 39.0 W | 7.6 | 1 | 13,433 | 239 | 50 deg | 8,541 | 1.1 |
| east | 2.335 | 30.4 W | 11.7 | 1 | 29,139 | 239 | 59 deg | 48,274 | 1.0 |
| east | 2.335 | 154.5 E (far side) | 6.6 | 1 | 49,024 | 239 | -65 deg | 15,557 | 1.0 |
| east | 2.340 | 149.9 W (far side) | 1.5 | 0 | none | 283 | -61 deg | 115 | 1.0 |
| east | 2.340 | 49.0 W | 7.1 | 1 | 6,737 | 283 | 40 deg | 3,175 | 0.8 |
| east | 2.340 | 149.9 E (far side) | 7.2 | 1 | 47,605 | 283 | -61 deg | 8,814 | 1.0 |
| east | 2.345 | 149.2 W (far side) | 1.4 | 0 | none | 322 | -60 deg | 139 | 1.0 |
| east | 2.345 | 73.7 W | 8.0 | 1 | 1,544 | 322 | 15 deg | 7,969 | 1.0 |
| east | 2.345 | 51.0 W | 7.5 | 1 | 3,588 | 322 | 38 deg | 310 | 0.9 |
| east | 2.345 | 109.2 E (far side) | 16.6 | 2 | 1,708 | 322 | -21 deg | 27,418 | 0.9 |
| east | 2.345 | 148.3 E (far side) | 8.1 | 1 | 46,226 | 322 | -59 deg | 1,242 | 1.0 |
| east | 2.350 | 148.5 W (far side) | 1.3 | 0 | none | 357 | -59 deg | 148 | 1.0 |
| east | 2.350 | 65.9 W | 9.0 | 1 | 4,347 | 357 | 23 deg | 12,696 | 1.0 |
| east | 2.350 | 49.1 W | 8.2 | 1 | 1,714 | 357 | 40 deg | 4,243 | 0.9 |
| east | 2.350 | 117.9 E (far side) | 17.6 | 2 | 4,660 | 357 | -29 deg | 60,911 | 0.9 |
| east | 2.350 | 149.1 E (far side) | 9.1 | 1 | 44,828 | 357 | -60 deg | 8,339 | 0.9 |
| west | 2.340 | 173.2 E (far side) | 8.4 | 1 | 48,849 | 283 | -83 deg | 67,772 | 1.0 |
| west | 2.350 | 167.0 W (far side) | 1.6 | 0 | none | 357 | -77 deg | 952 | 1.0 |
| west | 2.350 | 77.2 W | 8.3 | 1 | 4,442 | 357 | 11 deg | 725 | 1.0 |
| west | 2.350 | 42.2 W | 8.5 | 1 | 3,417 | 357 | 47 deg | 11,218 | 1.0 |
| west | 2.350 | 68.8 E | 12.3 | 1 | 5,225 | 357 | 20 deg | 104,812 | 1.0 |
| west | 2.350 | 117.7 E (far side) | 17.4 | 2 | 608 | 357 | -29 deg | 74,779 | 0.9 |
| west | 2.350 | 149.2 E (far side) | 9.4 | 1 | 45,648 | 357 | -60 deg | 26,058 | 1.0 |

Near-side packets must steer: a 1 m/s launch error grows to hundreds or thousands of kilometres. Tracked from launch and trimmed three times, steering costs about 0.8 m/s for launch errors of 0.1 m/s, 0.1 mrad and 10 m.

## Building types

| Building | Makes | Output (t per t of building a year) | Electricity (kWh/kg) | Machine-chip share |
|---|---|---:|---:|---:|
| Mine | regolith feed | 116 | 0.075 | 16% |
| Refinery | metals, silicon, oxygen | 4.19 | 25 | 2% |
| Parts shop | structures, machine parts | 5.11 | 10 | 6% |
| Solar works | solar panels | 4.13 | 29 | 7% |
| Robot yard | assembled machines | 23 | 0.3 | 7% |
| Machine-chip fab | simple chips, motors, sensors | 0.1 | 500 | 30% |
| Compute-chip fab | satellite processors | 0.03 | 5,000 | 30% |
| L1 yard | assembled satellites | 11.5 | own panels | 7% |

The first five come from Metzger et al.'s asset table, slowed 2.5 times for crude lunar-made plant. The L1 yard is a robot yard made 2 times heavier for shielding, tracking radar and a small debris laser. The solar field is 10 t/MW and the mass driver 5,000 t.

Tonnes of each building, with both fabs allowed:

| Year | Mine | Refinery | Parts shop | Solar works | Robot yard | Machine-chip fab | Compute-chip fab | L1 yard | Tugs | Solar (MW) | Beam (MW) | Compute (GW) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 337 | 1,944 | 1,595 | 0 | 788 | 0 | 0 | 0 | 0 | 34 | 0 | 0.0 |
| 1 | 1,118 | 6,439 | 5,284 | 0 | 1,607 | 0 | 0 | 0 | 0 | 110 | 0 | 0.0 |
| 2 | 2,123 | 12,232 | 8,387 | 1,786 | 1,886 | 0 | 0 | 832 | 16 | 223 | 0 | 0.0 |
| 3 | 2,743 | 30,575 | 9,282 | 7,344 | 1,886 | 0 | 0 | 2,144 | 48 | 525 | 393 | 0.0 |
| 5 | 6,093 | 51,059 | 17,880 | 11,996 | 1,886 | 0 | 0 | 11,864 | 1,271 | 886 | 1,680 | 2.7 |
| 10 | 6,093 | 57,308 | 18,891 | 11,996 | 1,886 | 0 | 0 | 9,704 | 906 | 957 | 1,197 | 12.0 |
| 15 | 6,357 | 73,258 | 19,720 | 15,746 | 1,886 | 6,450 | 0 | 10,977 | 1,079 | 1,251 | 853 | 16.5 |
| 20 | 6,357 | 73,258 | 27,287 | 15,746 | 1,886 | 6,450 | 0 | 10,977 | 1,079 | 1,295 | 608 | 19.4 |
| 25 | 6,357 | 73,258 | 32,670 | 15,746 | 1,886 | 6,450 | 2 | 10,977 | 1,078 | 1,327 | 433 | 20.8 |
| 30 | 6,357 | 73,258 | 34,065 | 15,746 | 1,886 | 6,450 | 63 | 10,614 | 888 | 1,336 | 311 | 21.5 |

## Tether

Hubs flown for four months without maintenance, passing over 50 degrees west. `Fixed arm` never needs retracting; `adjusted arm` changes length and spin for each pass.

| Orbit | Start (km) | Inclination | Altitude over 4 months (km) | Hits Moon | Passes per day | Fixed arm (km) | Tip load (m/s2) | Fixed-arm hop, median / p95 (m/s) | Adjusted-arm hop, median / p95 (m/s) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| low_50x125 | 50 x 125 | 1.5 | 0-182 | day 11 | - | - | - | - / - | - / - |
| circular_100 | 100 x 120 | 1.5 | 36-184 | no | - | - | - | - / - | - / - |
| circular_150 | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 76 | 34 | 692 / 793 | 466 / 673 |
| circular_200 | 200 x 220 | 1.5 | 147-272 | no | 11.2 | 131 | 19 | 678 / 765 | 465 / 649 |
| circular_150_incl5 | 150 x 170 | 5 | 69-251 | no | 11.6 | 53 | 49 | 913 / 1038 | 848 / 1008 |
| circular_150_incl0 | 150 x 170 | 0.1 | 92-228 | no | 11.6 | 76 | 34 | 650 / 741 | 394 / 532 |
| circular_150_degree80 | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 77 | 34 | 693 / 794 | 465 / 673 |
| circular_150_other_epoch | 150 x 170 | 1.5 | 92-227 | no | 11.6 | 77 | 33 | 689 / 789 | 456 / 664 |

The tether matters less now that satellite chips skip the Moon. It lands 17% more cargo per tonne of EMLEO, which moves compute delivered from 400 to 406 GW-years.

## Open gates

- The launch screen is planar and circular with a smooth Moon. The Sun, the Moon's eccentric orbit, terrain and a rail survey near 50 degrees west are not checked.
- No high-power laser was found that is shown to hold the oxygen colour. Laser and receiver efficiency are carried over from the earlier 1.07 micron case.
- The absorption model is clear air, straight down. It leaves out scattering and very high-altitude heating, and uses one pressure-shift value per line.
- Tugs ignore gravity and waiting time, and oxygen thrusters at 15 km/s exhaust speed are not flight-proven.
- Miss rate, chase effort and L1 yard protection are authored. The stray-packet trace omits the Sun, covers one failure type, and 200 samples cannot rule out rare Earth approaches.
- One study supplies five building types. It calls its own printing rate a high estimate, and it is a paper design.
- Fab plant mass, energy and their own chip needs are authored. `Machine chips` still lumps electronics, motors, optics and rare chemicals.
- The plan knows the future and splits buildings into fractions. Goods cannot be stockpiled, and buildings work half a year after they are built.
- Delivery to L1 is charged 1.5 t of EMLEO per tonne, from the lifecycle row that lands cargo for 1.896, stopped before its lander. No separate L1 transfer was solved.
- The average-industry model in [l1_loop.md](l1_loop.md) is kept as a cross-check, not updated; it still uses 1.07 microns.

## Stopping rules

- Do not claim lunar independence without a plant-mass estimate for both fabs.
- Fall back from oxygen to the carbon-dioxide band if no laser can be shown to hold the colour, with an automatic cutoff.
- Do not launch at scale until stray packets are shown, with the Sun included, to stay clear of Earth orbit, the Moon base and L1.
- Drop the near-side track if a full-ephemeris solution near 50 degrees west needs more than 700 m/s in total, or if no 11 km alignment exists there.
- Treat the tether as an import upgrade only.

Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-industry`, which downloads HITRAN lines once; the tether orbits need `make reproduce-nearside-tether` first.
