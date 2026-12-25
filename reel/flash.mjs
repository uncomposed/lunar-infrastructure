// node flash.mjs [from] [to]   Steps through the film at 12.5 frames a second and lists quick brightness swings.
// Three or more opposite swings of over 10% within one second would be a flashing risk.
import { createRequire } from "node:module";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { bundle } from "./build.mjs";
import { SHOTS } from "./timeline.js";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright"), dir = mkdtempSync(tmpdir() + "/reel-");
await bundle(dir + "/i.html", SHOTS.map((s) => s.id));
const A = +(process.argv[2] ?? 0), B = +(process.argv[3] ?? 60);
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
try {
  const part = async (from, to) => { const p = await b.newPage({ viewport: { width: 240, height: 135 } }); await p.goto(`file://${dir}/i.html?still=1&t=${from}`, { timeout: 120000 }); await p.waitForSelector("body[data-ready]", { timeout: 90000 });
    return p.evaluate(([from, to]) => { const c = document.createElement("canvas"); c.width = 240; c.height = 135; const g = c.getContext("2d", { willReadFrequently: true }), src = document.querySelector("canvas"), out = []; for (let i = Math.round(from * 12.5); i < to * 12.5; i++) { window.reel.seek(i / 12.5); g.drawImage(src, 0, 0, 240, 135); const d = g.getImageData(0, 0, 240, 135).data, l = Array(144).fill(0); for (let y = 0; y < 135; y++) for (let x = 0; x < 240; x++) { const k = (y * 240 + x) * 4; l[(y / 15 | 0) * 16 + (x / 15 | 0)] += (0.2126 * (d[k] / 255) ** 2.2 + 0.7152 * (d[k + 1] / 255) ** 2.2 + 0.0722 * (d[k + 2] / 255) ** 2.2) / 225; } out.push(l); } return out; }, [from, to]); };
  const F = (await Promise.all([0, 1, 2, 3].map((i) => part(A + (B - A) * i / 4, A + (B - A) * (i + 1) / 4)))).flat(); let worst = [0, 0];
  // Per cell: count direction changes of at least 0.1 in relative brightness inside each second, then the share of the picture with three or more.
  for (let i = 0; i + 13 <= F.length; i++) { let n = 0; for (let c = 0; c < 144; c++) { let turns = 0, dir = 0, ref = F[i][c]; for (let j = 1; j < 13; j++) { const d = F[i + j][c] - ref; if (dir >= 0 && d < -0.1) { turns++; dir = -1; ref = F[i + j][c]; } else if (dir <= 0 && d > 0.1) { turns++; dir = 1; ref = F[i + j][c]; } else if (dir * d > 0) ref = F[i + j][c]; } if (turns >= 6) n++; } if (n / 144 > worst[0]) worst = [n / 144, A + i / 12.5]; }
  console.log(`frames ${F.length}; largest share of the picture flashing three times in a second: ${(worst[0] * 100).toFixed(0)}% at ${worst[1].toFixed(1)} s (limit used: 25%)`); if (worst[0] > 0.25) process.exitCode = 1;
} finally { await b.close(); rmSync(dir, { recursive: true }); }
