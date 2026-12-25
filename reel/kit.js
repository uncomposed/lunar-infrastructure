// Shared look and props. Every shot uses these so the same tank, tug and shuttle
// appear throughout. Units are roughly metres. Everything is deterministic: no
// Math.random, no clocks.
import * as THREE from "three";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";
export { THREE };

export const PAL = {
  oxygen: 0x4db8ff, cargo: 0xff8a2a, metal: 0xcfd6de, power: 0xffcf5a,
  space: 0x020308, dust: 0x8d8a86, dark: 0x15181d, white: 0xf2f4f7, foil: 0xb98a3a, fire: 0xff6a1f,
};
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, x) => a + (b - a) * x;
export const smooth = (a, b, x) => { const u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u); };
export const easeIn = (x) => clamp(x) ** 3;
export const easeOut = (x) => 1 - (1 - clamp(x)) ** 3;
export function rng(seed = 1) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const hash = (x, y, s) => { let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 1442695041); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export function noise(x, y, s = 0) {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return lerp(lerp(hash(i, j, s), hash(i + 1, j, s), a), lerp(hash(i, j + 1, s), hash(i + 1, j + 1, s), a), b);
}
export function fbm(x, y, s = 0, n = 5) { let r = 0, a = 0.5; for (let k = 0; k < n; k++) { r += a * noise(x, y, s + k); x *= 2.03; y *= 2.03; a *= 0.5; } return r; }

export const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.35, ...o });
export const lit = (color, k = 2) => new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), toneMapped: false });
const M = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; };
export const mesh = M;
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
const cyl = (a, b, h, n = 28, open = false) => new THREE.CylinderGeometry(a, b, h, n, 1, open);
export function strut(a, b, r = 0.06, mat = std(PAL.metal)) {
  const d = new THREE.Vector3().subVectors(b, a), o = M(cyl(r, r, d.length(), 8), mat);
  o.position.copy(a).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o;
}

