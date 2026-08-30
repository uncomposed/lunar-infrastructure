# The Moon Has a Preferred Address

An original technical-storytelling script about the current DARE-like lunar
logistics architecture. Approximate runtime: 15–18 minutes.

## Architecture review in one page

### What the architecture is

This is an exploratory, cargo-only logistics system organized around a place,
not a generic lunar orbit. The place is near 180° Moon-fixed longitude on the
equatorial farside. A published DARE radio-astronomy study found a low,
near-equatorial orbit whose periselene—the low point—was intended to remain
near that longitude with little or no maintenance in its design model. The
repository borrows that orbit as an anchor for a surface site, a rotating
orbital tether, a depot, an approximately 11 km mass driver, uncrewed shuttles,
and lunar oxygen production.

“180-degree infrastructure” should therefore be understood as infrastructure
near the 180° longitude corridor. It is not infrastructure spanning 180° of
the Moon.

The proposed tether has three different jobs and three different rendezvous
problems:

1. An approximately 45 km lower arm briefly brings a tip near a farside
   surface site with nearly zero horizontal speed relative to the ground.
2. An approximately 21.3 km upper arm matches an uncrewed, no-more-than-40 t
   object arriving with the reference 0.8 km/s Moon-relative excess speed.
3. A non-rotating hub or attached depot receives sedate packets launched by the
   surface mass driver. Those packets do not attempt a direct rotating-tip
   catch.

The rotating tether is a momentum exchanger, not an energy source. Every catch
or release changes its energy, angular momentum, balance, loads, and event
queue. The repository’s strongest habit is that it keeps those ledgers
separate.

### What is interesting and currently supported

- The published DARE orbit is an unusually apt conceptual anchor: about
  50 × 125 km altitude, 1.5° inclination, a 116.6-minute period, and periselene
  near farside longitude 180°. Its usefulness comes from the Moon’s irregular
  gravity field, not despite it.
- The repository’s constructed DARE-like seed—not the exact published
  Cartesian state—maintained a minimum sampled hub altitude of 49.35 km over
  four lunar months in the GRGM1200B/DE440 control. A same-energy nearside
  control encountered the Moon after 10.44 days. This is evidence that
  longitude and the high-order gravity field matter; it is not an exact DARE
  reproduction.
- At nominal perilune geometry, the lower tip is about 5 km above the reference
  sphere and already follows a path with approximately 6.3 Earth gravities of
  centripetal acceleration. A surface vehicle must meet its position and
  velocity, then transfer load compliantly. “Nearly stationary over the
  ground” does not mean mechanically gentle.
- The upper port can analytically match a 0.8 km/s arrival at about 71.3 km
  altitude. It moves at approximately 2.462 km/s and experiences about 3 g.
  This is a two-body state match, not a solved Earth-to-port trajectory.
- A 40 t upper capture can be balanced in angular momentum by about 19.61 t of
  net lunar pickup, but this leaves about 37.69 GJ of energy to use, store, or
  reject. Equal mass does not automatically close both ledgers.
- A complete matched 40 t inbound / 40 t outbound, four-port exchange closes
  the ideal energy and angular-momentum ledgers. With the current 10 t lower
  event limit, however, it requires two upper events and eight lower events.
  The serviceability calendar found conditional monthly-scale capacity, but a
  single terminal cannot perform the whole exchange in one perilune passage.
- The reference capture-adjusted rotor is about 190 t. Reel-dominant resident
  rotating capital is about 187 t; adding the current 100 t hub/depot proxy and
  monthly power proxy gives a 294 t orbital installation point, with a
  244–394 t hub bracket. It has to be emplaced conventionally before it can
  help bootstrap later traffic.
- At the monthly planning point, 37 replicated oxygen-train proxies produce
  388 t/y and require about 153 t of plant and 0.796 MW of operating power.
  Under the aggressive 40 t shuttle assumptions, the model delivers about
  366 t/y net LOX to LEO. These are exposed planning calculations, not an
  industrial forecast.

### The architectural knot

The orbit selects a narrow neighborhood. The serviceability control moved the
surface site only 20° away and found no events inside the declared 250 km
corridor for the constructed seed. But a real industrial site must also satisfy
terrain, feedstock, extraction yield, illumination or other power, thermal
storage, communications, and safe traffic corridors. The current architecture
has not yet shown that the orbit’s preferred longitude and industry’s preferred
site are the same place.

