// node models/make_models.mjs <NASA-3D-Resources folder> [out folder]
// Cuts the parts the film uses out of NASA's own models (github.com/nasa/NASA-3D-Resources, free to use; no insignia taken),
// thins the heaviest ones, and writes parts.glb.gz (shapes only) and one set of small textures per material.
// Needs: npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions draco3dgltf meshoptimizer sharp
import { NodeIO, Document } from "@gltf-transform/core"; import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { quantize, weld, simplifyPrimitive, prune, dedup, unpartition } from "@gltf-transform/functions";
import draco3d from "draco3dgltf"; import { MeshoptSimplifier } from "meshoptimizer"; import sharp from "sharp";
import { writeFileSync, mkdirSync, readdirSync } from "node:fs"; import { gzipSync } from "node:zlib";
const [src, out = new URL(".", import.meta.url).pathname] = process.argv.slice(2); mkdirSync(out, { recursive: true }); await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "draco3d.decoder": await draco3d.createDecoderModule() });
const read = (f) => io.read(`${src}/3D Models/${f}`), doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene(), mats = new Map(), sizes = {};
const mat = (name) => { if (!mats.has(name)) mats.set(name, doc.createMaterial(name)); return mats.get(name); };
/** list: [{ node, m }]. m is a function on points, or none for the part's own axes. Colours come along where a material has no picture. */
function part(name, list, { keep = 1, error = 0.004, world = false, only, paint, sloppy } = {}) {
  const bins = new Map();
  for (const node of list) for (const p of node.getMesh().listPrimitives()) {
    const M = p.getMaterial(), key = paint ? "paint" : M.getName(); if (only && !only(M)) continue; if (!bins.has(key)) bins.set(key, { P: [], N: [], T: [], C: [], I: [] });
    const b = bins.get(key), at = b.P.length / 3, w = world ? node.getWorldMatrix() : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], A = p.getAttribute("POSITION"), B = p.getAttribute("NORMAL"), U = p.getAttribute("TEXCOORD_0"), v = [], col = M.getBaseColorFactor(), n = A.getCount();
    for (let i = 0; i < n; i++) {
      A.getElement(i, v); b.P.push(...[0, 1, 2].map((k) => w[k] * v[0] + w[4 + k] * v[1] + w[8 + k] * v[2] + w[12 + k]));
      B.getElement(i, v); const q = [0, 1, 2].map((k) => w[k] * v[0] + w[4 + k] * v[1] + w[8 + k] * v[2]), l = Math.hypot(...q) || 1; b.N.push(...q.map((x) => x / l));
      if (paint) b.C.push(...col.slice(0, 3)); else if (U) { U.getElement(i, v); b.T.push(v[0], v[1]); }
    }
    const I = p.getIndices(); if (I) for (let i = 0; i < I.getCount(); i++) b.I.push(at + I.getScalar(i)); else for (let i = 0; i < n; i++) b.I.push(at + i);
  }
  const mesh = doc.createMesh(name), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let tris = 0;
  for (const [key, b] of bins) {
    const acc = (type, a) => doc.createAccessor().setType(type).setArray(new Float32Array(a)).setBuffer(buf), p = doc.createPrimitive().setMaterial(mat(key)).setAttribute("POSITION", acc("VEC3", b.P)).setAttribute("NORMAL", acc("VEC3", b.N)).setIndices(doc.createAccessor().setType("SCALAR").setArray(new Uint32Array(b.I)).setBuffer(buf));
    if (b.T.length) p.setAttribute("TEXCOORD_0", acc("VEC2", b.T)); if (b.C.length) p.setAttribute("COLOR_0", acc("VEC3", b.C)); mesh.addPrimitive(p);
    for (let i = 0; i < b.P.length; i++) { lo[i % 3] = Math.min(lo[i % 3], b.P[i]); hi[i % 3] = Math.max(hi[i % 3], b.P[i]); }
  }
  scene.addChild(doc.createNode(name).setMesh(mesh)); sizes[name] = { lo: lo.map((x) => +x.toFixed(2)), hi: hi.map((x) => +x.toFixed(2)), keep, error, sloppy, mesh };
}
const pictures = async (d, names) => { for (const m of d.getRoot().listMaterials()) if (names.includes(m.getName())) {
  const id = m.getName().replace(/\W/g, "_"), save = async (t, kind, size, q) => t && writeFileSync(`${out}/${id}.${kind}.webp`, await sharp(t.getImage()).resize(size).webp({ quality: q, smartSubsample: true }).toBuffer());
  await save(m.getBaseColorTexture(), "color", 1024, 72); if (m.getNormalTexture()) {
    // Mirror tiles (the smoothest areas) are each tilted at random in the source, which glitters like a disco ball. Lay them nearly flat.
    const raw = async (t) => sharp(t.getImage()).resize(1024).removeAlpha().raw().toBuffer(), n = await raw(m.getNormalTexture()), r = m.getMetallicRoughnessTexture() && await raw(m.getMetallicRoughnessTexture()); let flat = 0;
    if (r) for (let i = 0; i < n.length; i += 3) { const k = Math.min(1, Math.max(0, (90 - r[i + 1]) / 40)) * (r[i + 2] > 128 ? 0.94 : 0); if (k) flat++; for (let c = 0; c < 3; c++) n[i + c] += ([128, 128, 255][c] - n[i + c]) * k; }
    console.log(id, "mirror area", (300 * flat / n.length).toFixed(1) + "%"); writeFileSync(`${out}/${id}.normal.webp`, await sharp(n, { raw: { width: 1024, height: 1024, channels: 3 } }).webp({ quality: 72, smartSubsample: true }).toBuffer());
  } await save(m.getMetallicRoughnessTexture(), "orm", 512, 70);
} };
const by = (d, f) => d.getRoot().listNodes().filter((n) => n.getMesh() && f(n.getName())), one = (d, name) => by(d, (n) => n === name);

