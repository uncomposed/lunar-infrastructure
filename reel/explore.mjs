// node explore.mjs [out.png]   Checks the paused, clickable version: every stop has labels, every card has words, every step of
// every story really shows its thing, and the counter agrees with whatif.json. With a path, also draws every stop.
import { createRequire } from "node:module"; import { mkdtempSync, rmSync, readFileSync } from "node:fs";
import { STOPS, CARDS } from "./cards.js"; import { SHOTS, shotAt } from "./timeline.js"; import { LOADS } from "./ledger.js"; import { bundle } from "./build.mjs";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright"), bad = [], out = process.argv[2], W = out ? 960 : 640, what = JSON.parse(readFileSync(new URL("whatif.json", import.meta.url))), model = JSON.parse(readFileSync(new URL("counter.json", import.meta.url)));
["", "p", "pt", "pts", "ptsg"].forEach((k, i) => { if (what[k].ratio !== model.steps[i].exact) bad.push(`whatif.json and counter.json disagree on "${k}"`); });
for (const s of STOPS) { if (shotAt(s.from) !== shotAt(s.hold)) bad.push(`stop "${s.title}" spans two shots`); for (const p of s.pins) if (!CARDS[p]) bad.push(`stop "${s.title}" names a card that does not exist: ${p}`); }
for (const [id, c] of Object.entries(CARDS)) { const n = c.text.split(/\s+/).length; if (n > 55) bad.push(`card ${id} has ${n} words`); if (!c.basis?.length) bad.push(`card ${id} does not say how far to trust it`); if (!STOPS.some((s) => s.pins.includes(id))) bad.push(`card ${id} is never labelled`); }
const dir = mkdtempSync("/tmp/exp-"); await bundle(dir + "/i.html", SHOTS.map((s) => s.id), true);
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] }), pages = 3, shots = [];
const jobs = [...STOPS.map((s, i) => ({ s, i })), ...Object.entries(CARDS).flatMap(([card, c]) => (c.story ?? []).map(([t, words, via]) => ({ card, via: via ?? card, t, words }))), ...Object.keys(LOADS).map((load) => ({ load }))];
await Promise.all(Array.from({ length: pages }, async (_, n) => {
  const p = await b.newPage({ viewport: { width: 160, height: 90 } }); p.on("pageerror", (e) => bad.push("page error: " + e.message)); await p.goto(`file://${dir}/i.html`); await p.waitForSelector("body.loaded", { timeout: 170000 });
  await p.evaluate(() => { document.body.classList.remove("poster"); window.reel.ext.state(false); });
  let big = false;
  for (const j of jobs.filter((_, i) => i % pages === n)) {
    if (!!j.s !== big) { big = !!j.s; await p.setViewportSize(big ? { width: W, height: W * 9 / 16 } : { width: 160, height: 90 }); await p.waitForFunction((w) => document.querySelector("#stage").clientWidth > w - 2, big ? W : 158); await p.waitForTimeout(400); }
    if (j.s) {
      const r = await p.evaluate((t) => { window.reel.seek(t); return { pins: [...document.querySelectorAll(".pin")].map((e) => e.textContent), title: document.querySelector("#scene h2").textContent, want: window.reel.ext.test.shown().map((o) => o.card) }; }, j.s.hold);
      if (r.title !== j.s.title) bad.push(`at ${j.s.hold} the words are "${r.title}"`); if (r.pins.length < 2) bad.push(`stop "${j.s.title}" shows only ${r.pins.join(", ") || "no labels"}`); const lost = j.s.pins.slice(0, 6).filter((c) => !r.want.includes(c)); if (lost.length) console.log(`note: "${j.s.title}" has no ${lost.join(", ")} in view`);
      if (out) shots[j.i] = (await p.screenshot()).toString("base64");
    } else if (j.card) { if (!await p.evaluate(({ t, via }) => { window.reel.seek(t); return window.reel.ext.test.inView().some((o) => o.card === via); }, j)) bad.push(`${CARDS[j.card].name}: not in view at ${j.t} s ("${j.words}")`); }
    else for (const [t, words] of await p.evaluate((load) => window.reel.ext.test.storyOf({ card: "tank", load }), j.load)) if (!await p.evaluate(({ t, load }) => { window.reel.seek(t); return window.reel.ext.test.inView().some((o) => o.load === load); }, { t, load: j.load })) bad.push(`${j.load}: not in view at ${t} s ("${words}")`);
  }
}));
if (out) { const p = await b.newPage({ viewport: { width: W * 3, height: Math.ceil(STOPS.length / 3) * W * 9 / 16 } }); await p.setContent(`<style>*{margin:0}body{display:grid;grid-template-columns:repeat(3,${W}px)}img{display:block}</style>` + shots.map((s) => `<img src="data:image/png;base64,${s}">`).join("")); await p.screenshot({ path: out }); }
await b.close(); rmSync(dir, { recursive: true }); for (const m of bad) console.log(m); console.log(bad.length ? `${bad.length} problems` : `all ${STOPS.length} stops, ${Object.keys(CARDS).length} cards and their stories check out`); if (bad.length) process.exitCode = 1;