That is the question to put in the audience’s mind early and pay off near the
end: *what happens when celestial mechanics chooses the address before the
miners do?*

### Claims boundary and stopping rules

The story below treats the orbit, tether, shuttle, and plant numbers as model
results or assumptions, never as demonstrated performance. Promotion should
stop if any of the following fails:

- exact reproduction and dispersed propagation of the DARE state;
- a terrain-aware four-month partial-retraction safe haven;
- flexible six-degree-of-freedom upper and lower capture with clean misses;
- balance and fault containment for every unilateral event and jam state;
- an Earth-interface transfer and safe arrival corridor;
- a calendar that closes actual port, inspection, reset, and recovery time;
- an integrated excavation-to-liquid-oxygen plant at the selected site; or
- a comparison showing that the tether beats reusable landers or ordinary
  propulsive insertion on the same mass, reliability, and schedule boundary.

## Script

### Cold open — an address

[BLACK. A thin white circle appears: the Moon. A single mark is drawn on its
far edge. The number **180°** fades in beside it.]

**NARRATOR:**

There is a place on the Moon where gravity appears to remember an address.

Not perfectly. Not yet in a way this project has reproduced from the original
state vector. But in a published orbit design, a spacecraft could skim roughly
50 kilometres above the lunar farside, swing out to about 125, and return to
the same broad longitude again and again.

[The circle becomes a lumpy gravity map. The mark at 180° remains fixed while
a small ellipse loops around the Moon.]

The address is 180 degrees lunar longitude: the middle of the farside.

This is not 180 degrees *of* infrastructure. It is not half a Moon wrapped in
railways. It is closer to a postal code.

And somebody has asked a dangerous engineering question about that postal
code:

What if it could become a port?

[TITLE: **THE MOON HAS A PREFERRED ADDRESS**]

### Part I — the orbit that was built for silence

[Archival-style illustration: Earth radio emissions stop at the lunar limb.
On the farside, a small spacecraft opens a radio antenna into darkness.]

The orbit was not originally imagined for freight. DARE—the Dark Ages Radio
Explorer—was a radio-astronomy concept. The Moon itself would shield the
spacecraft from radio noise made by Earth and the Sun, allowing it to listen
for the faint hydrogen signal from before the first stars fully lit the
universe.

That demanded quiet. It also demanded time: long, repeated passes behind the
Moon without constantly spending propellant to repair the orbit.

Usually, the Moon’s lumpy gravity is the nuisance in this story. Dense regions
beneath the ancient impact basins—mass concentrations, or *mascons*—pull on a
low spacecraft unevenly. Early lunar orbiters taught mission designers not to
treat the Moon as a neat sphere.

[A perfectly round gravity field is replaced by a misshapen contour map. An
orbit precesses, then another settles into a bounded rhythm.]

But a disturbance can also be a mechanism. In the DARE design model, the right
combination of altitude, eccentricity, inclination, and orientation used the
high-order lunar gravity field to keep the orbit’s low point bounded near the
farside.

The baseline was about 50 by 125 kilometres, inclined only 1.5 degrees, with a
period of 116.6 minutes. Low point: longitude 180.

This architecture takes that scientific orbit and asks it to carry a very
different kind of instrument.

[The radio antenna dissolves into a hub. Two unequal tether arms unfold from
it.]

A rotating tether.

There is an important asterisk. The repository has not reconstructed the exact
epoch-tagged Cartesian state from the DARE study in its present gravity and
ephemeris model. It has propagated a carefully declared DARE-like seed. That
seed stayed above a sampled 49.35-kilometre hub altitude over four lunar months
when the tether was placed in its geometry-only safe configuration.

An equal-energy seed turned toward the nearside met the Moon after 10.44 days.

[Two apparently similar ellipses. One continues. The other intersects the
lunar surface. Caption: **Same size is not the same orbit.**]

That is not proof of the final orbit. It is a rather good lesson: around the
Moon, longitude is part of the dynamics.

### Part II — a crane that is also a flywheel

[The tether rotates slowly in diagram time. Dimensions appear: **45 km down**,
**21.3 km up**.]

