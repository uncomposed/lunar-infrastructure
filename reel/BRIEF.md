# Building a shot for "Down pays for up"

A 60-second WebGL film about how lunar industry starts. It follows one glowing blue tonne of lunar
oxygen around a loop: Moon, tether, L1, Earth's air, low orbit, and back. The feel is a confident
documentary: real hard sunlight, black sky, huge scale, calm camera moves with weight. Not a tech demo.

Colours always mean the same thing: **blue** oxygen, **orange** cargo from Earth, **silver** lunar metal,
**gold** power. Do not use them for anything else.

## What you write
One file, `shots/<name>.js`, exporting `create(kit)` which returns `{ scene, camera, update(t, p), bloom? }`.
- `t` is seconds since the shot began, `p` is 0 to 1. The film can be scrubbed, so `update` must set
  everything from `t` alone: no state carried between calls, no clocks, no Math.random (use `kit.rng`).
- `kit.js` re-exports `hardware.js` (the props) and `maps.js` (the real Moon and Earth, built by `maps/make_maps.py`). `node order.mjs` checks that no shot depends on what was shown before it.
- Look: match the Artemis II crew photographs. Dim, warm grey Moon; bright, pale, cloudy Earth with a thin edge; near-black shadows; almost no stars.
- `ledger.js` is the one record of what is where: every load, every lander visit, and everything that stands at the base. Shots take their times and places from it. `node ledger.mjs` fails if the picture disagrees. Tag anything new that carries over between shots.
- The clickable version is `node build.mjs --explore`. Its words are in `cards.js`; `kit.js` tags each model with its card, and a shot can add `marks(t)` for anything that is not a tagged model. `node explore.mjs` fails if a stop, card or story step does not match what is on screen. `whatif.py` makes the numbers for taking a piece away.
- `landers.js` builds the base (`base()`) and its landers: three stay for good, two pads refill and refly. Never place a second copy of these by hand. `counter.py --write` writes the model's numbers to `counter.json`, which the counter reads.
- `models.js` loads real parts cut from NASA's public 3D library by `models/make_models.mjs`. Build machines from them with `kit.fit`. Take no insignia, logos or flags.
- Read `kit.js` first. Use its props, lights, ground, planets and helpers so shots match. You may build extra
  things inside your own file. Get THREE from `kit.THREE`. Do not import anything.
- Do not edit any other file. If the kit has a bug or lacks something, say so in your report.
- Titles, year, counter and captions are drawn by the page. Keep the key action out of the bottom fifth and
  top corners. Put no text in the scene.
- Must run at 60 fps on an ordinary laptop: at most about 300 draw calls (use InstancedMesh for crowds), one shadow-casting
  light, and no more than 20,000 particles. Do not allocate objects in `update`.

## Check your work
`node shoot.mjs <name> <out.png> [frames] [width]` builds your shot alone and saves a contact sheet. Look at it
with the Read tool, and judge it honestly as a viewer would: is the action clear without words, is the subject framed, is anything
clipping, floating, black, blown out or too small? Look closely at the key moments with more frames. Fix and repeat, up to about
six rounds. Write images only to the scratch folder you are given.

## Report back, under 150 words
What the shot shows, what you are not happy with, any kit problems, and how many rounds you took.

## Facts every shot shares
- The base: see `SITE` and `PADS` in `ledger.js`. Sun from
  `kit.sun(scene)` at its default direction. The tank waits near (-1.5, 1.6, 6). `alternates/s04_simple.js` is a finished example.
- Earth is always partly lit by the same Sun. No sound and no visible blast in vacuum; dust flies in low, flat arcs and drops fast.
- `kit.moon` craters look stamped when close. Keep it distant, or see how `alternates/s04_simple.js` replaces it.
- The chosen tether shot is now `shots/s04.js`. It has the best Moon ground (craters from the feet to a curved horizon, rocks,
  landing lights). If your shot shows the surface, copy that ground approach and base layout into your own file so shots match.
- `kit.stars()` defaults to a radius of 5,000; pass a larger one, and a larger camera far, for big scenes.
- Several shots are being built at once on a 4-core machine. Render 6 to 9 frames at 640 wide at a time.
