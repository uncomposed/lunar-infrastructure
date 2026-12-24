// Shared look and props. Every shot uses these so the same tank, tug and shuttle
// appear throughout. Units are roughly metres. Everything is deterministic: no
// Math.random, no clocks.
import * as THREE from "three";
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
export function stars(radius = 5000, n = 2600, seed = 7) {
  const r = rng(seed), p = [], c = [];
  for (let i = 0; i < n; i++) {
    const z = r() * 2 - 1, a = r() * 6.2832, q = Math.sqrt(1 - z * z), b = 0.25 + 1.1 * r() ** 5, w = r();
    p.push(radius * q * Math.cos(a), radius * z, radius * q * Math.sin(a)); c.push(b * (0.85 + 0.15 * w), b * 0.92, b * (1 - 0.15 * w));
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
  const o = new THREE.Points(g, new THREE.PointsMaterial({ size: 1.7, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false })); o.frustumCulled = false; return o;
}
/** Hard sunlight with shadows plus a weak fill. dir points from the ground to the Sun. */
export function sun(scene, dir = [-0.8, 0.35, 0.45], { power = 3.4, fill = 0.1, reach = 60 } = {}) {
  const d = new THREE.Vector3(...dir).normalize(), l = new THREE.DirectionalLight(0xfff4e6, power);
  l.position.copy(d).multiplyScalar(reach * 3); l.castShadow = true; l.shadow.mapSize.set(2048, 2048);
  Object.assign(l.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: reach * 7 }); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.05;
  const h = new THREE.HemisphereLight(0x9db8e0, 0x3a342e, fill * 4); scene.add(l, l.target, h); return { light: l, fill: h, dir: d };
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
const PLANET_V = `varying vec3 vN,vP,vW;void main(){vN=normalize(mat3(modelMatrix)*normal);vP=normalize(position);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
const PLANET_N = `float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float f3(vec3 p){float r=0.,a=.5;for(int i=0;i<6;i++){r+=a*n3(p);p=p*2.03+7.1;a*=.5;}return r;}`;
/** Earth with seas, land, cloud, night lights and an air rim. group.userData.sun is the Sun direction; set userData.spin for drift. */
export function earth(radius = 100, sunDir = new THREE.Vector3(-0.8, 0.35, 0.45)) {
  const u = { S: { value: sunDir.clone().normalize() }, D: { value: 0 } };
  const ball = new THREE.Mesh(new THREE.SphereGeometry(radius, 128, 96), new THREE.ShaderMaterial({ uniforms: u, vertexShader: PLANET_V, fragmentShader: PLANET_N + `
    uniform vec3 S;uniform float D;varying vec3 vN,vP,vW;void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW);float l=f3(vP*2.1+3.7);float land=smoothstep(.5,.53,l);float day=smoothstep(-.12,.35,dot(N,S));
    vec3 sea=mix(vec3(.008,.035,.11),vec3(.02,.11,.2),smoothstep(.4,.5,l));vec3 g=mix(vec3(.05,.1,.035),vec3(.27,.2,.11),smoothstep(.4,.62,f3(vP*5.+1.)));g=mix(g,vec3(.75),smoothstep(.8,.92,abs(vP.y)+.1*l));
    vec3 c=mix(sea,g,land);c+=(1.-land)*pow(max(dot(reflect(-S,N),V),0.),40.)*vec3(.7,.6,.45);vec3 q=vP*3.2+vec3(D,0.,D*.4);float cl=smoothstep(.5,.72,f3(q+1.6*f3(q*1.7)));c=mix(c,vec3(.92),cl*.88);
    float far=smoothstep(.001,.004,length(fwidth(vP)));vec3 night=vec3(1.,.62,.25)*land*(1.-cl)*(pow(n3(vP*70.),7.)*2.2*far+pow(f3(vP*22.+4.),5.)*(1.+2.*n3(vP*310.)*n3(vP*190.))*1.6*(1.-far));c=c*day*1.35+night*(1.-day);float rim=pow(1.-max(dot(N,V),0.),3.);c+=vec3(.2,.5,1.)*rim*day*1.1;gl_FragColor=vec4(c,1.);#include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`.replace("gl_FragColor=vec4(c,1.);#include", "gl_FragColor=vec4(c,1.);\n#include") }));
  const air = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.03, 96, 64), new THREE.ShaderMaterial({ uniforms: u, vertexShader: PLANET_V, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending, fragmentShader: `uniform vec3 S;varying vec3 vN,vP,vW;void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW);float r=pow(clamp(-dot(N,V)*3.2,0.,1.),2.2);float d=smoothstep(-.25,.4,dot(N,S));gl_FragColor=vec4(vec3(.25,.55,1.)*r*d*1.3,1.);}` }));
  const o = new THREE.Group(); o.add(ball, air); o.userData = { uniforms: u, set drift(x) { u.D.value = x; } }; return o;
}
/** Distant Moon ball. */
export function moon(radius = 100, sunDir = new THREE.Vector3(-0.8, 0.35, 0.45)) {
  return new THREE.Mesh(new THREE.SphereGeometry(radius, 128, 96), new THREE.ShaderMaterial({ uniforms: { S: { value: sunDir.clone().normalize() } }, vertexShader: PLANET_V, fragmentShader: PLANET_N + `
    uniform vec3 S;varying vec3 vN,vP,vW;float cr(vec3 p){vec3 i=floor(p);float o=0.;for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){vec3 g=i+vec3(x,y,z);vec3 c=g+.5+.35*vec3(h3(g)-.5,h3(g+3.)-.5,h3(g+7.)-.5);float R=.18+.3*h3(g+11.),d=length(p-c)/R;o+=d<1.?(d*d-1.)*.5:.3*(1.-smoothstep(1.,1.5,d));}return o;}
    float H(vec3 p){return .012*cr(p*5.)+.006*cr(p*12.)+.003*cr(p*27.)+.01*f3(p*9.);}
    void main(){vec3 N=normalize(vN);float e=.004,h=H(vP);vec3 a=normalize(cross(vP,vec3(.3,1.,.2))),b=cross(vP,a);vec3 n=normalize(N-1.6*(a*(H(vP+a*e)-h)+b*(H(vP+b*e)-h))/e);
    float mare=smoothstep(.42,.6,f3(vP*1.7+2.));float al=mix(.42,.17,mare)*(.8+.4*f3(vP*14.));gl_FragColor=vec4(vec3(1.,.98,.95)*al*(max(dot(n,S),0.)*smoothstep(-.05,.1,dot(N,S))*1.9+.012),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` }));
}