let glowTex;
/** Soft additive light. Use it for engines, lamps and highlights. */
export function glow(color, size = 1, strength = 1) {
  if (!glowTex) {
    const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.2, "rgba(255,255,255,.45)"); r.addColorStop(0.5, "rgba(255,255,255,.1)"); r.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = r; g.fillRect(0, 0, 128, 128); glowTex = new THREE.CanvasTexture(c);
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: new THREE.Color(color).multiplyScalar(strength), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, toneMapped: false }));
  s.scale.setScalar(size); return s;
}
/** Nearly invisible on purpose: a camera set for sunlit things records almost no stars, as in the Artemis II photographs. */
export function stars(radius = 5000, n = 2600, seed = 7, bright = 0.1) {
  const r = rng(seed), p = [], c = [];
  for (let i = 0; i < n; i++) {
    const z = r() * 2 - 1, a = r() * 6.2832, q = Math.sqrt(1 - z * z), b = bright * (0.25 + 1.1 * r() ** 5), w = r();
    p.push(radius * q * Math.cos(a), radius * z, radius * q * Math.sin(a)); c.push(b * (0.85 + 0.15 * w), b * 0.92, b * (1 - 0.15 * w));
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
  const o = new THREE.Points(g, new THREE.PointsMaterial({ size: 1.7, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false })); o.frustumCulled = false; return o;
}
export const SUN = [-0.84, 0.35, 0.3];
/** Hard sunlight and near-black shadows. The sky gives no light; the little fill there is comes up off the sunlit ground. dir points from the ground to the Sun. */
export function sun(scene, dir = SUN, { power = 5.2, fill = 0.1, reach = 60 } = {}) {
  const d = new THREE.Vector3(...dir).normalize(), l = new THREE.DirectionalLight(0xfff4e6, power);
  l.position.copy(d).multiplyScalar(reach * 3); l.castShadow = true; l.shadow.mapSize.set(2048, 2048);
  Object.assign(l.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: reach * 7 }); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.05;
  const h = new THREE.HemisphereLight(0x0c0f16, 0x3a342e, fill * 4); scene.add(l, l.target, h); return { light: l, fill: h, dir: d };
}
/** Cratered ground. mesh.heightAt(x, z) gives the surface height. The middle is flat enough to build on. */
export function moonGround({ size = 900, seg = 260, seed = 3, craters = 70, relief = 1, flat = 22 } = {}) {
  const r = rng(seed), pits = Array.from({ length: craters }, () => { const R = 3 + 45 * r() ** 4; let x, z; do { x = (r() - 0.5) * size; z = (r() - 0.5) * size; } while (Math.hypot(x, z) < flat + R * 1.3); return [x, z, R]; });
  const h = (x, z) => {
    let y = relief * ((fbm(x / 60, z / 60, seed) - 0.5) * 9 + (fbm(x / 7, z / 7, seed + 9) - 0.5) * 0.9);
    y *= smooth(flat * 0.4, flat * 3, Math.hypot(x, z)) * 0.94 + 0.06;
    for (const [a, b, R] of pits) { const d = Math.hypot(x - a, z - b) / R; if (d < 1.6) y += R * 0.2 * (d < 1 ? d * d * 1.35 - 1 : 0.35 * (1 - smooth(1, 1.6, d))); }
    return y;
  };
  const g = new THREE.PlaneGeometry(size, size, seg, seg); g.rotateX(-Math.PI / 2); const p = g.attributes.position, c = [];
  // Pull vertices toward the middle so nearby ground is finer.
  for (let i = 0; i < p.count; i++) { let x = p.getX(i), z = p.getZ(i); const k = 0.18 + 0.82 * Math.min(1, Math.max(Math.abs(x), Math.abs(z)) / (size / 2)) ** 1.2; x *= k; z *= k; p.setXYZ(i, x, h(x, z), z); const v = 0.3 + 0.22 * fbm(x / 11, z / 11, seed + 20) + 0.06 * noise(x * 3, z * 3, 5); c.push(v, v * 0.98, v * 0.95); }
  g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3)); g.computeVertexNormals();
  const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 })); o.receiveShadow = true; o.heightAt = h; return o;
}
export { MAPS, GEO, loadMaps, place, realGround } from "./maps.js";
import * as MAP from "./maps.js";
import * as HW from "./hardware.js";
export * from "./hardware.js";
/** Glowing line through points, for flows and tethers. userData.draw(0..1) draws it on; userData.pulse(x) moves a bright spot along it. */
export function flowLine(points, color = PAL.oxygen, radius = 0.1, { closed = false, seg = 260, strength = 1.6 } = {}) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => p.isVector3 ? p : new THREE.Vector3(...p)), closed), u = { C: { value: new THREE.Color(color).multiplyScalar(strength) }, D: { value: 1 }, P: { value: -1 } };
  const o = new THREE.Mesh(new THREE.TubeGeometry(curve, seg, radius, 8, closed), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: "varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: "uniform vec3 C;uniform float D,P;varying vec2 v;void main(){if(v.x>D)discard;float d=abs(v.x-P);d=min(d,1.-d);gl_FragColor=vec4(C*(.55+(P<0.?0.:4.*exp(-d*d*1800.))),1.);}" }));
  o.frustumCulled = false; o.userData = { curve, draw: (x) => { u.D.value = x; }, pulse: (x) => { u.P.value = x; } }; return o;
}
/** Dust or sparks as points. update(fn) sets each: fn(i, r1, r2, r3, out) writes out.x/y/z; return brightness 0..1. */
export function particles(n, color, size = 0.2, { seed = 5, additive = false, opacity = 0.7 } = {}) {
  const r = rng(seed), R = Array.from({ length: n }, () => [r(), r(), r()]), p = new Float32Array(n * 3), c = new Float32Array(n * 3), g = new THREE.BufferGeometry(), base = new THREE.Color(color), out = new THREE.Vector3(); glow(0xffffff);
  g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("color", new THREE.BufferAttribute(c, 3));
  const o = new THREE.Points(g, new THREE.PointsMaterial({ size, map: glowTex, vertexColors: true, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending })); o.frustumCulled = false;
  o.userData.update = (fn) => { for (let i = 0; i < n; i++) { const b = fn(i, ...R[i], out) ?? 1; out.toArray(p, i * 3); c[i * 3] = base.r * b; c[i * 3 + 1] = base.g * b; c[i * 3 + 2] = base.b * b; } g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = true; }; return o;
}

