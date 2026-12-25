// node build.mjs [out.html] [--explore]   Bundles everything into one file. --explore makes the version that can be paused and clicked.
import { build } from "esbuild";
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { SHOTS } from "./timeline.js";
const here = dirname(fileURLToPath(import.meta.url));
export async function bundle(out, only, explore = false) {
  const files = readdirSync(here + "/shots").filter((f) => f.endsWith(".js") && (!only || only.some((o) => f === o + ".js")));
  const code = files.map((f, i) => `import * as m${i} from ${JSON.stringify(here + "/shots/" + f)};`).join("\n") + `\nexport const MODULES={${files.map((f, i) => `${JSON.stringify(f.slice(0, -3))}:m${i}`)}};`;
  const r = await build({ entryPoints: [here + "/main.js"], bundle: true, minify: true, format: "esm", write: false, define: { EXPLORE: String(explore) }, treeShaking: true, loader: { ".webp": "dataurl", ".gz": "binary" }, plugins: [{ name: "shots", setup(b) { b.onResolve({ filter: /^virtual:shots$/ }, () => ({ path: "shots", namespace: "v" })); b.onLoad({ filter: /.*/, namespace: "v" }, () => ({ contents: code, resolveDir: here })); } }] });
  const js = r.outputFiles[0].text.replaceAll("</script", "<\\/script"); mkdirSync(dirname(out), { recursive: true });
  let page = readFileSync(here + "/page.html", "utf8"); if (explore) page = page.replace(/<title>.*?<\/title>/, "<title>Down pays for up, explained</title>").replace("Press play, or drag the timeline.", "Pause at any point to get labels, then click anything for an explanation, follow one load through the film, or take a piece away and see what it costs.");
  writeFileSync(out, page.replace("/*APP*/", () => js));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) { const x = process.argv.includes("--explore"), out = process.argv.slice(2).find((a) => !a.startsWith("--")); await bundle(resolve(out ?? `${here}/dist/${x ? "explore" : "index"}.html`), SHOTS.map((s) => s.id), x); }