At perilune, the proposed lower arm reaches 45 kilometres beneath the hub. Its
tip passes about five kilometres above the lunar reference sphere and, for one
instant, is nearly stationary horizontally with respect to the ground.

This sounds gentle. It is not.

The tip is turning around the hub fast enough to experience about 6.3 times
Earth gravity. A tonne attached there adds roughly 62 kilonewtons of steady
radial load before elasticity, guidance error, latch shock, or bending has
entered the calculation.

[Close view of a surface hopper rising toward the tip. Position and velocity
vectors align. A long capture line pays out instead of snapping taut.]

The hopper does not leap up and get struck by a cable. It attempts a
six-dimensional rendezvous: position, velocity, attitude, and time. It can
match the moving tip at an instant, but without thrust it cannot follow the
tip’s curved path. After half a second, the idealized separation is already
about eight metres.

So the capture system wants compliance—perhaps hundreds of metres of payout,
as earlier tether studies contemplated—and very good abort logic.

At the other end, the shorter arm performs a different trick. At the reference
arrival energy, its port is about 71 kilometres above the lunar surface,
travelling around 2.46 kilometres per second. It can, on paper, match an
uncrewed object arriving with 0.8 kilometres per second of excess speed.

[An empty 40 t shuttle approaches the upper tip. A much larger loaded shuttle
appears, receives a red outline, and diverts to a conventional engine burn.]

The design object is 40 tonnes all-up or less. It is empty, or modular, and
uncrewed. The proposed 540-tonne loaded shuttle is explicitly not a tether-tip
event; it departs from the hub under its own power or through a separately
traded assist.

That restraint matters. A tether is not improved merely by asking it to catch
something heroic.

Nor does it provide free propulsion. A rotating tether is a flywheel with an
appointment calendar. Every catch changes its energy and angular momentum.
Every payload changes its centre of mass. Every miss changes the next safe
action.

[Five ledgers slide onto screen: **MASS**, **ENERGY**, **ANGULAR MOMENTUM**,
**BALANCE**, **EVENTS**. A catch makes each ledger move by a different amount.]

For the reference 40-tonne upper capture, moving about 19.61 tonnes of net
lunar cargo from the surface to the hub can cancel the angular-momentum change
in the two-body ledger. It does not cancel the energy change. About 37.69
gigajoules remain to convert, use, store, or reject.

The Moon does not waive the bill. It itemizes it.

A fully reciprocal cycle is tidier. Bring 40 tonnes in at the upper port, move
40 tonnes down at the lower port, move 40 tonnes back up, and send 40 tonnes
out. In the ideal ledger, energy and angular momentum cancel.

[Four arrows balance into a square. Then each 40 t lower arrow breaks into four
10 t packets. The square becomes a queue.]

But the present lower interface handles ten tonnes per event. The elegant
four-arrow diagram becomes ten separate operations: two upper events and eight
lower ones. One spin after the first surface pickup, the lower tip is already
about 282 kilometres downtrack and moving roughly 259 metres per second
relative to the original site.

This is the difference between a closed equation and a closed timetable.

The new calendar screen does find useful opportunities. At a 500-metre-per-
second lower-transfer cap, it can fit 54 unilateral three-event sequences, or
16 matched ten-event sequences, into a 30-day control case. But every upper
event remains conditional on an Earth-to-port trajectory and a collision-safe
miss corridor that have not yet been solved.

Monthly operation is an interesting hypothesis. Every-orbit operation is a
different architecture.

### Part III — the machinery that must arrive before it can help

[The tether fades to a scale diagram. Cargo landers stack beside it until the
stack is taller than the hub icon.]

The capture-adjusted rotating assembly is presently bounded at about 190
tonnes. With balance hardware, the reference rotating capital is about 187
tonnes. Add a still-provisional 100-tonne hub and depot, plus the monthly power
system, and the orbital installation point becomes about 294 tonnes—with a
wide bracket.

It must be delivered conventionally.

The tether cannot lower the equipment used to build the tether before the
tether exists. It cannot receive lunar oxygen before a surface plant can make,
liquefy, store, and deliver lunar oxygen. This architecture does not escape the
bootstrap problem. It makes the bootstrap visible.

[A staircase appears: **20 t prospecting → 100 t risk reduction → 613 t
monthly system**. Each step is labelled **planning point, not schedule**.]

