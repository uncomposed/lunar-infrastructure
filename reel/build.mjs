// node build.mjs [out.html]   Bundles everything into one file.
import { build } from "esbuild";
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { SHOTS } from "./timeline.js";
const here = dirname(fileURLToPath(import.meta.url));
export async function bundle(out, only) {
  const files = readdirSync(here + "/shots").filter((f) => f.endsWith(".js") && (!only || only.some((o) => f === o + ".js")));
  const code = files.map((f, i) => `import * as m${i} from ${JSON.stringify(here + "/shots/" + f)};`).join("\n") + `\nexport const MODULES={${files.map((f, i) => `${JSON.stringify(f.slice(0, -3))}:m${i}`)}};`;
  const r = await build({ entryPoints: [here + "/main.js"], bundle: true, minify: true, format: "esm", write: false, loader: { ".webp": "dataurl", ".gz": "binary" }, plugins: [{ name: "shots", setup(b) { b.onResolve({ filter: /^virtual:shots$/ }, () => ({ path: "shots", namespace: "v" })); b.onLoad({ filter: /.*/, namespace: "v" }, () => ({ contents: code, resolveDir: here })); } }] });
  const js = r.outputFiles[0].text.replaceAll("</script", "<\\/script"); mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, readFileSync(here + "/page.html", "utf8").replace("/*APP*/", () => js));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) await bundle(resolve(process.argv[2] ?? here + "/dist/index.html"), SHOTS.map((s) => s.id));
