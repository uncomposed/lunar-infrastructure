// node ledger.mjs   Does the film show what ledger.js says? Fails if a load or lander is on screen where the record does not
// put it, if one the record expects is missing, if the record breaks its own rules, or if the counter is not the model's.
import { createRequire } from "node:module"; import { mkdtempSync, rmSync, readFileSync } from "node:fs";
import { SHOTS, COUNTER, shotAt } from "./timeline.js"; import { LOADS, holder, broken, standing, STAY, PADS, SITE } from "./ledger.js"; import { bundle } from "./build.mjs";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright"), bad = new Set(broken()), model = JSON.parse(readFileSync(new URL("counter.json", import.meta.url)));
const shown = [...new Set(COUNTER.map((c) => c[1]))], want = model.steps.map((s) => s.launched_per_landed);
if (JSON.stringify(shown) !== JSON.stringify(want)) bad.add(`counter shows ${shown}, the model says ${want}`);
const grab = SHOTS.find((s) => s.id === "s04"); if (grab.year[1] + 1 < model.tether_year) bad.add(`tether at work in year ${grab.year[1]}, the model first has it in year ${model.tether_year}`);
// Which loads each shot must show for as long as it says. "far" is when the camera has left the base.
const MUST = { s01: [[2.6, 5, "pod-0-0"]], s02: [[5, 9.6, "pod-0-0"]], s03: [[9.6, 18.7, "tank-1"], [9.6, 18.7, "pod-0-0"], [12.4, 18.7, "pod-3-0"]], s04: [[18.7, 27.3, "tank-1"], [18.7, 23, "pod-t1"], [27, 30.2, "pod-t2"]], s05: [[30.2, 33.4, "tank-1"]], s06: [[33.4, 38.9, "tank-1"]], s07: [[38.9, 39.8, "tank-1"], [38.9, 39.8, "pod-tug"], [38.9, 39.8, "pod-ship-2"]] };
const dir = mkdtempSync("/tmp/led-"); await bundle(dir + "/i.html", SHOTS.map((s) => s.id));
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] }), times = []; for (let t = 0.05; t < 60; t += 0.1) times.push(+t.toFixed(2));
let seen = 0; const pages = 3;
await Promise.all(Array.from({ length: pages }, async (_, n) => {
  const p = await b.newPage({ viewport: { width: 64, height: 36 } }); await p.goto(`file://${dir}/i.html?still=1`); await p.waitForSelector("body[data-ready]", { timeout: 90000 });
  for (let i = n; i < times.length; i += pages) {
    const t = times[i], { id } = shotAt(t), things = await p.evaluate((t) => window.reel.things(t), t), say = (m) => bad.add(`${id} ${t}s: ${m}`), here = new Set(), near = 0.08; // loads just let go, or about to be caught, are beside the claw
    for (const o of things.filter((o) => o.kind)) {
      seen++; if (!o.load) { say(`an untracked ${o.kind} load`); continue; } if (!LOADS[o.load]) { say(`${o.load} is not in the record`); continue; }
      if (here.has(o.load)) say(`${o.load} is there twice`); here.add(o.load); if (LOADS[o.load].kind !== o.kind) say(`${o.load} is drawn as ${o.kind}`);
      const h = holder(o.load, t), soon = [h, holder(o.load, t - near), holder(o.load, t + near)]; if (!h) { say(`${o.load} is on screen before it exists`); continue; }
      const held = soon.some((h) => h && (h === "free" && [-0.4, 0.4].some((e) => holder(o.load, t + e) === "tether") ? true : h === "base" ? Math.abs(o.up) < 4 : h === "free" ? !o.by.length : o.by.includes(h)));
      if (!held) say(`${o.load} should be with ${h}; it is with ${o.by.join(", ") || "nothing"} (height ${o.up.toFixed(1)})`);
    }
    for (const [a, z, load] of MUST[id] ?? []) if (t >= a && t < z && !here.has(load)) say(`${load} is missing`);
    // The landers that stay must be in every shot of the base, on their pads.
    if (id === "s03" || (id === "s04" && t < 23) || id === "s08") for (const [x, z] of standing(t)) if (t - near > 0 && standing(t - near).some((q) => q[0] === x && q[1] === z) && !things.some((o) => o.lander && Math.hypot(o.x - x, o.z - z) < 1)) say(`no lander on the pad at ${x}, ${z}`);
    // So must the base itself: every fixture, in its place.
    if (id === "s03" || (id === "s04" && t < 23) || id === "s08") for (const [name, at] of Object.entries(SITE)) { const f = things.filter((o) => o.fixture === name); if (f.length !== 1) say(`${name} is there ${f.length} times`); else if (at && Math.hypot(f[0].x - at[0], f[0].z - at[1]) > 0.1) say(`${name} has moved`); }
    if (id === "s08") for (const o of things) if (o.lander && !STAY.some(([x, z]) => Math.hypot(o.x - x, o.z - z) < 1) && !PADS.some(([x, z]) => Math.hypot(o.x - x, o.z - z) < 1)) say("a lander off its pad");
  }
}));
await b.close(); rmSync(dir, { recursive: true });
const list = [...bad]; for (const m of list.slice(0, 25)) console.log(m);
console.log(list.length ? `${list.length} disagreements` : `film and record agree: ${times.length} moments, ${seen} loads checked`); if (list.length) process.exitCode = 1;