The current ladder begins with 20 tonnes of prospecting equipment, grows to a
100-tonne risk-reduction set, and reaches roughly 613 tonnes of cumulative
destination payload and capital at the monthly rung.

And this is where the orbit’s beautiful address becomes inconvenient.

[The 180° mark is overlaid with maps for terrain, illumination, communications,
and mineralogy. Their best-looking regions do not automatically overlap.]

Move the reference surface site only 20 degrees from the constructed orbit’s
low-point corridor, and the present serviceability screen finds no events
inside 250 kilometres.

But the orbit does not care where excavation is easy. It does not care where
the ground is level, where power is continuous, where radio links are simple,
or where a particular oxygen process has the best yield.

Celestial mechanics has chosen an address. Industry still has to agree.

This may be the architecture’s most important unresolved trade: co-design the
orbit and the industrial site, or pay to move material, power, and vehicles
between the place gravity prefers and the place production prefers.

### Part IV — the oxygen in the stones

[A grey grain of regolith fills the frame. Its mineral lattice separates into
metal atoms and oxygen atoms. The oxygen cools into a pale-blue liquid.]

Fortunately, the Moon has one astonishingly relevant resource almost
everywhere.

Oxygen.

Not convenient oxygen. Not tanks waiting in a crater. Oxygen chemically bound
inside silicates and metal oxides. NASA architecture studies commonly describe
the Moon as roughly 42 percent oxygen by mass.

That does not make lunar oxygen free. Rock must be excavated, sorted, heated or
electrolysed, and the oxygen must be purified, liquefied, stored through the
local thermal cycle, and brought to the vehicle. The machinery has mass. The
process wants power. The yield depends on mineralogy and the chosen chemistry.

But liquid oxygen is allowed one moment of genuine enthusiasm.

[A launch vehicle propellant tank cross-section. The oxidizer tank dominates
the volume and mass budget. Then the same oxygen tank appears on the Moon,
without an Earth launch arrow beneath it.]

In a hydrogen–oxygen rocket, oxygen is most of the propellant mass. If it can
be made on the Moon, the heaviest consumable does not have to be lifted from
Earth first. It is already on the far side of Earth’s deepest transportation
bill.

And a lunar tether changes the recursion again. A reusable lander carrying 15
tonnes of net oxygen to lunar orbit consumes, in this model, about 18.1 tonnes
of lunar oxygen on the trip, plus about three tonnes of hydrogen supplied from
Earth. The surface plant must produce about 33.1 tonnes to deliver 15.

[A rocket lifts a tank labelled **15 t delivered** while tanks labelled
**18.1 t oxygen burned** vanish beneath it. Beside it, the tether lifts a
packet as an electric power meter turns.]

The tether does not make the lift free. It replaces a propellant problem with
a machinery, timing, momentum, and electricity problem. That substitution may
be extremely valuable—if the machinery closes.

At the monthly planning point, the repository needs 37 copies of a NASA-derived
oxygen-plant reference: about 153 tonnes of plant and 0.796 megawatts of
operating power to make roughly 388 tonnes of oxygen per year. Under the
reference shuttle assumptions, about 366 tonnes per year reach low Earth orbit.

That last number depends on aggressive assumptions: an eight-tonne shuttle,
only 100 metres per second of cleanup after aerocapture, two percent oxygen
loss, solved depots, and reliable interfaces. Replicating 37 paper plants is a
falsification comparator, not a factory design.

Still: oxygen from Moon rock, lifted without burning most of itself, is an idea
worth doing the difficult arithmetic for.

### Part V — what makes infrastructure public

[Earth returns. Weather-satellite tracks wrap the globe. Forecast maps improve
as observations arrive. GPS timing pulses synchronize a power grid, a ship, a
tractor, and a phone.]

We have seen space infrastructure become most valuable when its usefulness
escapes the institution that built it.

Weather satellites observe storms and atmospheric structure across borders;
their data improve forecasts far beyond the country beneath any one pass. GPS
began as state infrastructure and now provides openly available civil
positioning and timing used by navigation, communications, finance, farming,
power systems, and emergency response around the world.

[A low-Earth-orbit communications constellation crosses several continents.
Capacity beams illuminate cities and remote regions unevenly. Icons appear for
terminals, licenses, gateways, power, and price.]

