// node film.mjs <out.png> [width=480] [times...]   Builds the whole film and checks it as one piece:
// a contact sheet either side of every cut (or at the times given), plus errors, draw calls and triangles per shot.
import { createRequire } from "node:module";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { bundle } from "./build.mjs";
import { SHOTS } from "./timeline.js";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright");
const [out, w = "480", ...given] = process.argv.slice(2), dir = mkdtempSync(tmpdir() + "/reel-"), W = +w, H = Math.round(W * 9 / 16);
await bundle(dir + "/i.html", SHOTS.map((s) => s.id));
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
try {
  const p = await b.newPage({ viewport: { width: W, height: H } }), bad = []; p.on("pageerror", (e) => bad.push(e.message)); p.on("console", (m) => m.type() === "error" && bad.push(m.text().slice(0, 600)));
  await p.goto(`file://${dir}/i.html?still=1`); await p.waitForSelector("body[data-ready]", { timeout: 60000 }).catch(() => {});
  const times = given.length ? given.map(Number) : SHOTS.slice(1).flatMap((s) => [s.start - 0.12, s.start + 0.12]), img = [], stat = [];
  for (const t of times) { await p.evaluate((t) => window.reel.seek(t), t); img.push((await p.screenshot()).toString("base64")); }
  for (const s of SHOTS) stat.push(s.id + " " + await p.evaluate((ts) => { let c = 0, n = 0; for (const t of ts) { window.reel.seek(t); const i = window.reel.info(); c = Math.max(c, i.calls); n = Math.max(n, i.triangles); } return `${c} calls ${(n / 1e6).toFixed(2)}M tris`; }, [0.1, 0.3, 0.5, 0.7, 0.9].map((k) => s.start + k * (s.end - s.start))));
  const cols = given.length ? 4 : 4, q = await b.newPage({ viewport: { width: cols * W, height: Math.ceil(img.length / cols) * H } });
  await q.setContent(`<body style="margin:0;display:grid;grid-template-columns:repeat(${cols},${W}px);background:#000">${img.map((x) => `<img style="display:block;width:${W}px" src="data:image/png;base64,${x}">`).join("")}`); await q.waitForTimeout(200); await q.screenshot({ path: out });
  console.log(stat.join("\n")); console.log(bad.length ? "ERRORS\n" + bad.join("\n") : "no errors"); if (bad.length) process.exitCode = 1;
} finally { await b.close(); rmSync(dir, { recursive: true }); }
