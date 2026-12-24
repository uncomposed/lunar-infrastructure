// node shoot.mjs <shot, e.g. s04> <out.png> [frames=9] [width=640]
// Builds that shot alone, then saves evenly spaced frames as one contact sheet.
import { createRequire } from "node:module";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { bundle } from "./build.mjs";
import { SHOTS } from "./timeline.js";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright");
const [name, out, n = "9", w = "640"] = process.argv.slice(2), d = SHOTS.find((s) => s.id === name.slice(0, 3)) ?? SHOTS[0], dir = mkdtempSync(tmpdir() + "/reel-");
await bundle(dir + "/i.html", [name]);
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
try {
  const p = await b.newPage({ viewport: { width: +w, height: Math.round(w * 9 / 16) } }), bad = []; p.on("pageerror", (e) => bad.push(e.message)); p.on("console", (m) => m.type() === "error" && bad.push(m.text()));
  await p.goto(`file://${dir}/i.html?still=1&use=${d.id === name.slice(0, 3) ? name : "s01=" + name}&t=${d.start}`); await p.waitForSelector("body[data-ready]", { timeout: 60000 }).catch(() => {});
  if (bad.length) { console.error("ERRORS:\n" + bad.join("\n")); process.exitCode = 1; }
  const shots = [], times = Array.from({ length: +n }, (_, i) => d.start + (d.end - d.start) * (i + 0.5) / +n);
  for (const t of times) { await p.evaluate((t) => window.reel.seek(t), t); shots.push((await p.screenshot()).toString("base64")); }
  const cols = Math.min(3, +n), s = await b.newPage({ viewport: { width: cols * +w, height: Math.ceil(+n / cols) * Math.round(w * 9 / 16) } });
  await s.setContent(`<body style="margin:0;display:grid;grid-template-columns:repeat(${cols},${w}px);background:#000">${shots.map((x) => `<img style="display:block;width:${w}px" src="data:image/png;base64,${x}">`).join("")}`); await s.waitForTimeout(200); await s.screenshot({ path: out });
  console.log(out, "times", times.map((t) => (t - d.start).toFixed(2)).join(" "), bad.length ? "WITH ERRORS" : "no errors");
} finally { await b.close(); rmSync(dir, { recursive: true }); }
