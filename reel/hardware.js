// The hardware: every tank, pod, lander, panel, plant, tug, shuttle and grapple in the film. kit.js re-exports it all.
// Units are roughly metres. Everything is deterministic.
// Each prop is a pile of simple shapes merged into one mesh per skin (paint, metal, foil), tinted by vertex colour, so detail costs
// triangles and not draw calls. Shapes and textures are made once and shared; materials are new each time, because shots edit them.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { PAL, std, lit, lerp, smooth, rng, noise, glow, mesh as M, SUN } from "./kit.js";
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), PI = Math.PI, UP = V(0, 1, 0), memo = {}, once = (k, f) => memo[k] ??= f();
const box = (x, y, z, sy = 1) => new THREE.BoxGeometry(x, y, z, 1, sy, 1), slab = (x, y, z, r = 0.02) => new RoundedBoxGeometry(x, y, z, 1, r);
const cyl = (a, b, h, n = 28, open = false, sy = 1) => new THREE.CylinderGeometry(a, b, h, n, sy, open), hoop = (R, r, n = 48, m = 8) => new THREE.TorusGeometry(R, r, m, n), ball = (r, n = 16) => new THREE.SphereGeometry(r, n, n / 2);
/** A turned part from [radius, height] pairs, outside face going up. Corners stay sharp. */
const turn = (p, n = 48) => new THREE.LatheGeometry(p.flatMap((q, i) => { const v = new THREE.Vector2(...q); return i && i < p.length - 1 ? [v, v.clone()] : [v]; }), n);
/** Flat-sided drum. */
const facet = (a, b, h, n = 8) => { const s = cyl(a, b, h, n), g = s.toNonIndexed(); g.computeVertexNormals(); return Object.assign(g, { type: s.type, parameters: s.parameters }); };
const SILVER = 0xd3d9e0, STEEL = 0x8a919b, GUN = 0x4a5059, DARK = 0x24272d, WHITE = 0xf2f4f7, GOLD = 0xc9a268, FOIL = 0xc4c8cd, GREY = 0x9aa0a8;

// ---- Skins -------------------------------------------------------------------------------------------------------------
/** Random smooth field that repeats every tile; u and v run 0 to 1. */
function field(nx, ny, seed) {
  const r = rng(seed), a = Float32Array.from({ length: nx * ny }, r);
  return (u, v) => { u *= nx; v *= ny; const i = Math.floor(u), j = Math.floor(v), s = u - i, t = v - j, p = s * s * (3 - 2 * s), q = t * t * (3 - 2 * t), x0 = i % nx, x1 = (i + 1) % nx, y0 = (j % ny) * nx, y1 = ((j + 1) % ny) * nx; return lerp(lerp(a[y0 + x0], a[y0 + x1], p), lerp(a[y1 + x0], a[y1 + x1], p), q); };
}
/** Texture from fn(u, v, index), which returns a grey 0..1 or [r, g, b]. */
function bake(n, fn, srgb = false) {
  const d = new Uint8Array(n * n * 4); for (let j = 0, i = 0; j < n; j++) for (let k = 0; k < n; k++, i++) { const c = fn(k / n, j / n, i), g = c.length ? c : [c, c, c]; for (let q = 0; q < 3; q++) d[i * 4 + q] = 255 * Math.min(1, Math.max(0, g[q])); d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t;
}
/** Normal map from a height field that repeats. */
const bumps = (n, h, k) => bake(n, (u, v, i) => { const x = i % n, y = (i - x) / n, a = (h[y * n + (x + n - 1) % n] - h[y * n + (x + 1) % n]) * k, b = (h[((y + n - 1) % n) * n + x] - h[((y + 1) % n) * n + x]) * k, l = Math.hypot(a, b, 1); return [0.5 + 0.5 * a / l, 0.5 + 0.5 * b / l, 0.5 + 0.5 / l]; });
/** Reads back what draw(g) paints, one 0..1 value per pixel. */
function inked(n, draw) { const c = document.createElement("canvas"); c.width = c.height = n; const g = c.getContext("2d", { willReadFrequently: true }); draw(g); const p = g.getImageData(0, 0, n, n).data; return Float32Array.from({ length: n * n }, (_, i) => p[i * 4] / 255); }

/** What metal sees: black sky, a soft bright patch round the Sun, sunlit ground below. */
const sky = () => once("sky", () => {
  const w = 512, h = 256, d = new Uint16Array(w * h * 4), S = V(...SUN).normalize(), f = THREE.DataUtils.toHalfFloat, one = f(1), p = V();
  for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < w; k++, i += 4) {
    const e = (j + 0.5) / h * PI - PI / 2, a = ((k + 0.5) / w - 0.5) * 2 * PI; p.set(Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a));
    const s = Math.max(0, p.dot(S)), low = smooth(0.02, -0.06, p.y), sun = 16 * s ** 500 + 0.05 * s ** 6, land = (0.1 + 0.12 * noise(a * 5 + 20, e * 9 + 20, 3)) * (0.75 + 0.25 * p.dot(S)) * lerp(1, 0.55, -Math.min(0, p.y));
    d[i] = f(low * land + sun + 0.012); d[i + 1] = f(low * land * 0.97 + sun * 0.95 + 0.014); d[i + 2] = f(low * land * 0.92 + sun * 0.88 + 0.02); d[i + 3] = one;
  }
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
});