let fadeTex;
/** Exhaust: bright at the nozzle, gone at the far end. For cones whose tip points away from the nozzle. */
function exhaust(color, opacity) {
  if (!fadeTex) { const c = document.createElement("canvas"); c.width = 4; c.height = 128; const g = c.getContext("2d"), r = g.createLinearGradient(0, 128, 0, 0); r.addColorStop(0, "#fff"); r.addColorStop(0.25, "#8a8a8a"); r.addColorStop(0.6, "#262626"); r.addColorStop(1, "#000"); g.fillStyle = r; g.fillRect(0, 0, 4, 128); fadeTex = new THREE.CanvasTexture(c); }
  return new THREE.MeshBasicMaterial({ color, map: fadeTex, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false, side: 2 });
}
/** The hero: one tonne of oxygen. userData.fill(0..1) raises the blue level. Stands upright, about 1.6 wide and 3 tall. */
export function tank() {
  const g = new THREE.Group(), frame = std(PAL.metal, { metalness: 0.8, roughness: 0.3 });
  const glass = M(new THREE.CapsuleGeometry(0.7, 1.4, 12, 32), new THREE.MeshPhysicalMaterial({ color: 0xbfe6ff, roughness: 0.08, transparent: true, opacity: 0.22, depthWrite: false })); glass.castShadow = false;
  const core = new THREE.Mesh(new THREE.CapsuleGeometry(0.58, 1.4, 12, 32), lit(PAL.oxygen, 1.5)), halo = glow(PAL.oxygen, 5.2, 0.55), lamp = new THREE.PointLight(PAL.oxygen, 14, 16, 1.8);
  g.add(glass, core, halo, lamp);
  for (const y of [-0.95, 0.95]) { const t = M(new THREE.TorusGeometry(0.76, 0.06, 10, 40), frame, 0, y); t.rotation.x = Math.PI / 2; g.add(t); }
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + 0.785; g.add(M(cyl(0.045, 0.045, 2.9, 8), frame, 0.8 * Math.cos(a), 0, 0.8 * Math.sin(a))); }
  g.add(M(cyl(0.3, 0.42, 0.25), frame, 0, 1.5), M(new THREE.TorusGeometry(0.24, 0.05, 8, 24), frame, 0, 1.82)); // ring to grab
  g.userData.fill = (f) => { const k = Math.max(0.02, f); core.scale.set(0.6 + 0.4 * Math.min(1, k * 4), k, 0.6 + 0.4 * Math.min(1, k * 4)); core.position.y = -1.28 * (1 - k); halo.material.opacity = k; lamp.intensity = 14 * k; };
  g.userData.fill(1); return g;
}
/** Orange cargo from Earth, same footprint as the tank. */
export function cargoPod() {
  const g = new THREE.Group(), o = std(PAL.cargo, { roughness: 0.45, metalness: 0.15 }), d = std(0x2a2d33);
  g.add(M(cyl(0.85, 0.85, 2.2, 8), o)); for (const y of [-0.8, 0, 0.8]) g.add(M(cyl(0.89, 0.89, 0.1, 8), d, 0, y));
  g.add(M(cyl(0.3, 0.6, 0.35, 8), d, 0, 1.25), M(new THREE.TorusGeometry(0.24, 0.05, 8, 24), std(PAL.metal, { metalness: 0.8 }), 0, 1.6)); return g;
}
/** Four-legged lander, feet at y = 0, about 7 tall. userData.engine(0..1) lights the plume. */
export function lander() {
  const g = new THREE.Group(), w = std(PAL.white), f = std(PAL.foil, { metalness: 0.75, roughness: 0.35 }), d = std(0x30343b);
  g.add(M(cyl(1.9, 2.1, 1.9, 8), f, 0, 3), M(cyl(1.5, 1.8, 1.6, 8), w, 0, 4.75), M(cyl(0.6, 1.4, 0.7, 8), w, 0, 5.9), M(cyl(0.3, 0.95, 1.1, 24, true), std(0x3a3d44, { side: 2, metalness: 0.7 }), 0, 1.55));
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + 0.785, c = Math.cos(a), s = Math.sin(a), foot = new THREE.Vector3(3.7 * c, 0.12, 3.7 * s); g.add(strut(new THREE.Vector3(1.9 * c, 3.5, 1.9 * s), foot, 0.09), strut(new THREE.Vector3(1.7 * c, 2.2, 1.7 * s), foot, 0.06), M(cyl(0.5, 0.55, 0.14, 20), d, foot.x, 0.07, foot.z)); }
  const pl = new THREE.Mesh(new THREE.ConeGeometry(0.8, 6, 24, 1, true), exhaust(0x9cc8ff, 0.7)); pl.position.y = -1.8; pl.rotation.x = Math.PI; const h = glow(0xbfdcff, 5); h.position.y = 0.9; g.add(pl, h);
  g.userData.engine = (k) => { pl.visible = h.visible = k > 0.01; pl.scale.set(1, Math.max(0.01, k), 1); pl.position.y = 1.2 - 3 * k; h.material.opacity = k; }; g.userData.engine(0); return g;
}
/** One tracking solar panel, base at y = 0. userData.open(0..1) unfolds it. */
export function panel(w = 7, h = 3.4) {
  const g = new THREE.Group(), arm = new THREE.Group(), cell = std(0x122a5c, { metalness: 0.6, roughness: 0.22, emissive: 0x06112e }), fr = std(PAL.metal, { metalness: 0.7 }), leaves = [];
  g.add(M(cyl(0.09, 0.14, 2.6, 10), fr, 0, 1.3), M(cyl(0.7, 0.8, 0.15, 16), fr, 0, 0.08)); arm.position.y = 2.7; g.add(arm);
  for (let i = 0; i < 6; i++) { const p = new THREE.Group(), q = M(box(w / 6 - 0.06, h, 0.05), cell), e = M(box(w / 6, 0.07, 0.08), fr, 0, h / 2); p.add(q, e, M(box(w / 6, 0.07, 0.08), fr, 0, -h / 2)); arm.add(p); leaves.push(p); }
  g.userData.arm = arm; g.userData.open = (k) => leaves.forEach((p, i) => { p.position.x = (i - 2.5) * (w / 6) * lerp(0.1, 1, k); p.rotation.y = (i % 2 ? 1 : -1) * (1 - k) * 1.45; }); g.userData.open(1); arm.rotation.x = -0.5; return g;
}
/** Oxygen plant: drum, hopper, stacks, pipes. userData.run(t) turns the drum, userData.glow(0..1). */
export function plant() {
  const g = new THREE.Group(), w = std(PAL.white), m = std(PAL.metal, { metalness: 0.75, roughness: 0.35 }), d = std(0x2d3138), drum = M(cyl(1.5, 1.5, 6, 32), m, 0, 2.4); drum.rotation.order = "ZYX"; drum.rotation.z = Math.PI / 2 - 0.12; const spin = new THREE.Group(); spin.add(drum); g.add(M(box(9, 0.3, 4.4), d, 0, 0.15), spin);
  for (const x of [-2, 0, 2]) { const t = M(new THREE.TorusGeometry(1.56, 0.1, 8, 40), d); t.rotation.y = Math.PI / 2; t.position.set(0, -x, 0); t.rotation.set(Math.PI / 2, 0, 0); drum.add(t); }
  for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; drum.add(M(box(0.12, 5.6, 0.12), d, 1.52 * Math.cos(a), 0, 1.52 * Math.sin(a))); }
  g.add(M(cyl(1.5, 0.45, 1.8, 6), std(PAL.foil, { metalness: 0.6 }), -3.6, 4.6), M(box(1.7, 3.2, 2.6), w, 4.1, 1.8), M(cyl(0.35, 0.35, 5, 16), w, 3.8, 3.2, -1.6), M(cyl(0.35, 0.35, 5, 16), w, 4.8, 3.2, -1.6)); const win = M(box(0.06, 0.5, 1.6), lit(PAL.power, 1.6), 4.98, 2.4, 0), hot = glow(PAL.fire, 4, 0.8); hot.position.set(-3.1, 2.8, 0); g.add(win, hot);
  g.userData = { run: (t) => { drum.rotation.y = t * 0.9; }, glow: (k) => { hot.material.opacity = k; } }; return g;
}
/** Slow electric tug, flies toward +y. userData.fold(1) tucks the wings away, userData.thrust(0..1) lights the engines. */
export function tug() {
  const g = new THREE.Group(), w = std(PAL.white), m = std(PAL.metal, { metalness: 0.7 }), cell = std(0x14306b, { metalness: 0.6, roughness: 0.2, emissive: 0x07143a, side: 2 }), wings = [];
  g.add(M(box(1.5, 2.6, 1.5), w), M(cyl(0.6, 0.8, 0.5, 20), m, 0, 1.55), M(new THREE.TorusGeometry(0.55, 0.07, 8, 28).rotateX(Math.PI / 2), m, 0, 1.85), M(box(1.7, 0.25, 1.7), std(0x2a2d33), 0, -1.4));
  const fire = []; for (const [x, z] of [[-.4, -.4], [.4, -.4], [-.4, .4], [.4, .4]]) { g.add(M(cyl(0.24, 0.3, 0.3, 20), m, x, -1.65, z), M(new THREE.CircleGeometry(0.22, 20).rotateX(Math.PI / 2), lit(PAL.oxygen, 2), x, -1.81, z)); const c = new THREE.Mesh(new THREE.ConeGeometry(0.34, 4.5, 18, 1, true), exhaust(0x5db7ff, 0.6)); c.rotation.x = Math.PI; c.position.set(x, -4, z); const h = glow(0x7cc7ff, 1.8); h.position.set(x, -1.9, z); g.add(c, h); fire.push(c, h); }
  for (const s of [-1, 1]) { const root = new THREE.Group(); root.position.x = s * 0.8; g.add(root); let at = root; const set = []; for (let i = 0; i < 6; i++) { const j = new THREE.Group(); j.position.x = i ? s * 1.9 : s * 0.25; at.add(j); j.add(M(box(1.84, 3.4, 0.04), cell, s * 0.95), M(box(1.9, 0.06, 0.08), m, s * 0.95, 1.7), M(box(1.9, 0.06, 0.08), m, s * 0.95, -1.7)); set.push(j); at = j; } wings.push([s, set]); }
  g.userData = { fold: (k) => { for (const [s, set] of wings) set.forEach((j, i) => { j.rotation.y = i ? (i % 2 ? 1 : -1) * Math.PI * 0.985 * k : s * Math.PI / 2 * k; }); }, thrust: (k) => fire.forEach((f) => { f.visible = k > 0.01; f.material.opacity = f.isSprite ? k : 0.6 * k; }) }; g.userData.fold(0); g.userData.thrust(0); return g;
}
/** Aerobraking shuttle. The heat shield faces -y; the open bay on the +y side holds a tank at bay position (-1.1,1.6,0) and a folded tug at (1.2,1.6,0). userData.heat(0..1). */
export function shuttle() {
  const g = new THREE.Group(), w = std(PAL.white), m = std(PAL.metal, { metalness: 0.7 }), pts = []; for (let i = 0; i <= 24; i++) { const a = i / 24; pts.push(new THREE.Vector2(4.6 * a, 0.95 * a * a - 0.95)); } pts.push(new THREE.Vector2(4.7, 0.2), new THREE.Vector2(4.4, 0.35), new THREE.Vector2(0, 0.1));
  const sh = M(new THREE.LatheGeometry(pts, 72), std(0x2b2320, { roughness: 0.9, metalness: 0.05, emissive: PAL.fire, emissiveIntensity: 0, side: 2 })); g.add(sh, M(cyl(3.3, 4.1, 0.5, 40), w, 0, 0.5), M(cyl(3.3, 3.3, 0.2, 40), std(0x3a3f47), 0, 0.8));
  for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; g.add(strut(new THREE.Vector3(3.1 * Math.cos(a), 0.8, 3.1 * Math.sin(a)), new THREE.Vector3(2.5 * Math.cos(a), 4.2, 2.5 * Math.sin(a)), 0.09, m)); } const ring = M(new THREE.TorusGeometry(2.5, 0.12, 10, 60), m, 0, 4.2); ring.rotation.x = Math.PI / 2; g.add(ring);
  g.userData = { heat: (k) => { sh.material.emissiveIntensity = 3.2 * k; } }; return g;
}
/** Grapple at the end of the tether. The line leaves from the top (y = 2.4); a payload's ring sits at about y = -0.3. userData.grip(0..1) closes the claws. */
export function tetherTip() {
  const g = new THREE.Group(), m = std(PAL.metal, { metalness: 0.8, roughness: 0.3 }), d = std(0x2a2d33), claws = []; g.add(M(cyl(0.18, 0.55, 1.1, 20), m, 0, 1.8), M(cyl(0.8, 0.8, 0.7, 24), d, 0, 0.95), M(cyl(0.84, 0.84, 0.08, 24), lit(PAL.power, 1.8), 0, 0.95));
  for (let i = 0; i < 4; i++) { const p = new THREE.Group(); p.rotation.y = i * Math.PI / 2; const c = new THREE.Group(); c.position.set(0.6, 0.6, 0); c.add(M(box(0.14, 1, 0.2), m, 0.1, -0.45), M(box(0.45, 0.14, 0.2), m, -0.1, -0.95)); p.add(c); g.add(p); claws.push(c); }
  const beacon = glow(PAL.power, 3, 0.9); beacon.position.y = 1; g.add(beacon); g.userData = { beacon, grip: (k) => claws.forEach((c) => { c.rotation.z = lerp(0.95, -0.12, k); }) }; g.userData.grip(0); return g;
}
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