const gate = await read("Gateway/Gateway Core.glb");
part("cargoModule", one(gate, "ERMXL_LoRes")); part("tugBody", one(gate, "Maxar_PPE.001")); part("bigArray", one(gate, "Maxar_PPE Array")); part("halo", one(gate, "NG_HALO.001")); part("airlock", one(gate, "Airlock")); part("radiator", one(gate, "Airlock_radiator"));
part("dock", one(gate, "NDS port active")); part("hatch", one(gate, "NDS port active hatch")); part("ring", one(gate, "NDS port passive"));
part("boomA", one(gate, "Big Arm_4")); part("boomB", one(gate, "Big Arm_5")); part("wrist", one(gate, "Little_Arm_1")); part("finger", one(gate, "Little_Arm_5")); part("hand", one(gate, "Little_Arm_9"));
await pictures(gate, ["ERMXL_main", "ERMXL_aux", "PPE_main", "PPE_aux", "HALO_main", "HALO_aux", "ALM_main", "ALM_aux", "NDS_ports", "DSXR"]);
const lm = await read("Apollo Lunar Module/Apollo Lunar Module.glb");
part("lmLegs", by(lm, (n) => /^group31 /.test(n)), { world: true, paint: true, keep: 0.45 }); part("lmBell", one(lm, "group13 pC"), { world: true, paint: true }); part("lmThrusters", by(lm, (n) => /^group13 (?!p[2C])/.test(n)), { world: true, paint: true, keep: 0.3 });
const sev = await read("Space Exploration Vehicle/Space Exploration Vehicle.glb"); part("rover", by(sev, () => true), { world: true, keep: 0.03, error: 0.04 }); await pictures(sev, ["MMSEV"]);
const dig = await read("Regolith Advanced Surface Systems Operations Robot (RASSOR)/Regolith Advanced Surface Systems Operations Robot (RASSOR).glb"); part("digger", by(dig, () => true), { world: true, paint: true, keep: 0.022, sloppy: true });

await doc.transform(weld());
for (const [name, s] of Object.entries(sizes)) { for (const p of s.mesh.listPrimitives()) if (s.sloppy) {
  // Machined parts with millions of bolts and slots: merge by position grid, then shade each face flat.
  const I = p.getIndices(), P = p.getAttribute("POSITION"), C = p.getAttribute("COLOR_0"), pos = new Float32Array(P.getArray()), goal = Math.floor(I.getCount() * s.keep / 3) * 3, [ix] = MeshoptSimplifier.simplifySloppy(new Uint32Array(I.getArray()), pos, 3, null, goal, 1), A = [], N = [], K = [];
  for (let i = 0; i < ix.length; i += 3) { const [a, b, c] = [0, 1, 2].map((k) => pos.slice(ix[i + k] * 3, ix[i + k] * 3 + 3)), u = b.map((x, k) => x - a[k]), v = c.map((x, k) => x - a[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; for (const q of [a, b, c]) { A.push(...q); N.push(...n.map((x) => x / l)); K.push(0.42, 0.46, 0.51); } }
  P.setArray(new Float32Array(A)); p.getAttribute("NORMAL").setArray(new Float32Array(N)); C.setArray(new Float32Array(K)); I.setArray(new Uint32Array(A.length / 3).map((_, i) => i));
} else if (s.keep < 1) simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: s.keep, error: s.error }); s.tris = s.mesh.listPrimitives().reduce((a, p) => a + p.getIndices().getCount() / 3, 0); console.log(name.padEnd(12), String(s.tris).padStart(6), s.lo.join(), "..", s.hi.join(), s.mesh.listPrimitives().map((p) => p.getMaterial().getName()).join("|")); }
await doc.transform(dedup({ keepUniqueNames: true }), prune({ keepAttributes: true }), quantize({ quantizePosition: 14, quantizeTexcoord: 12, quantizeNormal: 8, quantizeColor: 8 }), unpartition());
const bin = await io.writeBinary(doc), z = gzipSync(bin, { level: 9 }); writeFileSync(`${out}/parts.glb.gz`, z); console.log("shapes", bin.length, "->", z.length);