/** Painted panels, 2 m to a tile: seams, rivets, hatches, faint streaks. */
const paintMaps = () => once("paint", () => {
  const n = 1024, r = rng(11), cells = [], split = (x, y, w, h) => { const wide = w > h * (0.8 + 0.5 * r()); if (Math.max(w, h) > 600 || (Math.max(w, h) > 380 && r() < 0.6)) { const k = Math.round((wide ? w : h) * (0.35 + 0.3 * r()) / 16) * 16; if (wide) { split(x, y, k, h); split(x + k, y, w - k, h); } else { split(x, y, w, k); split(x, y + k, w, h - k); } } else cells.push([x, y, w, h, r(), r()]); };
  split(0, 0, n, n);
  const relief = inked(n, (g) => {
    g.fillStyle = "#999"; g.fillRect(0, 0, n, n);
    for (const [x, y, w, h, a, b] of cells) {
      g.strokeStyle = "#333"; g.lineWidth = 2.5; g.strokeRect(x, y, w, h); g.fillStyle = "#c4c4c4";
      for (let i = 14; i < w - 6; i += 32) for (const q of [y + 10, y + h - 10]) { g.beginPath(); g.arc(x + i, q, 2.2, 0, 7); g.fill(); }
      for (let i = 38; i < h - 20; i += 32) for (const q of [x + 10, x + w - 10]) { g.beginPath(); g.arc(q, y + i, 2.2, 0, 7); g.fill(); }
      if (a < 0.28 && w > 120 && h > 120) { const m = 34; g.strokeStyle = "#222"; g.lineWidth = 4; g.beginPath(); g.roundRect(x + m, y + m, w - 2 * m, h - 2 * m, 18); g.stroke(); g.fillStyle = "#333"; for (const [i, j] of [[m + 14, m + 14], [w - m - 14, m + 14], [m + 14, h - m - 14], [w - m - 14, h - m - 14]]) { g.beginPath(); g.arc(x + i, y + j, 4.5, 0, 7); g.fill(); } }
      else if (a > 0.86 && w > 110) for (let i = 0; i < 5; i++) { g.fillStyle = "#222"; g.beginPath(); g.roundRect(x + w * 0.25, y + h * 0.3 + i * 14, w * 0.5, 6, 3); g.fill(); }
    }
  });
  const tone = inked(n, (g) => { for (const [x, y, w, h, , b] of cells) { const v = Math.round(232 + 16 * b); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x, y, w, h); } });
  const cloud = field(7, 7, 1), fine = field(40, 40, 2), streak = field(90, 5, 3), dirt = (u, v) => smooth(0.45, 0.95, 0.55 * cloud(u, v) + 0.2 * fine(u, v) + 0.35 * streak(u, v));
  return {
    map: bake(n, (u, v, i) => { const k = tone[i] * (1 - 0.16 * dirt(u, v)) * (relief[i] < 0.5 ? 0.5 + relief[i] : 1); return [k, k * 0.995, k * 0.985]; }, true),
    roughnessMap: bake(n, (u, v, i) => 0.62 + 0.3 * dirt(u, v) + 0.12 * fine(u, v)), normalMap: bumps(n, relief, 2.2),
  };
});
/** Bare metal, 1 m to a tile: rolled grain, handling marks, slight dents. */
const metalMaps = () => once("metal", () => {
  const n = 512, a = field(4, 256, 5), b = field(9, 9, 6), c = field(60, 60, 7), H = new Float32Array(n * n); for (let j = 0, i = 0; j < n; j++) for (let k = 0; k < n; k++, i++) H[i] = 0.05 * a(k / n, j / n) + 0.8 * b(k / n, j / n) + 0.02 * c(k / n, j / n);
  return { map: bake(n, (u, v) => 0.86 + 0.12 * a(u, v) - 0.06 * smooth(0.4, 1, b(u, v)), true), roughnessMap: bake(n, (u, v) => 0.7 + 0.2 * a(u, v) + 0.12 * smooth(0.3, 1, b(u, v)) + 0.05 * c(u, v)), normalMap: bumps(n, H, 1.6) };
});
/** Crinkled blanket, 0.8 m to a tile: every facet leans its own way, with a taped seam each side. */
const foilMaps = () => once("foil", () => {
  const n = 512, layers = [[6, 0.3, 13], [17, 0.26, 14]].map(([m, k, s]) => { const r = rng(s); return { m, k, p: Array.from({ length: m * m }, () => [r(), r(), r() * 2 - 1, r() * 2 - 1]) }; });
  return { normalMap: bake(n, (u, v) => {
    let x = 0, y = 0; for (const { m, k, p } of layers) { const a = u * m, b = v * m, i = Math.floor(a), j = Math.floor(b); let w = 0, s = 0, t = 0; for (let q = -1; q < 2; q++) for (let o = -1; o < 2; o++) { const c = p[((j + q + m) % m) * m + (i + o + m) % m], e = Math.exp(-11 * Math.hypot(i + o + c[0] - a, (j + q + c[1] - b) * 0.8)); w += e; s += e * c[2]; t += e * c[3]; } x += k * s / w; y += k * t / w; }
    if (v < 0.04) { x *= 0.2; y = v < 0.008 || v > 0.032 ? 0.7 * (v < 0.02 ? 1 : -1) : 0; } const l = Math.hypot(x, y, 1); return [0.5 + 0.5 * x / l, 0.5 + 0.5 * y / l, 0.5 + 0.5 / l];
  }) };
});
/** Heat-shield tiles, 4 by 4 to a tile of 1.818 m, so the gaps line up with the glowing skin in s06. */
const tileMaps = () => once("tiles", () => {
  const n = 512, r = rng(21), tone = Float32Array.from({ length: 16 }, r), fine = field(64, 64, 22), cloud = field(5, 5, 23), gap = (u, v) => Math.min(...[u, v].map((x) => { const f = x * 4 % 1; return Math.min(f, 1 - f); })), H = new Float32Array(n * n);
  for (let j = 0, i = 0; j < n; j++) for (let k = 0; k < n; k++, i++) H[i] = smooth(0.012, 0.05, gap(k / n, j / n)) + 0.05 * fine(k / n, j / n);
  return { map: bake(n, (u, v, i) => { const t = tone[Math.floor(v * 4) * 4 + Math.floor(u * 4)], k = lerp(0.1, (0.62 + 0.3 * t) * (0.78 + 0.3 * cloud(u, v)) * (0.9 + 0.12 * fine(u, v)), smooth(0.008, 0.03, gap(u, v))); return [k, k * lerp(0.93, 1, t), k * lerp(0.86, 1, t)]; }, true), normalMap: bumps(n, H, 2.4) };
});
/** One solar leaf, 4 by 9 cells. The outer edge is bare frame, which frame parts also sample. */
const cellMap = () => once("cells", () => {
  const w = 256, h = 512, c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"), r = rng(9), m = 7, a = (w - 2 * m) / 4, b = (h - 2 * m) / 9; g.fillStyle = "#b9c2cd"; g.fillRect(0, 0, w, h); g.fillStyle = "#0a0f1c"; g.fillRect(m, m, w - 2 * m, h - 2 * m);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 9; j++) { const x = m + i * a + 2, y = m + j * b + 2, p = a - 4, q = b - 4, k = r(), f = g.createLinearGradient(x, y, x + p, y + q); f.addColorStop(0, `rgb(${22 + 9 * k},${48 + 16 * k},${112 + 26 * k})`); f.addColorStop(1, `rgb(${13 + 7 * k},${29 + 11 * k},${78 + 20 * k})`); g.fillStyle = f; g.beginPath(); g.moveTo(x + 9, y); g.lineTo(x + p - 9, y); g.lineTo(x + p, y + 9); g.lineTo(x + p, y + q - 9); g.lineTo(x + p - 9, y + q); g.lineTo(x + 9, y + q); g.lineTo(x, y + q - 9); g.lineTo(x, y + 9); g.fill(); g.fillStyle = "rgba(176,192,214,.75)"; for (const s of [0.2, 0.5, 0.8]) g.fillRect(x + p * s - 0.9, y, 1.8, q); g.fillStyle = "rgba(120,146,190,.16)"; for (let s = 5; s < q; s += 5) g.fillRect(x, y + s, p, 1); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
});
const SKIN = {
  paint: () => std(0xffffff, { ...paintMaps(), metalness: 0.05, roughness: 0.8, envMapIntensity: 0.5 }),
  metal: () => std(0xffffff, { ...metalMaps(), metalness: 0.85, roughness: 0.5, envMapIntensity: 0.9 }),
  foil: () => std(0xffffff, { ...foilMaps(), metalness: 0.85, roughness: 0.42, envMapIntensity: 0.9 }),
};
const skin = (k) => Object.assign(SKIN[k](), { vertexColors: true, envMap: sky() }), TILE = { paint: 2, metal: 1, foil: 0.8 };
const cellSkin = () => std(0xffffff, { map: cellMap(), metalness: 0.4, roughness: 0.36, emissive: 0x06112e, emissiveIntensity: 0.6, envMap: sky(), envMapIntensity: 0.7 });

// ---- Building ----------------------------------------------------------------------------------------------------------
/** Texture coordinates in real metres, so panels and grain keep one scale on every part. */
function metres(g, T) {
  const q = g.parameters ?? {}, p = g.attributes.position, m = g.attributes.normal, uv = g.attributes.uv, y = g.type; let a = 0, b = 0;
  if (y === "CylinderGeometry") { a = 2 * PI * Math.max(q.radiusTop, q.radiusBottom); b = Math.hypot(q.height, q.radiusTop - q.radiusBottom); } else if (y === "TorusGeometry") { a = q.radius * q.arc; b = 2 * PI * q.tube; } else if (y === "TubeGeometry") { a = q.path.getLength(); b = 2 * PI * q.radius; }
  else if (y === "LatheGeometry" || y === "SphereGeometry") { g.computeBoundingBox(); const e = g.boundingBox; a = 2 * PI * e.max.x; b = 1.3 * (e.max.y - e.min.y); }
  if (a > T) a = Math.round(a / T) * T;
  for (let i = 0; i < p.count; i++) { const X = Math.abs(m.getX(i)), Y = Math.abs(m.getY(i)), Z = Math.abs(m.getZ(i)); if (a && !(y === "CylinderGeometry" && Y > 0.99)) uv.setXY(i, uv.getX(i) * a / T, uv.getY(i) * b / T); else if (Y > X && Y > Z) uv.setXY(i, p.getX(i) / T, p.getZ(i) / T); else if (X > Z) uv.setXY(i, p.getZ(i) / T, p.getY(i) / T); else uv.setXY(i, p.getX(i) / T, p.getY(i) / T); }
}
/** Gathers shapes by skin. dust is how high (m) and how strongly regolith clings to the lower parts. */
function builder(dust = 0, cling = 0.75) {
  const bins = {}, o = new THREE.Object3D(), soil = new THREE.Color(0x8d8a86), c = new THREE.Color(), r = rng(77), e = V();
  const add = (bin, color, g) => {
    metres(g, TILE[bin]); const n = g.attributes.position.count, du = r(), dv = r(), uv = g.attributes.uv, k = new Float32Array(n * 3); for (let i = 0; i < n; i++) uv.setXY(i, uv.getX(i) + du, uv.getY(i) + dv);
    o.updateMatrix(); g.applyMatrix4(o.matrix); const p = g.attributes.position;
    for (let i = 0; i < n; i++) { c.set(color); if (dust) c.lerp(soil, cling * smooth(dust, 0, p.getY(i)) * (0.55 + 0.6 * noise(p.getX(i) * 1.7 + 50, p.getY(i) * 1.7 + p.getZ(i) * 2.3 + 50, 8))); c.toArray(k, i * 3); }
    g.setAttribute("color", new THREE.BufferAttribute(k, 3)); if (!g.index) g.setIndex(Array.from({ length: n }, (_, i) => i)); g.morphAttributes = {}; (bins[bin] ??= []).push(g);
  };
  const b = {
    /** One shape, turned by rz, then ry, then rx, then moved. */
    put: (bin, color, g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { o.position.set(x, y, z); o.rotation.set(rx, ry, rz); add(bin, color, g); return b; },
    /** One shape at angle a round the y axis, its own +x pointing outward. */
    at: (bin, color, g, a, R, y, rz = 0) => b.put(bin, color, g, R * Math.cos(a), y, R * Math.sin(a), 0, -a, rz),
    rod: (bin, color, p, q, R = 0.03, n = 8) => { e.subVectors(q, p); const l = e.length(); o.position.copy(p).addScaledVector(e, 0.5); o.quaternion.setFromUnitVectors(UP, e.divideScalar(l)); add(bin, color, cyl(R, R, l, n)); return b; },
    pipe: (bin, color, pts, R = 0.02, seg = 24, n = 6) => { o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); add(bin, color, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, "centripetal"), seg, R, n)); return b; },
    /** Bolt heads round the y axis. Upright, or facing outward. */
    bolts: (color, n, R, y, s = 0.018, out = false, a0 = 0) => { for (let i = 0; i < n; i++) b.at("metal", color, cyl(s, s, s, 6), a0 + i * 2 * PI / n, R, y, out ? -PI / 2 : 0); return b; },
    done: () => Object.fromEntries(Object.entries(bins).map(([k, l]) => [k, mergeGeometries(l)])),
  };
  return b;
}
const make = (key, f, dust, cling) => once("geo:" + key, () => { const b = builder(dust, cling); f(b); return b.done(); });
const dress = (g, parts) => { for (const k in parts) g.add(M(parts[k], skin(k))); return g; };
const ringAt = (n, f, a0 = 0) => { for (let i = 0; i < n; i++) f(a0 + i * 2 * PI / n, i); }, polar = (a, R, y) => V(R * Math.cos(a), y, R * Math.sin(a));
/** Solar leaf w by h: cells in front, and frame, stiffeners and hinges that sample the texture's bare edge. One mesh; parameters.height marks it for shots. */
const leaf = (w, h, both) => once(`leaf${w},${h},${both}`, () => {
  const face = box(w, h, 0.03), uv = face.attributes.uv, list = [face], edge = (g, x, y, z = 0) => { g.translate(x, y, z); const q = g.attributes.uv; for (let i = 0; i < q.count; i++) q.setXY(i, 0.008, 0.004); list.push(g); };
  for (let i = 0; i < 24; i++) if (i > 19 && !both) uv.setXY(i, 0.264, 0.878); else if (i < 16) uv.setXY(i, 0.008, 0.004);
  for (const s of [-1, 1]) { edge(box(w, 0.06, 0.07), 0, s * (h / 2 - 0.02)); edge(box(0.035, h, 0.055), s * (w / 2 - 0.017), 0); for (const y of [-0.3, 0, 0.3]) edge(box(0.07, 0.16, 0.075), s * w / 2, y * h); } if (!both) for (const y of [-0.25, 0, 0.25]) edge(box(w, 0.04, 0.05), 0, y * h, -0.035);
  const g = mergeGeometries(list); g.parameters = { width: w, height: h }; return g;
});