/** Loads carry their kind, so ledger.mjs can find them. Give each one its name from ledger.js as the argument. */
const loaded = (o, kind, load) => { Object.assign(o.userData, { kind, load }); return o; };
// Each thing also says which explanation card it has (cards.js), so that a paused film can be clicked.
const named = (card, make) => (...a) => { const o = make(...a); o.userData.card = card; return o; };
export const tank = named("tank", (load) => loaded(HW.tank(), "oxygen", load)), cargoPod = named("pod", (load) => loaded(HW.cargoPod(), "cargo", load));
export const lander = named("lander", HW.lander), panel = named("panel", HW.panel), plant = named("plant", HW.plant), tug = named("tug", HW.tug), shuttle = named("shuttle", HW.shuttle), tetherTip = named("claw", HW.tetherTip), tetherHub = named("hub", HW.tetherHub), rover = named("rover", HW.rover), digger = named("digger", HW.digger), shelter = named("shelter", HW.shelter), earth = named("earth", MAP.earth), moon = named("moon", MAP.moon);

/** A broken boulder about 1 across its radius: lumpy, cut by a few flat breaks, softened at the edges. */
export function boulder(detail = 6, seed = 5) {
  const g = mergeVertices(new THREE.IcosahedronGeometry(1, detail).deleteAttribute("normal").deleteAttribute("uv")), p = g.attributes.position, r = rng(seed), v = new THREE.Vector3();
  const cuts = Array.from({ length: 9 }, () => ({ n: new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize(), d: 0.62 + 0.25 * r() }));
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); const n = (f, o) => noise(v.x * f + o, v.y * f + v.z * f * 1.3 + o, 4) - 0.5; let k = 1 + 0.45 * n(1.6, 9) + 0.2 * n(4, 21) + 0.09 * n(9, 33);
    for (const c of cuts) { const a = v.dot(c.n) * k; if (a > c.d) k *= lerp(1, c.d / a, 0.88); } p.setXYZ(i, v.x * k, v.y * k * 0.72, v.z * k);
  }
  g.computeVertexNormals(); return g;
}
/** Lunar rock: grain and pits in the surface, darker where dust sits. */
export function rockSkin() {
  const m = std(0x7d7972, { roughness: 1, metalness: 0 });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vRock;varying mat3 vTurn;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvTurn=mat3(modelViewMatrix)*mat3(instanceMatrix)/length(instanceMatrix[0].xyz);vRock=position*(1.+2.*length(instanceMatrix[0].xyz));");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
      varying vec3 vRock;varying mat3 vTurn;float rh(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
      float rn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(rh(i),rh(i+vec3(1,0,0)),f.x),mix(rh(i+vec3(0,1,0)),rh(i+vec3(1,1,0)),f.x),f.y),mix(mix(rh(i+vec3(0,0,1)),rh(i+vec3(1,0,1)),f.x),mix(rh(i+vec3(0,1,1)),rh(i+vec3(1,1,1)),f.x),f.y),f.z);}
      float rg(vec3 p){float w=length(fwidth(p));return rn(p*3.)*.5+rn(p*8.)*.28*smoothstep(.12,.04,w)+rn(p*21.)*.16*smoothstep(.05,.015,w);}`)
      .replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb*=.55+.75*rg(vRock+7.);")
      .replace("#include <normal_fragment_maps>", "vec3 re=vec3(.02,0.,0.);float rk=rg(vRock);vec3 rd=vTurn*vec3(rg(vRock+re.xyy)-rk,rg(vRock+re.yxy)-rk,rg(vRock+re.yyx)-rk)/.02;normal=normalize(normal-.1*(rd-dot(rd,normal)*normal));");
  };
  m.customProgramCacheKey = () => "rock"; return m;
}