Low-Earth-orbit broadband offers a more tentative example. A moving
constellation crosses rich and poor markets on the same orbital planes, so
some shared spacecraft capacity may be inexpensive to allocate where demand is
lower. But orbital coverage is not access. Terminals, local licensing,
gateways or laser routing, electrical power, service price, and commercial
choice decide who actually benefits. Even geostationary systems can provide
wide regional coverage; altitude alone does not confer justice.

The lesson is narrower and more useful: infrastructure can have a global
footprint while its benefits remain local, expensive, or withheld. Making it
serve all humankind is a design requirement—in standards, pricing, governance,
interoperability, safety, and what products the system chooses to move—not a
property granted by orbit.

[The lunar oxygen flow splits toward weather spacecraft, scientific missions,
communications platforms, planetary-defense telescopes, commercial depots,
and exploration vehicles. The arrows remain dotted and labelled **possible,
subject to demand and access**.]

If lunar industry matures, its best measure will not be the tonnage placed on
one company’s balance sheet. It will be whether cheaper transport and abundant
propellant expand the things space does for people on Earth: observation,
navigation, communications, science, disaster warning, and capabilities we
have not yet named.

Not every lunar shipment will do that. Not every market will distribute its
benefits fairly. Future space development succeeds for everyone only if we
deliberately build the institutions and interfaces that let everyone share in
the result.

That is when space is at its best: when distance enlarges the public, rather
than shrinking it.

### Ending — cool enough

[Return to the simple Moon. The 180° marker glows. Around it, the elements
appear one by one: surface plant, mass driver, hopper, tether, depot, shuttle.
Unsolved elements remain in dotted outline.]

So this is the proposal.

Place a small industrial system near a longitude the Moon’s gravity appears to
remember. Hang a 45-kilometre arm toward the surface and a 21-kilometre arm
toward cislunar space. Catch small, empty spacecraft—not grand ones. Pay every
energy and momentum bill. Use lunar stone as counterflow, cargo, and perhaps
the source of a quite unreasonable amount of liquid oxygen.

Then test the parts most likely to say no.

Reproduce the orbit. Survey the site. Flex the tether. Miss safely. Close the
timetable. Run the oxygen plant through darkness. Compare the whole machine,
honestly, with landers and ordinary propulsion.

[The dotted elements either become solid or disappear. No triumphant launch;
the final image is a working ledger beside the turning Moon.]

If it survives those tests, it may become a port.

If it does not, it will still have taught us something valuable about the Moon:
that its surface, gravity field, resources, and traffic cannot be designed as
separate projects.

Either way, the architecture is already cool enough. It does not need to be
inevitable.

## Source and wording notes

- The orbit history and published parameters come from Plice, Galal, and Burns,
  [“DARE Mission Design: Low RFI Observations from a Low-Altitude Frozen Lunar
  Orbit”](https://ntrs.nasa.gov/citations/20170010155).
- All tether, serviceability, shuttle, oxygen-ladder, and buildout numbers are
  repository calculations or assumptions documented in
  [`DARE_REVIEW_GUIDE.md`](../DARE_REVIEW_GUIDE.md),
  [`dare_serviceability_report.md`](dare_serviceability_report.md), and
  [`dare_buildout_architecture.md`](dare_buildout_architecture.md).
- NASA’s lunar ISRU architecture work describes the Moon as approximately 42%
  oxygen by mass while distinguishing oxygen bound in regolith from polar
  water and volatiles:
  [NASA/TM–2012-217670](https://ntrs.nasa.gov/api/citations/20120015918/downloads/20120015918.pdf).
- NOAA describes polar-orbiting satellite data as a cornerstone of modern
  weather prediction:
  [“From Orbit to Outlook”](https://www.nesdis.noaa.gov/news/orbit-outlook-how-leo-satellites-enhance-weather-forecasting).
- The U.S. government describes GPS civil service as continuous, worldwide,
  and free of direct user fees, while documenting its global positioning and
  timing uses: [GPS policy](https://www.gps.gov/us-space-based-positioning-navigation-and-timing-policy)
  and [GPS applications](https://www.gps.gov/what-can-gps-do).
- Starlink currently advertises availability across more than 150 countries,
  territories, and other markets. The script intentionally treats broad
  coverage as distinct from affordability and effective access:
  [Starlink availability map](https://starlink.com/map).