let fadeTex;
/** Exhaust: bright at the nozzle, gone at the far end. For cones whose tip points away from the nozzle. */
function exhaust(color, opacity) {
  if (!fadeTex) { const c = document.createElement("canvas"); c.width = 4; c.height = 128; const g = c.getContext("2d"), r = g.createLinearGradient(0, 128, 0, 0); r.addColorStop(0, "#fff"); r.addColorStop(0.25, "#8a8a8a"); r.addColorStop(0.6, "#262626"); r.addColorStop(1, "#000"); g.fillStyle = r; g.fillRect(0, 0, 4, 128); fadeTex = new THREE.CanvasTexture(c); }
  return new THREE.MeshBasicMaterial({ color, map: fadeTex, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false, side: 2 });
}
/** Glowing liquid: bright where you look into it, deeper toward the edge, with slow marbling. */
function liquid(color, k) {
  const m = lit(color, k); m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vN,vE,vQ;").replace("#include <project_vertex>", "#include <project_vertex>\nvN=normalize(normalMatrix*normal);vE=-mvPosition.xyz;vQ=position;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vN,vE,vQ;").replace("#include <color_fragment>", "float f=max(dot(normalize(vN),normalize(vE)),0.);float w=sin(vQ.x*7.+3.*sin(vQ.y*3.1))*sin(vQ.y*5.+2.*sin(vQ.z*6.))*sin(vQ.z*6.+1.);diffuseColor.rgb*=mix(vec3(.05,.2,.5),vec3(.8,.96,1.05),smoothstep(.0,1.,f))*(1.+.12*w);");
  }; return m;
}

// ---- Props -------------------------------------------------------------------------------------------------------------
/** The grab ring that every load carries: an upright shackle in a bolted clevis. y is the ring's centre, base the plate it stands on. */
function grab(b, y, base) { b.put("metal", SILVER, hoop(0.24, 0.05, 48, 12), 0, y).put("metal", GUN, slab(0.34, 0.07, 0.3, 0.02), 0, base + 0.03).put("metal", STEEL, slab(0.17, y - base - 0.02, 0.16, 0.03), 0, (y + base) / 2 - 0.09).put("metal", GUN, cyl(0.05, 0.05, 0.24, 14), 0, y - 0.13, 0, PI / 2); for (const x of [-0.13, 0.13]) for (const z of [-0.11, 0.11]) b.put("metal", SILVER, cyl(0.02, 0.02, 0.03, 6), x, base + 0.075, z); }

/** The hero: one tonne of oxygen. userData.fill(0..1) raises the blue level. Stands upright, about 1.6 wide and 3 tall. */
export function tank() {
  const g = new THREE.Group();
  const glass = M(new THREE.CapsuleGeometry(0.7, 1.4, 12, 40), new THREE.MeshPhysicalMaterial({ color: 0xbfe6ff, roughness: 0.06, transparent: true, opacity: 0.22, depthWrite: false, envMap: sky(), envMapIntensity: 1.6 })); glass.castShadow = false;
  const core = new THREE.Mesh(new THREE.CapsuleGeometry(0.58, 1.4, 12, 32), liquid(PAL.oxygen, 1.5)), halo = glow(PAL.oxygen, 4.4, 0.28), lamp = new THREE.PointLight(PAL.oxygen, 4, 9, 1.8);
  g.add(glass, core, halo, lamp);
  dress(g, make("tank", (b) => {
    const D = PI / 4; // the four uprights stand on the diagonals
    for (const s of [-1, 1]) b.put("metal", SILVER, turn([[0.71, -0.075], [0.82, -0.075], [0.82, -0.05], [0.775, -0.05], [0.775, 0.05], [0.82, 0.05], [0.82, 0.075], [0.71, 0.075], [0.71, -0.075]], 64), 0, 0.95 * s).bolts(GUN, 28, 0.775, 0.95 * s, 0.016, true, 0.1);
    for (const y of [-0.42, 0.42]) b.put("metal", STEEL, turn([[0.703, -0.022], [0.722, -0.022], [0.722, 0.022], [0.703, 0.022]], 64), 0, y);
    ringAt(4, (a, i) => {
      b.at("metal", SILVER, cyl(0.042, 0.042, 2.8, 14), a, 0.8, 0).at("metal", GUN, cyl(0.075, 0.1, 0.05, 16), a, 0.8, -1.465).at("metal", STEEL, cyl(0.06, 0.06, 0.1, 14), a, 0.8, 1.4);
      for (const y of [-0.95, 0.95]) b.at("metal", STEEL, slab(0.12, 0.2, 0.17), a, 0.795, y); for (const y of [-0.42, 0.42]) b.at("metal", GUN, slab(0.1, 0.07, 0.11, 0.012), a, 0.77, y);
      b.rod("metal", SILVER, polar(a, 0.8, 1.38), polar(a, 0.34, 1.5), 0.034, 10).rod("metal", STEEL, polar(a, 0.8, -1.38), polar(a, 0.3, -1.4), 0.03, 8);
      for (const [y0, y1] of [[-0.84, 0.84], [0.84, -0.84]]) b.rod("metal", STEEL, polar(a + 0.12, 0.79, y0), polar(a + PI / 2 - 0.12, 0.79, y1), 0.009, 5);
    }, D);
    // Bottom: foil cup over the outlet. Top: valve head and grab ring.
    b.put("foil", FOIL, turn([[0.1, -1.44], [0.36, -1.4], [0.55, -1.24], [0.6, -1.12], [0.57, -1.12]], 40)).put("metal", GUN, cyl(0.3, 0.3, 0.06, 28), 0, -1.43);
    b.put("metal", STEEL, turn([[0.45, 1.36], [0.45, 1.41], [0.4, 1.41], [0.33, 1.56], [0.36, 1.56], [0.36, 1.61], [0, 1.61]], 40)).bolts(GUN, 16, 0.425, 1.415, 0.016).bolts(SILVER, 12, 0.32, 1.615, 0.014, false, 0.2);
    grab(b, 1.82, 1.6);
    // Plumbing and wiring down one upright, a coupling plate on the hose side, two wrapped boxes under the lower ring.
    const e = D + PI + 0.16; b.pipe("metal", SILVER, [polar(e, 0.4, 1.48), polar(e, 0.6, 1.5), polar(e, 0.82, 1.36), polar(e, 0.855, 1.05), polar(e, 0.855, 0.8), polar(e, 0.8, 0.5), polar(e, 0.8, -0.5), polar(e, 0.855, -0.8), polar(e, 0.855, -1.05), polar(e, 0.7, -1.3), polar(e, 0.36, -1.34)], 0.021, 60, 8);
    b.pipe("metal", DARK, [polar(e + 0.09, 0.42, 1.44), polar(e + 0.08, 0.82, 1.32), polar(e + 0.08, 0.85, 0.9), polar(e + 0.08, 0.79, 0.4), polar(e + 0.08, 0.79, -0.5), polar(e + 0.08, 0.85, -0.95), polar(e + 0.3, 0.72, -1.2)], 0.013, 50, 6); for (const y of [0.62, 0.15, -0.2, -0.62]) b.at("metal", GUN, slab(0.05, 0.05, 0.16, 0.01), e + 0.04, 0.8, y);
    b.put("paint", WHITE, slab(0.03, 0.96, 0.2, 0.012), -0.725, 0, 0.15, 0, 0.2).put("metal", STEEL, cyl(0.1, 0.12, 0.08, 20), -0.76, -0.2, 0.15, 0, 0.2, PI / 2).put("metal", DARK, cyl(0.055, 0.055, 0.1, 14), -0.78, -0.2, 0.15, 0, 0.2, PI / 2);
    for (let i = 0; i < 4; i++) b.put("paint", DARK, box(0.012, 0.022, [0.12, 0.07, 0.1, 0.05][i]), -0.739, 0.3 - i * 0.045, 0.15, 0, 0.2);
    for (const [a, s] of [[PI / 2, 1], [PI, 0.8], [-PI / 2 + 0.2, 0.9]]) b.at("foil", 0xd9dde2, slab(0.15, 0.24 * s, 0.34 * s, 0.03), a, 0.7, -1.17).at("metal", GUN, slab(0.03, 0.1, 0.12, 0.01), a, 0.785, -1.15);
  }));
  g.userData.fill = (f) => { const k = Math.max(0.02, f); core.scale.set(0.6 + 0.4 * Math.min(1, k * 4), k, 0.6 + 0.4 * Math.min(1, k * 4)); core.position.y = -1.28 * (1 - k); halo.material.opacity = k; lamp.intensity = 14 * k; };
  g.userData.fill(1); return g;
}
/** Orange cargo from Earth, same footprint as the tank: eight-sided canister with corner rails, doors and a grab ring. */
export function cargoPod() {
  return dress(new THREE.Group(), make("pod", (b) => {
    b.put("paint", PAL.cargo, facet(0.83, 0.83, 2.08), 0, 0.03).put("metal", GUN, facet(0.8, 0.6, 0.1), 0, -1.05);
    for (const y of [-0.96, -0.36, 0.36, 1.05]) b.put("metal", Math.abs(y) > 0.9 ? STEEL : DARK, facet(0.875, 0.875, Math.abs(y) > 0.9 ? 0.12 : 0.07), 0, y);
    ringAt(8, (a, i) => {
      b.at("metal", STEEL, slab(0.05, 2.0, 0.09, 0.015), a, 0.83, 0.04); for (const y of [-0.96, 1.05]) b.at("metal", GUN, cyl(0.022, 0.022, 0.03, 6), a, 0.875, y, -PI / 2);
      const c = a + PI / 8; if (i % 2 === 0) { b.at("paint", 0xf0792a, slab(0.03, 0.52, 0.42, 0.012), c, 0.775, 0).at("metal", STEEL, slab(0.04, 0.03, 0.2, 0.01), c, 0.8, -0.12); for (const z of [-1, 1]) b.at("metal", DARK, slab(0.04, 0.07, 0.03, 0.01), c + z * 0.24, 0.79, 0.16); }
      else for (let k = 0; k < 4; k++) b.at("paint", k % 2 ? 0xe9e6e0 : DARK, box(0.012, 0.055, 0.34), c, 0.77, 0.82 - k * 0.055);
      if (i % 4 === 1) for (let k = 0; k < 3; k++) b.at("paint", DARK, box(0.012, 0.03, [0.26, 0.16, 0.22][k]), c, 0.77, -0.62 - k * 0.06);
    });
    b.put("paint", DARK, facet(0.34, 0.8, 0.26), 0, 1.23).put("metal", STEEL, cyl(0.34, 0.36, 0.07, 28), 0, 1.38).bolts(SILVER, 10, 0.3, 1.42, 0.016); grab(b, 1.6, 1.38); ringAt(4, (a) => b.rod("metal", STEEL, polar(a, 0.82, 1.12), polar(a, 0.32, 1.4), 0.025), PI / 4);
  }));
}
/** Four-legged lander, feet at y = 0, about 7 tall. userData.engine(0..1) lights the plume. Legs and feet are separate meshes that s02 flexes. */
export function lander() {
  const g = new THREE.Group(), D = PI / 4;
  dress(g, make("lander", (b) => {
    // Descent stage: foil sides between metal corner posts, tanks bulging at the bottom.
    b.put("foil", GOLD, facet(1.88, 2.04, 1.72), 0, 3).put("paint", DARK, facet(1.95, 1.95, 0.1), 0, 3.92).put("metal", GUN, facet(2.1, 2.0, 0.12), 0, 2.09);
    ringAt(8, (a, i) => {
      b.rod("metal", STEEL, polar(a, 2.06, 2.1), polar(a, 1.9, 3.92), 0.04, 6); const c = a + PI / 8;
      if (i % 2) b.at("foil", 0xcfd3d8, slab(0.1, 0.95, 0.95, 0.04), c, 1.83, 3.05, 0.08).at("metal", STEEL, slab(0.03, 0.06, 0.5, 0.01), c, 1.88, 3.4);
      else { b.at("paint", WHITE, slab(0.07, 0.8, 1, 0.02), c, 1.83, 3.2, 0.08); for (let k = 0; k < 5; k++) b.at("metal", STEEL, box(0.05, 0.03, 0.86), c, 1.87, 2.94 + k * 0.13); }
    });
    ringAt(4, (a) => b.at("metal", STEEL, ball(0.46, 20), a, 1.12, 2.02).at("metal", GUN, cyl(0.47, 0.47, 0.05, 20), a, 1.12, 2.02), 0);
    b.put("metal", GUN, turn([[0.95, 1.0], [0.97, 1.0], [0.9, 1.12], [0.72, 1.5], [0.48, 1.86], [0.33, 2.1], [0.3, 2.1], [0.45, 1.84], [0.69, 1.49], [0.88, 1.1], [0.95, 1.0]], 40)); for (const [y, R] of [[1.2, 0.87], [1.4, 0.775], [1.62, 0.64]]) b.put("metal", STEEL, hoop(R, 0.014, 36, 5), 0, y, 0, PI / 2);
    ringAt(4, (a) => b.rod("metal", STEEL, polar(a, 0.95, 2.1), polar(a, 0.52, 1.78), 0.035, 6), 0);
    // Upper stage: faceted white cabin, dark windows, hatch and rails.
    b.put("paint", WHITE, facet(1.5, 1.78, 1.55), 0, 4.76).put("metal", STEEL, facet(1.54, 1.54, 0.07), 0, 5.54).put("paint", WHITE, facet(0.72, 1.44, 0.62), 0, 5.87).put("metal", STEEL, cyl(0.62, 0.7, 0.18, 32), 0, 6.24).put("metal", GUN, cyl(0.5, 0.5, 0.1, 28), 0, 6.34).bolts(SILVER, 14, 0.56, 6.335, 0.022);
    b.put("foil", GOLD, facet(1.84, 1.9, 0.2), 0, 4.06); const F = PI / 8; // panels face the odd eighths
    for (const c of [F, F + PI / 2]) for (const s of [-1, 1]) b.at("metal", GUN, slab(0.05, 0.46, 0.42, 0.03), c + s * 0.17, 1.52 + 0.01, 4.98, 0.18).at("metal", 0x0b0f16, slab(0.05, 0.36, 0.32, 0.03), c + s * 0.17, 1.535, 4.98, 0.18);
    b.at("paint", GREY, slab(0.06, 1, 0.8, 0.03), F + PI / 4, 1.55, 4.66, 0.18).at("metal", STEEL, cyl(0.07, 0.07, 0.05, 12), F + PI / 4, 1.6, 4.66, -PI / 2 + 0.18);
    ringAt(4, (a) => { const P = polar(a, 1.72, 5.12); b.rod("metal", STEEL, polar(a, 1.45, 5.0), P, 0.05).at("paint", WHITE, slab(0.24, 0.24, 0.24, 0.04), a, 1.74, 5.12); for (const [x, y, z] of [[0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const p = polar(a, 1.76, 5.12 + 0.17 * y), r = V(-Math.sin(a), 0, Math.cos(a)).multiplyScalar(0.17 * z); b.put("metal", GUN, cyl(0.035, 0.075, 0.13, 14, true), p.x + r.x, p.y, p.z + r.z, y ? 0 : z * -PI / 2 , 0, 0); if (y) b.put("metal", DARK, cyl(0.05, 0.05, 0.02, 10), p.x, p.y, p.z); } }, D);
    ringAt(4, (a) => b.rod("metal", SILVER, polar(a, 1.5, 5.62), polar(a, 1.2, 5.98), 0.02, 6), 0); b.put("metal", SILVER, new THREE.SphereGeometry(0.42, 24, 8, 0, 2 * PI, 0, 0.9), 0.95, 6.32, -0.6, 2.6, 0, 0.4).rod("metal", STEEL, V(0.85, 5.8, -0.5), V(0.95, 6.5, -0.6), 0.03).rod("metal", STEEL, V(-0.9, 5.7, 0.5), V(-1, 6.9, 0.55), 0.012, 5);
    b.pipe("metal", SILVER, [polar(0.2, 1.7, 4.2), polar(0.2, 1.95, 3.9), polar(0.2, 2.02, 3), polar(0.25, 2.1, 2.2), polar(0.4, 1.4, 1.95)], 0.03, 24).pipe("metal", DARK, [polar(2.6, 1.7, 4.4), polar(2.6, 1.96, 3.9), polar(2.55, 2.0, 3), polar(2.5, 2.1, 2.2)], 0.025, 20);
  }, 2.6, 0.3));
  const legs = once("geo:legs", () => Array.from({ length: 4 }, (_, i) => {
    const a = i * PI / 2 + D, top = polar(a, 1.9, 3.5), foot = polar(a, 3.7, 0.12), d = V().subVectors(top, foot), len = d.length(), mid = V().addVectors(top, foot).multiplyScalar(0.5), q = new THREE.Quaternion().setFromUnitVectors(UP, d.normalize()), P = (u, o = 0) => foot.clone().addScaledVector(d, len * u).add(V(0, o, 0));
    const b = builder(1.8, 0.6); b.rod("metal", SILVER, P(0), P(0.5), 0.065, 14).rod("metal", STEEL, P(0.42), P(1), 0.1, 14).rod("metal", GUN, P(0.4), P(0.44), 0.125, 14).rod("metal", GUN, P(0.7), P(0.73), 0.12, 14).put("metal", STEEL, ball(0.13, 14), foot.x, 0.17, foot.z);
    for (const s of [-1, 1]) b.rod("metal", STEEL, P(0.44), polar(a + s * D * 0.8, 1.95, 2.18), 0.05, 10).rod("metal", STEEL, P(0.72), polar(a + s * D * 0.6, 1.9, 3.7), 0.03, 8); b.pipe("metal", DARK, [P(0.98, 0.12), P(0.7, 0.17), P(0.45, 0.16), P(0.3, 0.09)], 0.018, 14, 5);
    if (i === 0) for (const s of [-1, 1]) { const o = V(-Math.sin(a), 0, Math.cos(a)).multiplyScalar(0.2 * s); b.rod("metal", SILVER, P(0.14, 0.24).add(o), P(1, 0.24).add(o), 0.02, 6); if (s > 0) for (let k = 0; k < 11; k++) b.rod("metal", SILVER, P(0.16 + k * 0.08, 0.24).add(o), P(0.16 + k * 0.08, 0.24).sub(o), 0.016, 5); }
    const geo = b.done().metal.applyMatrix4(new THREE.Matrix4().compose(mid, q, V(1, 1, 1)).invert()); geo.parameters = { radiusTop: 0.09, height: len }; return { geo, mid, q };
  }));
  const pad = make("pad", (b) => b.put("metal", STEEL, turn([[0, -0.07], [0.42, -0.07], [0.55, 0], [0.56, 0.05], [0.53, 0.05], [0.4, -0.02], [0.14, 0.0], [0.1, 0.07], [0, 0.07]], 32)), 0.4, 0.9).metal; pad.parameters = { height: 0.14 };
  const m = skin("metal"); for (const l of legs) { const o = M(l.geo, m); o.position.copy(l.mid); o.quaternion.copy(l.q); g.add(o); } ringAt(4, (a) => g.add(M(pad, m, 3.7 * Math.cos(a), 0.07, 3.7 * Math.sin(a))), D);
  const pl = new THREE.Mesh(new THREE.ConeGeometry(0.8, 6, 24, 1, true), exhaust(0x9cc8ff, 0.7)); pl.position.y = -1.8; pl.rotation.x = PI; const h = glow(0xbfdcff, 5); h.position.y = 0.9; g.add(pl, h);
  g.userData.engine = (k) => { pl.visible = h.visible = k > 0.01; pl.scale.set(1, Math.max(0.01, k), 1); pl.position.y = 1.2 - 3 * k; h.material.opacity = k; }; g.userData.engine(0); return g;
}
/** One tracking solar panel, base at y = 0. userData.open(0..1) unfolds it. */
export function panel(w = 7, h = 3.4) {
  const g = new THREE.Group(), arm = new THREE.Group(), cell = cellSkin(), leaves = [];
  dress(g, make("mast", (b) => { b.put("metal", STEEL, cyl(0.09, 0.13, 2.4, 16), 0, 1.3).put("metal", GUN, cyl(0.7, 0.8, 0.12, 32), 0, 0.06).bolts(SILVER, 8, 0.6, 0.13, 0.035).put("metal", GUN, cyl(0.17, 0.17, 0.3, 20), 0, 2.45).put("metal", SILVER, cyl(0.13, 0.13, 0.5, 20), 0, 2.68, -0.1, 0, 0, PI / 2); ringAt(3, (a) => b.rod("metal", STEEL, polar(a, 0.6, 0.1), polar(a, 0.1, 1.1), 0.03)); b.put("paint", WHITE, slab(0.3, 0.45, 0.2, 0.03), 0, 1.5, -0.2).pipe("metal", DARK, [V(0.05, 1.3, -0.2), V(0.16, 0.8, -0.16), V(0.2, 0.25, -0.25), V(0.5, 0.14, -0.6)], 0.02, 16); }, 1.2));
  arm.position.y = 2.7; g.add(arm); for (let i = 0; i < 6; i++) { const p = new THREE.Group(); p.add(M(leaf(w / 6 - 0.02, h, false), cell)); arm.add(p); leaves.push(p); }
  g.userData.arm = arm; g.userData.open = (k) => leaves.forEach((p, i) => { p.position.x = (i - 2.5) * (w / 6) * lerp(0.1, 1, k); p.rotation.y = (i % 2 ? 1 : -1) * (1 - k) * 1.45; }); g.userData.open(1); arm.rotation.x = -0.5; return g;
}
/** Oxygen plant: a turning kiln on rollers, fed by a hopper, with a process cabin and two cold columns. userData.run(t) turns the drum, userData.glow(0..1). */
export function plant() {
  const g = new THREE.Group(), spin = new THREE.Group();
  dress(g, make("plant", (b) => {
    // Skid
    b.put("metal", GUN, box(9, 0.12, 4.4), 0, 0.24); for (const z of [-2.1, -0.7, 0.7, 2.1]) b.put("metal", STEEL, box(9.1, 0.3, 0.12), 0, 0.15, z); for (let x = -4.4; x < 4.6; x += 1.1) b.put("metal", STEEL, box(0.1, 0.26, 4.3), x, 0.14);
    // Rollers under the two riding rings, and the drive
    for (const s of [-1, 1]) { const x = -s * 1.8, y = 2.4 + s * 0.215; for (const z of [-1, 1]) { b.put("metal", STEEL, cyl(0.28, 0.28, 0.42, 24), x, y - 1.63, z * 1.06, 0, 0, PI / 2 - 0.12).put("metal", DARK, cyl(0.08, 0.08, 0.75, 12), x, y - 1.63, z * 1.06, 0, 0, PI / 2 - 0.12); for (const e of [-0.33, 0.33]) b.put("paint", GREY, slab(0.16, y - 1.45, 0.5, 0.03), x + e, 0.3 + (y - 1.45) / 2 - 0.05, z * 1.06); } b.put("metal", GUN, box(1, 0.1, 2.9), x, 0.35); }
    b.put("paint", WHITE, slab(1.0, 0.6, 0.6, 0.05), 0.75, 0.75, 1.75).put("metal", GUN, cyl(0.24, 0.24, 0.7, 20), 0.0, 0.75, 1.75, 0, 0, PI / 2).put("metal", STEEL, cyl(0.2, 0.2, 0.24, 14), 0, 1.35, 1.52, 0, 0, PI / 2 - 0.12); for (let i = 0; i < 6; i++) b.put("metal", GUN, box(0.04, 0.5, 0.64), 0.45 + i * 0.12, 0.78, 1.75);
    // Hopper on legs, chute into the drum
    b.put("metal", STEEL, facet(1.5, 0.45, 1.8, 6), -3.6, 4.6).put("metal", GUN, facet(1.56, 1.56, 0.12, 6), -3.6, 5.48).put("metal", STEEL, facet(1.02, 0.98, 0.08, 6), -3.6, 4.62).put("metal", GUN, cyl(0.45, 0.45, 0.16, 24), -3.6, 3.68).rod("metal", STEEL, V(-3.6, 3.75, 0), V(-3.15, 2.75, 0), 0.3, 18);
    for (const x of [-4.4, -2.8]) for (const z of [-1, 1]) { b.rod("metal", GREY, V(x, 0.3, z * 1.75), V(x, 4.75, z * 1.05), 0.07, 10); } for (const z of [-1, 1]) b.rod("metal", GREY, V(-4.4, 0.4, z * 1.74), V(-2.8, 3.1, z * 1.32), 0.035, 6).rod("metal", GREY, V(-4.4, 3.1, z * 1.32), V(-2.8, 3.1, z * 1.32), 0.045, 6); b.rod("metal", GREY, V(-4.4, 3.1, -1.32), V(-4.4, 3.1, 1.32), 0.045, 6);
    // Process cabin
    b.put("paint", WHITE, box(1.7, 3.2, 2.6, 6), 4.1, 1.9); for (const x of [3.26, 4.94]) for (const z of [-1.29, 1.29]) b.put("metal", STEEL, slab(0.1, 3.26, 0.1, 0.02), x, 1.9, z); b.put("metal", STEEL, slab(1.86, 0.1, 2.76, 0.03), 4.1, 3.54);
    b.put("paint", GREY, slab(0.8, 1.9, 0.05, 0.03), 4.1, 1.35, 1.32).put("metal", STEEL, slab(0.05, 0.3, 0.06, 0.015), 4.38, 1.35, 1.36); for (let i = 0; i < 6; i++) b.put("metal", GUN, box(0.6, 0.05, 0.05), 4.1, 2.65 + i * 0.09, 1.31, 0.5); for (let i = 0; i < 4; i++) b.put("paint", i % 2 ? WHITE : DARK, box(0.8, 0.05, 0.03), 4.1, 0.46 + i * 0.05, 1.355);
    for (const z of [-0.75, 0.75]) b.put("metal", GUN, box(0.05, 0.62, 0.06), 5.0, 2.4, z); b.put("metal", GUN, box(0.06, 0.06, 1.7), 5.0, 2.7, 0).put("metal", GUN, box(0.06, 0.06, 1.7), 5.0, 2.1, 0); for (const z of [-0.27, 0.27]) b.put("metal", GUN, box(0.05, 0.6, 0.04), 5.01, 2.4, z);
    for (const [x, z] of [[3.3, 1.25], [4.9, 1.25], [4.9, -1.2], [3.3, -1.2]]) b.rod("metal", STEEL, V(x, 3.55, z), V(x, 4.15, z), 0.022, 6); for (const y of [3.85, 4.15]) b.rod("metal", STEEL, V(3.3, y, 1.25), V(4.9, y, 1.25), 0.02, 6).rod("metal", STEEL, V(4.9, y, 1.25), V(4.9, y, -1.2), 0.02, 6).rod("metal", STEEL, V(3.3, y, 1.25), V(3.3, y, -1.2), 0.02, 6);
    b.put("paint", GREY, slab(0.8, 0.4, 0.9, 0.05), 4.2, 3.78, 0.2).put("metal", GUN, cyl(0.28, 0.28, 0.06, 24), 4.2, 4.0, 0.2);
    // Cold columns
    for (const x of [3.8, 4.8]) { b.put("paint", WHITE, cyl(0.34, 0.34, 4.8, 28, true, 6), x, 3.2, -1.6).put("metal", STEEL, new THREE.SphereGeometry(0.34, 24, 8, 0, 2 * PI, 0, PI / 2), x, 5.6, -1.6).put("metal", STEEL, cyl(0.08, 0.08, 0.3, 12), x, 6, -1.6); for (const y of [0.9, 2.1, 3.3, 4.5, 5.55]) b.put("metal", STEEL, cyl(0.375, 0.375, 0.07, 28), x, y, -1.6); }
    b.pipe("metal", SILVER, [V(3.8, 6.1, -1.6), V(3.85, 6.3, -1.6), V(4.3, 6.35, -1.6), V(4.75, 6.3, -1.6), V(4.8, 6.1, -1.6)], 0.06, 20, 8).pipe("metal", SILVER, [V(3.8, 5, -1.3), V(3.75, 4.9, -0.8), V(3.7, 4.4, -0.6), V(3.7, 3.5, -0.6)], 0.06, 18, 8).pipe("metal", STEEL, [V(3.2, 3.1, -0.3), V(3.05, 3.2, -0.3), V(2.95, 3.0, -0.3), V(2.9, 2.6, -0.2)], 0.14, 12, 10);
    // Pipe run along the front to the hose valve
    for (const [y, z, r, c] of [[0.5, 2.0, 0.07, SILVER], [0.5, 1.8, 0.05, STEEL], [0.68, 2.0, 0.045, GREY]]) b.pipe("metal", c, [V(-2.6, y + 0.5, z - 0.3), V(-2.4, y, z), V(-1, y, z), V(1, y, z), V(3, y, z), V(3.6, y, z - 0.1), V(3.7, y + 0.3, 1.3)], r, 30, 8); for (const x of [-1.9, -0.5, 1.7, 3]) b.put("metal", GUN, slab(0.08, 0.5, 0.42, 0.02), x, 0.5, 1.95);
    b.put("metal", STEEL, cyl(0.2, 0.2, 0.3, 20), 2.6, 0.9, 2.05, PI / 2).put("metal", GUN, cyl(0.27, 0.27, 0.06, 20), 2.6, 0.9, 2.18, PI / 2).rod("metal", STEEL, V(2.6, 0.5, 2.0), V(2.6, 1.3, 2.0), 0.08, 12).put("metal", GUN, hoop(0.16, 0.022, 20, 6), 2.6, 1.32, 2.0, PI / 2);
  }, 1.7));
  const drum = dress(new THREE.Group(), make("drum", (b) => {
    b.put("metal", SILVER, cyl(1.5, 1.5, 5.6, 56, true, 4)); for (const s of [-1, 1]) { b.put("metal", STEEL, turn([[1.5, -0.2], [1.66, -0.2], [1.66, 0.2], [1.5, 0.2]], 56), 0, s * 1.8).put("metal", GUN, turn(s > 0 ? [[1.54, 0], [1.54, 0.08], [1.1, 0.2], [0.6, 0.2], [0.6, 0.05]] : [[0, -0.2], [1.1, -0.2], [1.54, -0.08], [1.54, 0]], 56), 0, s * 2.8); }
    for (const y of [-2.3, -1.2, 1.2, 2.3]) b.put("metal", STEEL, turn([[1.5, -0.05], [1.53, -0.05], [1.53, 0.05], [1.5, 0.05]], 56), 0, y).bolts(GUN, 24, 1.53, y, 0.03, true);
    b.put("metal", GUN, turn([[1.5, -0.14], [1.6, -0.14], [1.6, 0.14], [1.5, 0.14]], 56)); ringAt(48, (a) => b.at("metal", GUN, box(0.1, 0.24, 0.1), a, 1.63, 0));
    ringAt(8, (a, i) => { for (const y of [-0.7, 0.7]) b.at("metal", i ? DARK : 0xe9e6e0, slab(0.1, 0.92, 0.13, 0.02), a, 1.52, y); for (const y of [-2.6, 2.6]) b.at("metal", DARK, slab(0.07, 0.3, 0.12, 0.02), a, 1.52, y); });
  }));
  drum.position.y = 2.4; drum.rotation.order = "ZYX"; drum.rotation.z = PI / 2 - 0.12; spin.add(drum); g.add(spin);
  const win = M(box(0.06, 0.5, 1.6), lit(PAL.power, 1.6), 4.98, 2.4, 0), hot = glow(PAL.fire, 4, 0.8); hot.position.set(-3.1, 2.8, 0); g.add(win, hot);
  g.userData = { run: (t) => { drum.rotation.y = t * 0.9; }, glow: (k) => { hot.material.opacity = k; } }; return g;
}
/** Slow electric tug, flies toward +y. userData.fold(1) tucks the wings away, userData.thrust(0..1) lights the engines. */
export function tug() {
  const g = new THREE.Group(), cell = Object.assign(cellSkin(), { side: 2 }), wings = [], E = [[-.4, -.4], [.4, -.4], [-.4, .4], [.4, .4]];
  dress(g, make("tug", (b) => {
    b.put("paint", WHITE, slab(1.42, 2.5, 1.42, 0.04)); for (const x of [-1, 1]) for (const z of [-1, 1]) b.put("metal", STEEL, slab(0.11, 2.62, 0.11, 0.02), x * 0.7, 0, z * 0.7); for (const y of [-1.27, 0.1, 1.27]) for (const s of [-1, 1]) b.put("metal", STEEL, slab(1.5, 0.09, 0.09, 0.015), 0, y, s * 0.7).put("metal", STEEL, slab(0.09, 0.09, 1.5, 0.015), s * 0.7, y);
    for (const s of [-1, 1]) {
      // Radiator below, wrapped equipment bay above, on the two wide faces
      b.put("paint", WHITE, slab(1.12, 1.1, 0.05, 0.015), 0, -0.6, s * 0.755); for (let i = 0; i < 9; i++) b.put("metal", SILVER, box(0.03, 1.04, 0.05), -0.48 + i * 0.12, -0.6, s * 0.79);
      b.put("foil", GOLD, slab(1.14, 0.98, 0.08, 0.03), 0, 0.68, s * 0.74); b.put("foil", 0xd6dade, slab(0.42, 0.36, 0.2, 0.04), s * -0.25, 0.8, s * 0.83).put("metal", GUN, cyl(0.1, 0.12, 0.16, 18), s * 0.3, 0.92, s * 0.84, PI / 2).put("metal", 0x0b0f16, cyl(0.08, 0.08, 0.17, 18), s * 0.3, 0.92, s * 0.845, PI / 2).put("paint", DARK, slab(0.3, 0.12, 0.08, 0.02), s * 0.28, 0.5, s * 0.8);
      // Wing drives
      b.put("metal", GUN, cyl(0.26, 0.3, 0.12, 24), s * 0.76, 0, 0, 0, 0, PI / 2).put("metal", SILVER, cyl(0.16, 0.16, 0.2, 20), s * 0.88, 0, 0, 0, 0, PI / 2).put("metal", STEEL, slab(0.1, 3.0, 0.1, 0.02), s * 1.0, 0).put("foil", GOLD, slab(0.05, 0.8, 1.1, 0.02), s * 0.72, 0.68).put("foil", GOLD, slab(0.05, 0.8, 1.1, 0.02), s * 0.72, -0.72);
      for (const e of [-1, 1]) { b.rod("metal", STEEL, V(s * 0.76, 0, e * 0.24), V(s * 1.0, e * 1.1, 0), 0.02, 6); b.put("paint", DARK, slab(0.15, 0.17, 0.15, 0.03), s * 0.72, 1.3, e * 0.72); b.put("metal", STEEL, cyl(0.03, 0.06, 0.11, 12, true), s * 0.72, 1.3, e * 0.85, e * -PI / 2).put("metal", STEEL, cyl(0.03, 0.06, 0.11, 12, true), s * 0.72, 1.43, e * 0.72, PI); }
    }
    // Docking collar, matching the load's ring
    b.put("metal", STEEL, turn([[0.82, 1.29], [0.82, 1.35], [0.6, 1.76], [0.66, 1.76], [0.66, 1.84], [0.46, 1.84], [0.46, 1.6]], 40)).put("metal", SILVER, hoop(0.55, 0.06, 40, 10), 0, 1.86, 0, PI / 2).bolts(GUN, 20, 0.6, 1.845, 0.016); ringAt(4, (a) => b.at("metal", GUN, slab(0.2, 0.14, 0.16, 0.02), a, 0.64, 1.72).at("metal", SILVER, slab(0.06, 0.2, 0.12, 0.015), a, 0.7, 1.84, 0.25), PI / 4); b.put("metal", DARK, cyl(0.45, 0.45, 0.04, 28), 0, 1.62);
    b.rod("metal", STEEL, V(0.5, 1.3, 0.72), V(0.62, 1.75, 0.95), 0.02, 6).put("metal", SILVER, new THREE.SphereGeometry(0.3, 20, 6, 0, 2 * PI, 0, 0.85), 0.62, 1.56, 1.02, -2.2).rod("metal", STEEL, V(-0.6, 1.3, -0.7), V(-0.75, 2.1, -0.9), 0.01, 5);
    // Engine deck: four ion engines on gimbals
    b.put("metal", GUN, slab(1.62, 0.2, 1.62, 0.04), 0, -1.4).bolts(SILVER, 12, 0.72, -1.3, 0.02); for (const [x, z] of E) { b.put("metal", STEEL, turn([[0.18, -0.02], [0.29, -0.02], [0.29, 0.03], [0.26, 0.03], [0.25, 0.22], [0.16, 0.32], [0, 0.32]], 28), x, -1.8, z).put("metal", GUN, turn([[0.225, -0.025], [0.25, -0.025], [0.25, 0.0], [0.225, 0.0], [0.225, -0.025]], 28), x, -1.8, z).put("metal", DARK, cyl(0.03, 0.04, 0.2, 8), x * 1.75, -1.72, z * 1.1); ringAt(6, (a) => b.put("metal", DARK, slab(0.03, 0.18, 0.05, 0.008), x + 0.265 * Math.cos(a), -1.68, z + 0.265 * Math.sin(a), 0, -a)); }
    b.pipe("metal", SILVER, [V(0, -1.55, 0), V(0.15, -1.62, 0.15), V(0.32, -1.52, 0.32)], 0.025, 10).pipe("metal", SILVER, [V(0, -1.55, 0), V(-0.15, -1.62, -0.15), V(-0.32, -1.52, -0.32)], 0.025, 10);
  }));
  const each = (key, f) => once("geo:tug" + key, () => mergeGeometries(E.map(([x, z]) => f().translate(x, 0, z)))), c = new THREE.Mesh(each("fire", () => new THREE.ConeGeometry(0.34, 4.5, 18, 1, true).rotateX(PI).translate(0, -4, 0)), exhaust(0x5db7ff, 0.6)), fire = [c];
  g.add(c, new THREE.Mesh(each("grid", () => new THREE.CircleGeometry(0.22, 24).rotateX(PI / 2).translate(0, -1.81, 0)), lit(PAL.oxygen, 2))); for (const [x, z] of E) { const h = glow(0x7cc7ff, 1.8); h.position.set(x, -1.9, z); g.add(h); fire.push(h); }
  for (const s of [-1, 1]) { const root = new THREE.Group(); root.position.x = s * 0.8; g.add(root); let at = root; const set = []; for (let i = 0; i < 6; i++) { const j = new THREE.Group(); j.position.x = i ? s * 1.9 : s * 0.25; at.add(j); j.add(M(leaf(1.88, 3.4, true), cell, s * 0.95)); set.push(j); at = j; } wings.push([s, set]); }
  g.userData = { fold: (k) => { for (const [s, set] of wings) set.forEach((j, i) => { j.rotation.y = i ? (i % 2 ? 1 : -1) * Math.PI * 0.985 * k : s * Math.PI / 2 * k; }); }, thrust: (k) => fire.forEach((f) => { f.visible = k > 0.01; f.material.opacity = f.isSprite ? k : 0.6 * k; }) }; g.userData.fold(0); g.userData.thrust(0); return g;
}
/** Aerobraking shuttle. The heat shield faces -y; the open bay on the +y side holds a tank at bay position (-1.1,1.6,0) and a folded tug at (1.2,1.6,0). userData.heat(0..1). */
export function shuttle() {
  const g = new THREE.Group();
  const shield = once("geo:shield", () => {
    const p = []; for (let i = 0; i <= 24; i++) { const a = i / 24; p.push(new THREE.Vector2(4.6 * a, 0.95 * a * a - 0.95)); } const rim = p.length; p.push(p.at(-1).clone(), new THREE.Vector2(4.68, 0.06), new THREE.Vector2(4.7, 0.2), new THREE.Vector2(4.7, 0.2), new THREE.Vector2(4.4, 0.35), new THREE.Vector2(4.4, 0.35), new THREE.Vector2(0, 0.1));
    const s = new THREE.LatheGeometry(p, 72), a = s.attributes.position, uv = s.attributes.uv, k = new Float32Array(a.count * 3);
    for (let i = 0; i < a.count; i++) { const x = a.getX(i), z = a.getZ(i), R = Math.hypot(x, z) / 4.7, th = Math.atan2(z, x), n = noise(Math.cos(th) * 6 + 20, Math.sin(th) * 6 + 20, 4), v = 0.2 * lerp(1.1, 0.35, smooth(0.55 + 0.3 * n, 1, R)); if (i % p.length < rim || i % p.length === p.length - 1) uv.setXY(i, x / 1.818, z / 1.818); else uv.setXY(i, uv.getX(i) * 16, (R * 4.7 + a.getY(i) * 0.6) / 1.4 + 0.18); k[i * 3] = v * 1.08; k[i * 3 + 1] = v * 0.98; k[i * 3 + 2] = v * 0.92; }
    s.setAttribute("color", new THREE.BufferAttribute(k, 3)); return s;
  });
  const sh = M(shield, std(0xffffff, { ...tileMaps(), vertexColors: true, roughness: 0.82, metalness: 0.05, emissive: PAL.fire, emissiveIntensity: 0, side: 2, envMap: sky(), envMapIntensity: 0.4 })); g.add(sh);
  dress(g, make("shuttle", (b) => {
    // Shoulder, blanketed between ribs, then the deck
    b.put("paint", WHITE, cyl(3.34, 4.06, 0.46, 72, true), 0, 0.5).put("metal", STEEL, turn([[4.02, 0.24], [4.2, 0.24], [4.2, 0.32], [4.04, 0.32]], 72)).put("metal", STEEL, turn([[3.36, 0.7], [3.42, 0.7], [3.42, 0.9], [3.2, 0.9], [3.2, 0.84]], 72)).put("paint", 0x6b727c, cyl(3.3, 3.3, 0.1, 64), 0, 0.8);
    ringAt(24, (a) => b.at("metal", GREY, slab(0.8, 0.06, 0.07, 0.015), a, 3.7, 0.515, -0.57)); ringAt(6, (a) => b.at("foil", FOIL, slab(0.7, 0.05, 0.86, 0.02), a, 3.72, 0.51, -0.57), PI / 24 * 5); b.bolts(GUN, 36, 3.31, 0.91, 0.03);
    // Deck: beams, load rings, tie-downs, boxes round the edge
    ringAt(6, (a) => b.at("metal", STEEL, slab(2.0, 0.07, 0.14, 0.02), a, 2.2, 0.87), PI / 6); b.put("metal", STEEL, turn([[1.95, 0.84], [2.05, 0.84], [2.05, 0.9], [1.95, 0.9], [1.95, 0.84]], 56)); ringAt(12, (a) => b.at("metal", DARK, cyl(0.07, 0.09, 0.05, 12), a, 2.62, 0.87), PI / 12);
    ringAt(6, (a, i) => { const c = a + 0.28, h = [0.34, 0.24, 0.42, 0.3, 0.26, 0.36][i]; b.at(i % 2 ? "foil" : "paint", i % 2 ? FOIL : WHITE, slab(0.42, h, 0.72, 0.04), c, 2.94, 0.86 + h / 2).at("metal", GUN, slab(0.3, 0.03, 0.4, 0.01), c, 2.94, 0.88 + h); b.at("metal", SILVER, ball(0.21, 18), a - 0.26, 2.95, 1.08).at("metal", GUN, cyl(0.225, 0.225, 0.04, 18), a - 0.26, 2.95, 1.06); });
    b.pipe("metal", SILVER, Array.from({ length: 15 }, (_, i) => polar(0.5 + i * 0.16, 2.74, 0.9)), 0.03, 50).pipe("metal", DARK, Array.from({ length: 15 }, (_, i) => polar(3.6 + i * 0.16, 2.74, 0.9)), 0.025, 50);
    // Thruster blocks on the shoulder, blowing up and out
    ringAt(4, (_, i) => { const a = [30, 150, 210, 330][i] * PI / 180; b.at("paint", WHITE, slab(0.5, 0.42, 0.7, 0.06), a, 3.86, 0.68); for (const s of [-1, 1]) b.at("metal", GUN, turn([[0.05, 0], [0.12, 0.2], [0.1, 0.2], [0.03, 0]], 18), a + s * 0.045, 3.84, 0.88).at("metal", GUN, turn([[0.05, 0], [0.12, 0.2], [0.1, 0.2], [0.03, 0]], 18), a + s * 0.045, 4.1, 0.7, -PI / 2); });
    // Cage: six legs, braces and a boxed ring
    ringAt(6, (a) => { const p = polar(a, 3.1, 0.85), q = polar(a, 2.5, 4.15); b.rod("metal", SILVER, p, q, 0.085, 14).at("metal", GUN, slab(0.42, 0.12, 0.36, 0.03), a, 3.08, 0.92).at("metal", GUN, slab(0.24, 0.3, 0.42, 0.03), a, 2.52, 4.08).rod("metal", GUN, p.clone().lerp(q, 0.47), p.clone().lerp(q, 0.51), 0.115, 14); b.rod("metal", STEEL, p, polar(a + PI / 3, 2.52, 4.05), 0.022, 6).rod("metal", STEEL, polar(a + PI / 3, 3.08, 0.95), polar(a, 2.52, 4.05), 0.022, 6); });
    b.put("metal", SILVER, turn([[2.39, -0.1], [2.61, -0.1], [2.61, 0.1], [2.39, 0.1], [2.39, -0.1]], 72), 0, 4.2).bolts(GUN, 36, 2.61, 4.2, 0.022, true); ringAt(3, (a) => b.at("paint", WHITE, slab(0.2, 0.16, 0.5, 0.03), a, 2.5, 4.36).at("metal", 0x0b0f16, cyl(0.05, 0.05, 0.04, 12), a, 2.61, 4.36, -PI / 2), PI / 6);
    const w = polar(0.05, 3.1, 0.9), v = polar(0.05, 2.62, 4.1); b.pipe("metal", DARK, [w, w.clone().lerp(v, 0.3).add(V(0.05, 0, 0.03)), w.clone().lerp(v, 0.7).add(V(0.05, 0, 0.03)), v], 0.022, 20);
  }));
  g.userData = { heat: (k) => { sh.material.emissiveIntensity = 3.2 * k; } }; return g;
}
/** Grapple at the end of the tether. The line leaves from the top (y = 2.4); a payload's ring sits at about y = -0.3. userData.grip(0..1) closes the claws. */
export function tetherTip() {
  const g = new THREE.Group(), claws = [];
  dress(g, make("tip", (b) => {
    // Swivel and line clamp
    b.put("metal", SILVER, turn([[0.6, 1.3], [0.6, 1.36], [0.5, 1.4], [0.3, 1.78], [0.3, 1.86], [0.22, 1.9], [0.2, 2.2], [0.24, 2.2], [0.24, 2.27], [0.12, 2.3], [0.07, 2.42], [0, 2.42]], 40)).put("metal", GUN, turn([[0.31, 1.78], [0.36, 1.78], [0.36, 1.86], [0.31, 1.86]], 32)).bolts(GUN, 16, 0.55, 1.375, 0.022).bolts(GUN, 8, 0.24, 2.235, 0.016, true);
    ringAt(4, (a) => b.at("metal", STEEL, slab(0.36, 0.3, 0.035, 0.01), a, 0.44, 1.5, 0), PI / 4);
    // Drum with a lit seam, access panels, cold-gas pods and a wrapped top edge
    b.put("paint", WHITE, turn([[0.6, 0.6], [0.77, 0.6], [0.8, 0.64], [0.8, 0.9], [0.76, 0.9], [0.76, 1.0], [0.8, 1.0], [0.8, 1.26], [0.77, 1.3], [0.56, 1.3]], 48)).put("metal", DARK, cyl(0.6, 0.6, 0.06, 32), 0, 0.62).put("metal", STEEL, turn([[0.8, 0.6], [0.835, 0.6], [0.835, 0.66], [0.8, 0.66]], 48)).put("metal", STEEL, turn([[0.8, 1.24], [0.835, 1.24], [0.835, 1.3], [0.7, 1.31]], 48)).bolts(GUN, 24, 0.835, 0.63, 0.013, true).bolts(GUN, 24, 0.835, 1.27, 0.013, true);
    ringAt(4, (a, i) => {
      b.at("foil", GOLD, slab(0.12, 0.2, 0.34, 0.03), a, 0.83, 1.12).at("paint", GREY, slab(0.03, 0.17, 0.3, 0.01), a, 0.8, 0.78); for (const s of [-1, 1]) b.at("metal", GUN, cyl(0.045, 0.02, 0.09, 12, true), a + s * 0.16, 0.86, 1.12, -PI / 2);
      const c = a + PI / 4; b.at("metal", GUN, slab(0.16, 0.24, 0.3, 0.02), c, 0.62, 0.55); // knuckle over each claw
    }, PI / 4);
    ringAt(4, (a) => { for (const s of [-1, 1]) b.at("metal", STEEL, slab(0.2, 0.22, 0.04, 0.012), a + s * 0.23, 0.62, 0.56); }, 0);
    b.put("metal", GUN, cyl(0.26, 0.34, 0.2, 28), 0, 0.5).put("metal", 0x0b0f16, cyl(0.12, 0.14, 0.06, 24), 0, 0.39); ringAt(3, (a) => b.at("metal", SILVER, cyl(0.04, 0.05, 0.08, 14), a, 0.22, 0.38), 0.4);
    b.pipe("metal", DARK, [polar(0.8, 0.5, 1.36), polar(0.8, 0.7, 1.42), polar(0.8, 0.86, 1.28), polar(0.78, 0.86, 0.9), polar(0.7, 0.84, 0.62), polar(0.5, 0.66, 0.5)], 0.02, 24).pipe("metal", SILVER, [polar(3.9, 0.3, 1.8), polar(3.9, 0.44, 1.7), polar(3.9, 0.6, 1.42), polar(3.9, 0.72, 1.36)], 0.022, 18);
  }));
  const seam = M(cyl(0.79, 0.79, 0.08, 40, true), lit(PAL.power, 1.8), 0, 0.95); seam.castShadow = false; g.add(seam);
  const claw = make("claw", (b) => {
    const s = new THREE.Shape(); s.moveTo(-0.06, 0.06); s.lineTo(0.1, 0.08); s.lineTo(0.22, -0.2); s.lineTo(0.2, -0.78); s.lineTo(0.08, -1.02); s.lineTo(-0.3, -1.02); s.lineTo(-0.33, -0.9); s.lineTo(-0.02, -0.88); s.lineTo(0.05, -0.74); s.lineTo(0.04, -0.2); s.closePath();
    for (const [y, r] of [[-0.24, 0.045], [-0.42, 0.04], [-0.6, 0.035]]) { const h = new THREE.Path(); h.absarc(0.125, y, r, 0, 2 * PI, true); s.holes.push(h); }
    for (const z of [-0.105, 0.045]) b.put("metal", SILVER, new THREE.ExtrudeGeometry(s, { depth: 0.04, bevelSize: 0.01, bevelThickness: 0.01, bevelSegments: 1, curveSegments: 5 }), 0, 0, z);
    b.put("metal", STEEL, slab(0.1, 0.5, 0.1, 0.015), 0.11, -0.45).put("metal", GUN, cyl(0.075, 0.075, 0.3, 18), 0.02, 0.0, 0, PI / 2).put("metal", GUN, slab(0.34, 0.09, 0.09, 0.015), -0.14, -0.95).put("paint", DARK, slab(0.24, 0.04, 0.2, 0.012), -0.2, -0.875);
    b.rod("metal", STEEL, V(0.02, 0.1, 0), V(0.24, -0.3, 0), 0.028, 10).rod("metal", SILVER, V(0.24, -0.3, 0), V(0.24, -0.62, 0), 0.018, 8).put("metal", GUN, slab(0.1, 0.06, 0.1, 0.012), 0.21, -0.64);
  });
  for (let i = 0; i < 4; i++) { const p = new THREE.Group(); p.rotation.y = i * PI / 2; const c = dress(new THREE.Group(), claw); c.position.set(0.6, 0.6, 0); p.add(c); g.add(p); claws.push(c); }
  const beacon = glow(PAL.power, 3, 0.9); beacon.position.y = 1; g.add(beacon); g.userData = { beacon, grip: (k) => claws.forEach((c) => { c.rotation.z = lerp(0.95, -0.12, k); }) }; g.userData.grip(0); return g;
}

/** The tether's hub: cable reels, two solar wings on trusses, radiators and tanks. The cable runs along y. About 25 across. */
export function tetherHub() {
  const g = new THREE.Group();
  dress(g, make("hub", (b) => {
    b.put("paint", WHITE, turn([[0, -2.6], [0.9, -2.6], [1.5, -2.1], [1.5, 2.1], [0.9, 2.6], [0, 2.6]], 40)).put("metal", GUN, cyl(1.62, 1.62, 0.3, 40), 0, 1.3).put("metal", GUN, cyl(1.62, 1.62, 0.3, 40), 0, -1.3);
    for (const s of [-1, 1]) {
      // Cable reel and guide at each end
      b.put("metal", SILVER, cyl(1.15, 1.15, 0.18, 32), 0, s * 3.7).put("metal", SILVER, cyl(1.15, 1.15, 0.18, 32), 0, s * 2.8).put("metal", DARK, cyl(0.8, 0.8, 0.8, 32), 0, s * 3.25).put("metal", STEEL, cyl(s > 0 ? 0.1 : 0.5, s > 0 ? 0.5 : 0.1, 1.5, 24), 0, s * 4.5);
      ringAt(6, (a) => b.at("foil", GOLD, ball(0.55, 18), a, 1.75, s * 0.45), s > 0 ? 0 : PI / 6);
      // Truss out to the wing
      const c = [[-0.4, -0.4], [0.4, -0.4], [0.4, 0.4], [-0.4, 0.4]]; for (const [y, z] of c) b.rod("metal", SILVER, V(s * 1.4, y, z), V(s * 12.6, y, z), 0.06, 6);
      for (let i = 0; i < 14; i++) for (let j = 0; j < 4; j++) { const [y, z] = c[(j + i % 2) % 4], [p, q] = c[(j + 1 + i % 2) % 4], x = 1.4 + i * 0.8; b.rod("metal", STEEL, V(s * x, y, z), V(s * (x + 0.8), p, q), 0.03, 5); }
      // Radiators, edge-on to the wings
      b.rod("metal", STEEL, V(0, 0, s * 1.4), V(0, 0, s * 2.4), 0.12, 8); for (let i = 0; i < 3; i++) b.put("paint", WHITE, slab(0.08, 3.4, 1.5, 0.03), 0, 0, s * (3.1 + i * 1.6));
    }
  }));
  const cells = cellSkin(); for (const s of [-1, 1]) for (let i = 0; i < 5; i++) for (const y of [-1, 1]) { const p = M(leaf(1.75, 3.5, true), cells, s * (4.3 + i * 1.85), y * 2.3, 0); g.add(p); }
  return g;
}
