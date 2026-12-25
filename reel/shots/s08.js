// s08: years 3 to 15 in seven seconds. Each tether dip sets off the next wave of building.
// Crowds are InstancedMesh with a birth time per item; the vertex shader grows them, so nothing is updated per item.
import { STAY, landerId } from "../ledger.js";
import { base } from "../landers.js";
import { clock } from "../timeline.js";
const R = 300000, TANK_Y = 1.49, POD_Y = 1.13, RING = 0.45, CELL = 22;
const DIP = [0.55, 1.85, 2.97, 3.92, 4.71, 5.36, 5.88, 6.28], LOAD = [1, 1, 1, 3, 3, 7, 7, 7];
const FRONT = [0, 30, 60, 100, 150, 205, 260, 320], FIELD = [0, 0, 150, 240, 370, 560, 900, 1700];
const HEX = [[0, 0], [1, 0], [0.5, 0.866], [-0.5, 0.866], [-1, 0], [-0.5, -0.866], [0.5, -0.866]];

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth, noise } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(55, 16 / 9, 0.3, 2e6);
  const stars = k.stars(1.2e6); scene.add(stars);
  const { light, fill } = k.sun(scene, undefined, { reach: 34 }), dir = V();
  const add = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); scene.add(o); return o; };
  const land = ground(k); scene.add(land);
  const H = (x, z) => land.userData.heightAt(x, z) - (x * x + z * z) / (2 * R), GU = land.userData.uniforms;

  // What is already here in year 3: the same base as the tether shot
  const site = base(scene, H), { plant, panels: first } = site, film = clock("s08");
  plant.traverse((o) => { if (o.material?.metalness > 0.7) { o.material.roughness = 0.62; o.material.metalness = 0.35; } }); // no mirror flash as the Sun swings past
  STAY.forEach(([x, z], n) => { add(k.lander(), x, H(x, z), z).userData.is = landerId(n, 0); });

  const { crowd, real, part, T, yaw } = crowds(k, scene), r = k.rng(808);
  const box = (x, y, z, a = 0, b = 0, c = 0) => new THREE.BoxGeometry(x, y, z).translate(a, b, c);
  const cyl = (a, b, h, n, x = 0, y = 0, z = 0) => new THREE.CylinderGeometry(a, b, h, n).translate(x, y, z);
  const S = 0xb9bbbd, S2 = 0x8d9196, D = 0x33373d, GOLD = PAL.power, HOT = 0xffa040;

  const list = { plant: [], tank: [], smelter: [], beam: [], hall: [], vault: [], silo: [], tower: [], sphere: [], mast: [], panel: [], post: [] };
  // Camera: one climbing turn round the pad. Kept here because nothing may be built where it is about to fly.
  const eased = (p) => lerp(p, smooth(0, 1, p), 0.5), camAt = (e, o) => { const a = -2.74 - 2.97 * e, d = 25 * (355 / 25) ** (e ** 1.12); return o.set(d * Math.cos(a), 3.4 * (152 / 3.4) ** (e ** 0.92), d * Math.sin(a)); };
  const TALL = { plant: 9, tank: 4, smelter: 14, beam: 6, hall: 11, vault: 6, silo: 16, tower: 26, sphere: 9, mast: 32, panel: 6, post: 6 }, flown = Array.from({ length: 141 }, (_, i) => camAt(eased(i / 140), V()));
  const clear = (n, x, z) => { let c = -99; for (let i = 0; i < 141; i++) { const f = flown[i]; if (f.y < TALL[n] + 4 && Math.hypot(f.x - x, f.z - z) < 25) c = i * 0.05 + 0.1; } return c; };
  const put = (n, x, z, born, o = {}) => (born = born < 0 ? born : Math.max(born, clear(n, x, z) + 0.3 * (born % 0.5))) && list[n].push({ x, z, y: o.y ?? H(x, z), born, s: o.s ?? 1, sy: o.sy ?? 1, r: o.r ?? 0 });
  const rough = (x, z, d) => { const a = H(x, z), b = [H(x - d, z - d), H(x + d, z - d), H(x - d, z + d), H(x + d, z + d), a]; return Math.max(...b) - Math.min(...b); };
  // Birth: the wave leaves the pad when the tank leaves, and reaches this item's distance a moment later.
  const wave = (i, d) => { const a = FRONT[i - 1] ?? 0, b = FRONT[i], next = (DIP[i + 1] ?? 7.0) - DIP[i]; return DIP[i] + 0.06 + clamp((d - a) / Math.max(1, b - a)) * next * 0.75; };
  const lamps = [], taken = [[0, 0], [0, -1], [1, -1], [2, -2], [1, 0], [2, 0], [1, -3], [3, -2]];
  const tankRow = (x, z, born, n = 6) => { for (let i = 0; i < n; i++) put("tank", x + (i - (n - 1) / 2) * 2.3, z, born + 0.12 + i * 0.05); };
  const smelt = (x, z, born) => { put("smelter", x, z, born); for (let l = 0; l < 4; l++) for (let i = 0; i < 5; i++) put("beam", x - 0.5, z + 5.4 + i * 1.15, born + 0.3 + (l * 5 + i) * 0.075, { y: H(x, z + 7) + 0.45 + l * 0.85 }); };
  const oxygen = (x, z, born) => { put("plant", x, z - 3, born, { r: 0 }); tankRow(x, z + 4.6, born, 7); };
  // Hand-placed openers, so the first dips read clearly from a low camera
  for (const [i, j, d] of [[1, 1, 0], [2, -1, 0], [0, 1, 1], [-1, 0, 1], [2, 1, 0], [-1, -1, 0], [-1, 1, 1], [-2, 0, 2]]) { oxygen(i * CELL, j * CELL, DIP[d] + 0.1 + 0.16 * ((i + j + 9) % 3)); taken.push([i, j]); }
  for (const [i, j, d] of [[0, 2, 0], [-2, 1, 0.1], [1, 2, 0.2], [-2, -1, 0.3], [-1, 2, 0.4], [3, 0, 0.3]]) { smelt(i * CELL, j * CELL, DIP[2] + 0.08 + d); taken.push([i, j]); }
  tankRow(8, -9, DIP[0] + 0.05); tankRow(8, 9.5, DIP[1] + 0.05);
  const N = 15;
  for (let i = -N; i <= N; i++) for (let j = -N; j <= N; j++) {
    const x = i * CELL, z = j * CELL, d = Math.hypot(x, z), a = r(), b = r();
    if (d > 318 || taken.some((q) => q[0] === i && q[1] === j) || (x > -84 && x < 22 && z < -44 && z > -112)) continue;
    if (d > 225 && noise(i * 0.3 + 50, j * 0.3 + 50, 4) < 0.42 + 0.18 * (d - 225) / 90) continue;
    if (rough(x, z, 7) > 4.2 || (d > 60 && r() < 0.13)) continue;
    let w = 3; while (w < 7 && FRONT[w] < d) w++;
    const born = wave(w, d) + 0.12 * a, zone = noise(i * 0.42 + 20, j * 0.42 + 20, 9);
    if (zone < 0.36) oxygen(x, z, born);
    else if (zone < 0.46) smelt(x, z, born);
    else if (b < 0.3) put("hall", x, z, born, { r: a < 0.5 ? 0 : Math.PI / 2, sy: 0.8 + 0.8 * a });
    else if (b < 0.62) { put("vault", x, z - 4.6, born, { r: 0 }); put("vault", x, z + 4.6, born + 0.08, { r: 0 }); }
    else if (b < 0.76) for (const [u, v] of [[-4.5, -4.5], [4.5, -4.5], [-4.5, 4.5], [4.5, 4.5]]) put("sphere", x + u, z + v, born + 0.05 * r());
    else if (b < 0.92 || d > 190) for (const [u, v] of [[-4, -4], [4, -4], [-4, 4], [4, 4]]) put("silo", x + u, z + v, born + 0.1 * r(), { sy: 0.8 + 0.5 * a });
    else for (const [u, v] of [[-4.6, -4], [4.6, -4], [-4.6, 4.5], [4.6, 4.5]]) put("tower", x + u, z + v, born + 0.1 * r(), { sy: 0.4 + 0.75 * r() });
    if (a > 0.8) put("mast", x + 9, z + 9, born + 0.1, { sy: 0.7 + 0.6 * b });
  }
  // Lamps along the streets
  for (let i = -7; i <= 7; i++) for (let s = -310; s <= 310; s += 13) for (const flip of [0, 1]) {
    const c = 11 + i * 44 + 3.4, x = flip ? s : c, z = flip ? c : s, d = Math.hypot(x, z); if (d < 30 || d > 312) continue;
    let w = 2; while (w < 7 && FRONT[w] < d) w++; lamps.push(x, H(x, z) + 1.6, z, wave(w, d) + 0.15);
  }
  // Solar fields: the 54 panels already standing, then rings that spread over the hills
  const panel = (x, z, born, s) => { const y = H(x, z) + 2.6 * s; put("panel", x, z, born, { y, s }); put("post", x, z, born - 0.08, { y: y - 2.6 * s, s }); };
  for (let i = 0; i < 9; i++) for (let j = 0; j < 6; j++) panel(-62 + i * 9 - j * 2, -52 - j * 10, -9, 1);
  const cell = new Set(list.hall.concat(list.vault, list.tower, list.silo, list.sphere, list.plant, list.smelter).map((o) => Math.round(o.x / CELL) + "," + Math.round(o.z / CELL)));
  for (const [from, to, s] of [[95, 420, 1.15], [420, 900, 2.1], [900, 1750, 3.8]]) {
    const dx = 8.6 * s, dz = 9.6 * s, m = Math.ceil(to / dx), n = Math.ceil(to / dz);
    for (let i = -m; i <= m; i++) for (let j = -n; j <= n; j++) {
      if (i % 9 === 0 || j % 7 === 0) continue; // service lanes
      const x = i * dx, z = j * dz, d = Math.hypot(x, z); if (d < from || d >= to) continue;
      const bi = Math.floor(i / 9), bj = Math.floor(j / 7), q = noise(bi * 0.53 + s * 31, bj * 0.53 + 7, 6); if (q < 0.27 + 0.16 * smooth(1000, 1750, d)) continue;
      if (d < 330) { let hit = Math.abs(((x - 11) % 44 + 66) % 44 - 22) > 18 || Math.abs(((z - 11) % 44 + 66) % 44 - 22) > 18; hit ||= cell.has(Math.round(x / CELL) + "," + Math.round(z / CELL)); if (hit || (x > -84 && x < 22 && z < -44 && z > -112)) continue; }
      if (rough(x, z, 4 * s) > 3.4 * s) continue;
      let w = 2; while (w < 7 && FIELD[w] < d) w++; const next = (DIP[w + 1] ?? 6.95) - DIP[w];
      panel(x, z, DIP[w] + 0.08 + clamp((d - (FIELD[w - 1] || 80)) / (FIELD[w] - (FIELD[w - 1] || 80))) * next * 0.85 + 0.05 * r(), s);
    }
  }

  // The nearest works are the real models, grown the same way. Beyond them the simpler shapes take over.
  const split = (n, far) => { const f = (o) => Math.hypot(o.x, o.z) < far, near = list[n].filter(f); list[n] = list[n].filter((o) => !f(o)); return near; };
  split.plants = split("plant", 50); split.vaults = split("vault", 80); real(k.plant(), split.plants); real(k.shelter(), split.vaults.map((o) => ({ ...o, s: 1.5 })));
  const beams = [part(box(10, 0.14, 0.8, 0, 0.33), S), part(box(10, 0.14, 0.8, 0, -0.33), S), part(box(10, 0.6, 0.16), S)];
  crowd("beam", beams, list.beam);
  crowd("pop", [ // Lunar-made plant: the first plant's shape, in silver
    part(box(10, 3, 5, 0, -1.2), D), part(cyl(1.6, 1.6, 6.2, 16).rotateZ(Math.PI / 2 - 0.12).translate(0, 2.4, 0), S), ...[-2, 0, 2].map((x) => part(cyl(1.75, 1.75, 0.3, 16).rotateZ(Math.PI / 2 - 0.12).translate(x, 2.4 - x * 0.12, 0), S2)),
    part(cyl(1.6, 0.45, 1.9, 6, -3.6, 4.6), S2), part(box(1.8, 3.4, 2.8, 4.2, 1.8), S), part(cyl(0.4, 0.4, 6, 8, 3.8, 3.4, -1.7), S), part(cyl(0.4, 0.4, 6, 8, 4.9, 3.4, -1.7), S), part(box(0.1, 0.5, 1.7, 5.12, 2.4), GOLD, 1.7), part(box(1.4, 0.5, 0.08, 4.2, 2.4, 1.43), GOLD, 1.7)], list.plant);
  const tankParts = (y) => [part(new THREE.CapsuleGeometry(0.66, 1.4, 3, 10).translate(0, y, 0), PAL.oxygen, 1.15), part(cyl(0.8, 0.8, 0.14, 10, 0, y - 0.95), S), part(cyl(0.8, 0.8, 0.14, 10, 0, y + 0.95), S), part(cyl(0.3, 0.42, 0.3, 8, 0, y + 1.5), S), ...[0, 1, 2, 3].map((i) => part(box(0.1, 2.9, 0.1, 0.8 * Math.cos(i * 1.571 + 0.785), y, 0.8 * Math.sin(i * 1.571 + 0.785)), S))];
  crowd("pop", tankParts(TANK_Y), list.tank);
  crowd("pop", [ // Smelter: hall, furnace, a pouring stream and a glowing mould
    part(box(15, 9, 7.5, 0, 1.6, -4.5), S), part(box(15.4, 0.5, 8, 0, 6.3, -4.5), S2), part(box(14, 1.1, 3, 0, 7, -4.5), S), ...[-7, -4.7, -2.3, 0, 2.3, 4.7, 7].flatMap((x) => [part(box(0.34, 7.6, 0.3, x, 2.6, -0.62), S2), part(box(0.34, 7.6, 0.3, x, 2.6, -8.38), S2)]), ...[-5, -1.7, 1.7, 5].map((x) => part(box(1.5, 0.7, 1.7, x, 7.9, -4.5), D)), ...[2.2, 4.4, 6.6, 8.8].map((y) => part(cyl(2.75 - y * 0.04, 2.75 - y * 0.04, 0.22, 18, -4.6, y, -2.2), D)), part(cyl(0.28, 0.28, 9, 8).rotateZ(1.571).translate(1, 7.4, -1.6), S), part(cyl(0.18, 0.18, 9, 8).rotateZ(1.571).translate(1, 6.9, -1.2), S2), part(cyl(2.3, 2.7, 11, 14, -4.6, 5.4, -2.2), S2), part(cyl(1.9, 1.9, 0.3, 14, -4.6, 11, -2.2), HOT, 1.5), part(cyl(0.5, 0.5, 14, 8, 5.5, 7, -7), S), part(cyl(0.5, 0.5, 12, 8, 3.8, 6, -7), S),
    part(cyl(1.5, 1, 1.7, 10, -0.4, 6.6, 1.4), D), part(box(0.5, 5.4, 0.5, -0.4, 3.1, 1.9), HOT, 2), part(box(11.5, 0.8, 2.4, -0.4, 0.25, 2.4), D), part(box(10.6, 0.16, 1.3, -0.4, 0.68, 2.4), HOT, 1.6), part(box(10, 0.7, 0.08, 1.5, 4.4, -0.72), GOLD, 1.3)], list.smelter);
  crowd("pop", [part(box(17, 10, 11, 0, 0), S), ...[-6, -2, 2, 6].flatMap((x) => [part(new THREE.CylinderGeometry(2.3, 2.3, 11, 3).rotateX(Math.PI / 2).translate(x, 5.6, 0), S2)]), ...[1, -1].map((s) => part(box(14.5, 0.8, 0.12, 0, 3.2, s * 5.53), GOLD, 1.5)), part(box(4, 3.4, 0.14, -4, 1.4, 5.55), D), ...[-8.4, -5.6, -2.8, 0, 2.8, 5.6, 8.4].flatMap((x) => [part(box(0.3, 5.4, 0.36, x, 2.4, 5.6), S2), part(box(0.3, 5.4, 0.36, x, 2.4, -5.6), S2)]), ...[-6, -2, 2, 6].map((x) => part(box(1.2, 0.9, 2, x + 1.2, 7.2, 1.5), D)), part(cyl(0.22, 0.22, 17, 8).rotateZ(1.571).translate(0, 5.3, 5.9), S), part(cyl(0.22, 0.22, 17, 8).rotateZ(1.571).translate(0, 5.3, -5.9), S)], list.hall);
  const vault = [part(new THREE.CylinderGeometry(3.7, 3.7, 17, 18).rotateZ(Math.PI / 2).translate(0, 0.6, 0), S), ...[-8.2, -6.2, -4.1, -2, 0, 2, 4.1, 6.2, 8.2].map((x) => part(new THREE.CylinderGeometry(3.85, 3.85, 0.26, 18).rotateZ(Math.PI / 2).translate(x, 0.6, 0), S2))]; for (const s of [-1, 1]) vault.push(part(box(0.1, 0.9, 3.6, s * 8.53, 1.9), GOLD, 1.5));
  crowd("pop", vault, list.vault);
  crowd("pop", [part(box(5.6, 26, 5.2, 0, 9), S), part(box(4, 2, 3.6, 0, 22.8), S2), ...[3, 7, 11, 15, 19].flatMap((y) => [part(box(5.7, 0.5, 3.6, 0, y), GOLD, 1.15), part(box(4, 0.5, 5.3, 0, y), GOLD, 1.15)])], list.tower);
  crowd("pop", [part(cyl(3.3, 3.3, 17, 14, 0, 5.5), S), part(cyl(0.8, 3.3, 1.7, 14, 0, 14.8), S2), part(cyl(3.42, 3.42, 0.35, 14, 0, 5), S2), part(cyl(3.42, 3.42, 0.35, 14, 0, 10), S2), part(box(0.7, 16, 0.3, 0, 6, 3.4), D), ...[1.2, 3, 6.7, 8.4, 11.6, 13.2].map((y) => part(cyl(3.36, 3.36, 0.14, 18, 0, y), D)), part(cyl(0.24, 0.24, 15, 8, 2.6, 6.5, 2.6), S), part(cyl(3.7, 3.7, 0.12, 18, 0, 13.9), D)], list.silo);
  crowd("pop", [part(new THREE.SphereGeometry(3.2, 16, 10).translate(0, 4.4, 0), S), part(cyl(3.27, 3.27, 0.5, 18, 0, 4.4), PAL.oxygen, 1.2), ...[0, 1, 2, 3].map((i) => part(cyl(0.2, 0.2, 8, 6, 2.5 * Math.cos(i * 1.571), 0.8, 2.5 * Math.sin(i * 1.571)), S2))], list.sphere);
  crowd("pop", [part(cyl(0.3, 0.7, 34, 6, 0, 14), S), part(box(17, 0.8, 0.8, 4, 29), S), part(box(2.4, 1.8, 1.6, -3.6, 28.4), S2), part(box(0.14, 9, 0.14, 11, 24.5), S2)], list.mast);
  const leaf = [part(box(7, 3.4, 0.1), 0x16377c, 0.1, 0.4), part(box(7.1, 0.12, 0.14, 0, 1.7), S), part(box(7.1, 0.12, 0.14, 0, -1.7), S)], legs = [part(cyl(0.12, 0.18, 6, 5, 0, -0.4), S2)];
  for (const near of [true, false]) { const f = (o) => (o.s < 2) === near; crowd("panel", near ? [...leaf, part(box(0.07, 3.4, 0.14, -1.17), S2), part(box(0.07, 3.4, 0.14, 1.17), S2)] : leaf, list.panel.filter(f), near); crowd("pop", legs, list.post.filter(f), near); }

  // Rocks and pad lamps, as in the tether shot
  const dummy = new THREE.Object3D(), rock = k.boulder(3), rr = k.rng(41);
 
  const fixed = (geo, mat, n, f, shadow) => { const m = new THREE.InstancedMesh(geo, mat, n); for (let i = 0; i < n; i++) { dummy.position.set(0, 0, 0); dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(1); f(dummy, i); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); } m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; scene.add(m); return m; };
  fixed(rock, k.rockSkin(), 420, (o) => { const a = rr() * 6.283, d = 5 + 110 * rr() ** 1.6, s = 0.05 + 0.75 * rr() ** 7, y = rr() * 6, x = d * Math.cos(a) - 2, z = d * Math.sin(a); o.position.set(x, H(x, z) + s * 0.15, z); o.rotation.y = y; o.scale.setScalar(s); }, true);
  fixed(new THREE.CylinderGeometry(0.06, 0.09, 0.22, 8), k.lit(PAL.power, 1.7), 24, (o, i) => { const a = i * Math.PI / 12, x = -3 + 9.5 * Math.cos(a), z = 7 * Math.sin(a); o.position.set(x, H(x, z) + 0.1, z); }, false);

  // Payloads. Every pod and tank the tether handles is one instance, placed from the clock.
  const total = LOAD.reduce((a, b) => a + b), slot = LOAD.map((n, i) => LOAD.slice(0, i).reduce((a, b) => a + b, 0));
  const podM = crowd("plain", [part(cyl(0.85, 0.85, 2.2, 8), PAL.cargo), ...[-0.8, 0, 0.8].map((y) => part(cyl(0.9, 0.9, 0.12, 8, 0, y), 0x2a2d33)), part(cyl(0.3, 0.6, 0.35, 8, 0, 1.25), 0x2a2d33), part(new THREE.TorusGeometry(0.24, 0.05, 6, 14).translate(0, 1.6, 0), S)], Array.from({ length: total }, () => ({ x: 0, y: 0, z: 0, s: 1, sy: 1, r: 0, born: -9 })));
  const tankM = crowd("plain", [...tankParts(0), part(new THREE.TorusGeometry(0.24, 0.05, 6, 14).translate(0, 1.82, 0), S)], Array.from({ length: total }, () => ({ x: 0, y: 0, z: 0, s: 1, sy: 1, r: 0, born: -9 })));
  const tip = add(k.tetherTip()), line = tether(k); scene.add(line);
  const halo = k.glow(PAL.oxygen, 6, 1), warm = k.glow(PAL.cargo, 6, 1), spark = k.glow(PAL.power, 1, 1); scene.add(halo, warm, spark);
  const up = V(), q = new THREE.Quaternion(), Y = V(0, 1, 0), P = V(), B = V(), m4 = new THREE.Matrix4(), one = V(1, 1, 1), at = V(), idq = new THREE.Quaternion(), zero = V(0, 0, 0), look = V();

  // Tip path for dip i, dt seconds from its middle. Falls in from one side, sweeps from cargo to tank, climbs out the other.
  const hold = DIP.map((d, i) => Math.min(0.2, ((DIP[i + 1] ?? 6.68) - d) * lerp(0.24, 0.15, i / 7))), gap = (i, s) => s < 0 ? (i ? (DIP[i] - DIP[i - 1]) / 2 : 0.7) : ((DIP[i + 1] ?? 6.9) - DIP[i]) / 2;
  const podX = (i) => LOAD[i] > 3 ? -8 : LOAD[i] > 1 ? -6.4 : -4.6, size = (i) => LOAD[i] > 3 ? 2 : LOAD[i] > 1 ? 1.5 : 1;
  const path = (i, dt, o) => {
    const w = hold[i], a = Math.max(0, Math.abs(dt) - w), u = Math.min(1, a / (gap(i, dt) - w)), h = lerp(40, 160, i / 7) * u * u + lerp(1400, 600, i / 7) * u ** 4, s = Math.sign(dt), off = h * h / (h + 60), z = size(i) * RING;
    o.set(lerp(podX(i), 0, smooth(-w * 0.6, w * 0.6, dt)) + s * 0.34 * off, lerp(POD_Y + 1.6, TANK_Y + 1.82, smooth(-w, w, dt)) + z + 0.8 * smooth(-w, -w * 0.5, dt) * (1 - smooth(w * 0.5, w, dt)) + h, 0.16 * off); return u;
  };
  const nearest = (t) => { let i = 0; while (i < 7 && t > (DIP[i] + DIP[i + 1]) / 2) i++; return i; };

  const trailB = k.particles(90, PAL.oxygen, 2, { opacity: 0.8 }), trailO = k.particles(90, PAL.cargo, 2, { opacity: 0.8 });
  const lampN = lamps.length / 4, lampP = k.particles(lampN, PAL.power, 3.2, { opacity: 0.9 });
  const tankGlow = k.particles(list.tank.length, PAL.oxygen, 5, { opacity: 0.3 });
  const cars = k.particles(260, 0xfff0cc, 2.4, { opacity: 0.9, seed: 77 });
  const weld = k.particles(900, 0xfff2d8, 1.1, { opacity: 0.45, seed: 21 });
  scene.add(trailB, trailO, lampP, tankGlow, cars, weld);
  const sites = [].concat(list.plant, list.smelter, list.hall, list.vault, list.tower, list.silo, list.sphere);
  const sunDisc = k.glow(0xfff6e6, 1, 5); scene.add(sunDisc);
  let now = 0, idx = 0, cd = 0;
  const upLamp = (i, a, b, c, o) => { o.set(lamps[i * 4], lamps[i * 4 + 1], lamps[i * 4 + 2]); return smooth(0, 0.25, now - lamps[i * 4 + 3]); };
  const upTank = (i, a, b, c, o) => { const e = list.tank[i]; o.set(e.x, e.y + 1.5, e.z); return smooth(0.1, 0.4, now - e.born); };
  const upCar = (i, a, b, c, o) => { const lane = 11 + 44 * Math.floor(a * 11 - 5.5), s = ((b + now * (0.05 + 0.05 * c) * (i % 2 ? 1 : -1)) % 1 + 1) % 1 * 560 - 280, x = i % 4 < 2 ? s : lane + 1.2, z = i % 4 < 2 ? lane + 1.2 : s, d = Math.hypot(x, z); o.set(x, H(x, z) + 1, z); return d < 32 ? 0 : smooth(d + 10, d + 50, GU.town.value) * smooth(280, 240, Math.abs(s)); };
  // Welding sparks where something is going up right now
  const upWeld = (i, a, b, c, o) => { const e = sites[Math.floor(i * sites.length / 900)], s = now - e.born - 0.15 * a, w = a * 6.283; o.set(e.x + Math.cos(w) * (3 + 7 * s * (0.4 + b)), e.y + 1 + 8 * c + 5 * s - 12 * s * s, e.z + Math.sin(w) * (3 + 7 * s * (0.4 + b))); return s > 0 && s < 0.6 ? smooth(0, 0.08, s) * (1 - smooth(0.25, 0.6, s)) : 0; };
  const upBlue = (i, a, b, c, o) => { const dt = now - DIP[idx] - i * 0.0006; if (dt < hold[idx]) { o.set(0, -50, 0); return 0; } path(idx, dt, o); o.y -= 2; return (1 - i / 90) ** 2; };
  const upOrange = (i, a, b, c, o) => { const dt = now - DIP[idx] - i * 0.0006; if (now - DIP[idx] > 0 || dt > -hold[idx]) { o.set(0, -50, 0); return 0; } path(idx, dt, o); o.y -= 2; return 0.6 * (1 - i / 90) ** 2; };

  // Crowds are single meshes, so a paused film gets the place of every piece that is up: [card, place, radius]
  const near = { plant: split.plants, vault: split.vaults }, CROWD = [["plant", [...list.plant, ...near.plant], 5], ["tank", list.tank, 1.6], ["smelter", list.smelter, 8], ["hall", list.hall, 8], ["vault", [...list.vault, ...near.vault], 6], ["silo", list.silo, 6], ["silo", list.sphere, 4], ["tower", list.tower, 9], ["mast", list.mast, 9], ["panel", list.panel, 3.6]];
  return {
    marks(t) { const out = []; for (const [c, items, size] of CROWD) for (const o of items) if (o.born + 0.35 < t) out.push([c, V(o.x, c === "panel" ? o.y : o.y + size * 0.7, o.z), size * o.s]); return out; },
    scene, camera, bloom: 0.3,
    update(t, p) {
      now = t; T.value = t; idx = nearest(t);
      // The Sun circles twice, dipping low and climbing, and never sets, so there is no flashing between day and night.
      const e = eased(p), az = 2.63 - e * 4 * Math.PI - 1.35 * smooth(0.3, 0.95, p), el = 0.44 - 0.16 * Math.cos(az + 2.74 + 2.97 * e);
      dir.set(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el)); yaw.value = Math.atan2(dir.x, dir.z);
      for (const f of first) f.rotation.y = yaw.value;

      camAt(e, camera.position); const ca = -2.74 - 2.97 * e, high = camera.position.y; camera.position.y = high + Math.max(0, H(camera.position.x, camera.position.z)) * smooth(0, 0.3, p);
      const far = lerp(0, 250, e ** 3); look.set(lerp(-1, 0, e) - Math.cos(ca) * far, lerp(4.2, 2, e), lerp(-6, 0, smooth(0, 0.35, p)) - Math.sin(ca) * far);
      camera.fov = lerp(56, 50, e); camera.near = lerp(0.3, 4, e); camera.lookAt(look); stars.position.copy(camera.position);
      sunDisc.position.copy(camera.position).addScaledVector(dir, 5e5); sunDisc.scale.setScalar(5.5e4);

      const reach = lerp(40, 330, e ** 1.6), sc = light.shadow.camera; light.target.position.set(-Math.cos(ca) * far * 0.15, 0, -Math.sin(ca) * far * 0.15); light.position.copy(light.target.position).addScaledVector(dir, 900);
      sc.left = sc.bottom = -reach; sc.right = sc.top = reach; sc.near = 200; sc.far = 1700; sc.updateProjectionMatrix(); light.shadow.normalBias = 0.03 + reach * 0.0009; light.intensity = 5; fill.intensity = lerp(0.3, 0.5, e);

      let g = 0; for (let i = 0; i < 8; i++) { const n = (DIP[i + 1] ?? 7) - DIP[i]; g += (FRONT[i] - (FRONT[i - 1] ?? 0)) * smooth(DIP[i], DIP[i] + n * 0.85, t); } GU.town.value = g;
      let l = 7; while (l > 0 && t < DIP[l]) l--; const s = t - DIP[l]; GU.ring.value.set(12 + s * lerp(60, 700, l / 7), s > 0 ? Math.exp(-s * 2.6) * smooth(0, 0.08, s) : 0, lerp(5, 45, l / 7));

      // Tether tip, line, and what it carries
      const dt = t - DIP[idx], u = path(idx, dt, P), sz = size(idx), lean = Math.sign(dt) * 0.5 * u ** 0.8; up.set(Math.sin(lean), Math.cos(lean), 0.2 * lean).normalize(); q.setFromUnitVectors(Y, up);
      tip.position.copy(P); tip.quaternion.copy(q); tip.scale.setScalar(sz); const w = hold[idx]; tip.userData.grip(dt < 0 ? 1 - smooth(-w, -w * 0.6, dt) : smooth(w * 0.6, w, dt));
      line.userData.set(at.copy(P).addScaledVector(up, 2.35 * sz), up); cd = camera.position.distanceTo(P);
      spark.position.copy(P).addScaledVector(up, sz); spark.scale.setScalar(Math.max(3, cd * 0.035)); spark.material.opacity = 0.6 * smooth(20, 90, cd); tip.userData.beacon.material.opacity = 0.35;
      halo.visible = warm.visible = false;
      for (let i = 0; i < 8; i++) {
        const d = t - DIP[i], w = hold[i], n = LOAD[i], sp = 1.95;
        for (let j = 0; j < n; j++) {
          const id = slot[i] + j, hx = HEX[j][0] * sp, hz = HEX[j][1] * sp;
          if (d < -w && i !== idx) m4.compose(at.set(0, -50, 0), idq, zero);
          else if (d < -w) { at.set(hx, -RING * sz - 1.6, hz).applyQuaternion(q).add(P); m4.compose(at, q, one); warm.visible = true; }
          else { // set down, then hauled off to the cargo yard
            const go = smooth(w + 0.05, w + 0.6, d), yx = 17 + (id % 10) * 2.3, yz = -5 + Math.floor(id / 10) * 2.6; at.x = lerp(podX(i) + hx, yx, go); at.z = lerp(hz, yz, smooth(0, 0.7, go)) + 6 * Math.sin(Math.PI * go) * (1 - go); at.y = POD_Y + H(at.x, at.z) * go; m4.compose(at, idq, one);
          }
          podM.setMatrixAt(id, m4);
          const ready = i ? smooth(DIP[i - 1] + hold[i - 1] + 0.05, DIP[i] - w - 0.05, t) : 1;
          if (d > w && i !== idx) m4.compose(at.set(0, -50, 0), idq, zero);
          else if (d > w) { at.set(hx, -RING * sz - 1.82, hz).applyQuaternion(q).add(P); m4.compose(at, q, one); }
          else { at.set(hx, TANK_Y, hz - 13 * (1 - ready)); at.y += H(at.x, at.z) * (1 - ready); if (ready <= 0) m4.compose(at, idq, zero); else m4.compose(at, idq, one); }
          tankM.setMatrixAt(id, m4); if (i === idx && !j) { halo.position.copy(at); halo.visible = ready > 0; }
        }
      }
      podM.instanceMatrix.needsUpdate = tankM.instanceMatrix.needsUpdate = true;
      halo.material.depthTest = warm.material.depthTest = spark.material.depthTest = cd < 110; halo.scale.setScalar(Math.max(5.2 * sz, camera.position.distanceTo(halo.position) * lerp(0.05, 0.14, e))); halo.material.opacity = lerp(0.8, 1, e); warm.position.copy(P); warm.position.y -= 2; warm.scale.setScalar(Math.max(4, cd * 0.12)); warm.material.opacity = smooth(25, 90, cd);
      trailB.material.size = trailO.material.size = Math.max(1.4, cd * 0.024); trailB.userData.update(upBlue); trailO.userData.update(upOrange);
      lampP.material.size = lerp(1.6, 5.5, e); lampP.userData.update(upLamp); tankGlow.userData.update(upTank); cars.userData.update(upCar); weld.material.size = lerp(0.4, 2.2, e); weld.userData.update(upWeld);
      plant.userData.run(t * 3); site.update(film(t)); plant.userData.glow(0.8);
    },
  };
}

/** Instanced crowds. Each item has a birth time; the shader grows it from the ground. Hot beams cool as they age. */
function crowds({ THREE }, scene) {
  const T = { value: 0 }, yaw = { value: 0 }, col = new THREE.Color();
  // One coloured piece of a prop: glow is how much it lights itself, metal how metallic it is.
  const part = (geo, color, glow = 0, metal = 1) => ({ g: geo.index ? geo.toNonIndexed() : geo, color, glow, metal });
  const merge = (parts) => {
    const n = parts.reduce((a, p) => a + p.g.attributes.position.count, 0), P = new Float32Array(n * 3), N = new Float32Array(n * 3), C = new Float32Array(n * 3), M = new Float32Array(n * 2); let o = 0;
    for (const { g, color, glow, metal } of parts) { P.set(g.attributes.position.array, o * 3); N.set(g.attributes.normal.array, o * 3); col.set(color); for (let i = 0; i < g.attributes.position.count; i++, o++) { col.toArray(C, o * 3); M[o * 2] = glow; M[o * 2 + 1] = metal; } }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("normal", new THREE.BufferAttribute(N, 3)); g.setAttribute("color", new THREE.BufferAttribute(C, 3)); g.setAttribute("aM", new THREE.BufferAttribute(M, 2)); return g;
  };
  const GROW = {
    plain: "", pop: "float g=clamp(age/.42,0.,1.),b=g-1.;transformed.y*=1.+2.2*b*b*b+1.2*b*b;transformed.xz*=smoothstep(0.,.16,age);",
    beam: "transformed.x=(transformed.x+5.)*smoothstep(0.,.22,age)-5.;transformed.yz*=step(0.,age);", panel: "transformed=TURN*(transformed*vec3(smoothstep(0.,.3,age),smoothstep(0.,.18,age),step(0.,age)));",
  };
  const vert = (s, kind) => {
    s.uniforms.T = T; s.uniforms.yaw = yaw;
    s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>
      attribute float born;attribute vec2 aM;uniform float T,yaw;varying vec2 vM;varying float vAge;varying vec3 vO,vON;vec3 objectN(vec3 n){return n;}
      mat3 turn(){float a=sin(yaw),b=cos(yaw);return mat3(b,0.,-a,0.,1.,0.,a,0.,b)*mat3(1.,0.,0.,0.,.8776,-.4794,0.,.4794,.8776);}`)
      .replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\n" + (kind === "panel" ? "objectNormal=turn()*objectNormal;" : ""))
      .replace("#include <begin_vertex>", `#include <begin_vertex>\nfloat age=T-born;vAge=age;vM=aM;vO=position;vON=objectN(normal);${GROW[kind].replace("TURN", "turn()")}`);
  };
  const crowd = (kind, parts, list, shadow = true) => {
    const geo = merge(parts), n = list.length, born = new Float32Array(n), d = new THREE.Object3D();
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: kind === "panel" ? 0.55 : 0.6, metalness: 0.28 });
    mat.onBeforeCompile = (s) => {
      vert(s, kind); s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
      varying vec2 vM;varying float vAge;varying vec3 vO,vON;
      float ph(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}`)
        // Plates with dark seams, each a slightly different grey, streaked, and dusty near the ground. Seams fade out before they are too fine to draw.
        .replace("#include <color_fragment>", `#include <color_fragment>
        float plate=.5;if(vM.x<.05){vec3 an=abs(vON);vec2 pq=an.y>.6?vO.xz:(an.x>an.z?vO.zy:vO.xy),g=pq/vec2(3.4,1.5);g.x+=.5*mod(floor(g.y),2.);vec2 w=fwidth(g),e=abs(fract(g)-.5);float near=1.-smoothstep(.18,.6,max(w.x,w.y));
          vec2 ln=smoothstep(.5-.012-w,vec2(.494),e);plate=ph(floor(g)+7.);float st=ph(vec2(floor(pq.x*5.),3.));diffuseColor.rgb*=(1.-.34*max(ln.x,ln.y)*near)*mix(1.,.9+.16*plate,near)*(1.-.1*st*near);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.17,.155,.14),.75*smoothstep(3.2,-.2,vO.y+.5*plate));}`)
        .replace("#include <roughnessmap_fragment>", "float roughnessFactor=roughness*(.75+.45*plate);")
        .replace("#include <metalnessmap_fragment>", "float metalnessFactor=metalness*vM.y;")
        .replace("#include <emissivemap_fragment>", "totalEmissiveRadiance+=vColor.rgb*vM.x;" + (kind === "beam" ? "float hot=exp(-max(0.,vAge)*4.);totalEmissiveRadiance+=mix(vec3(1.,.1,.01),vec3(1.,.5,.15),hot)*hot*1.7;" : ""));
    };
    mat.customProgramCacheKey = () => "crowd-" + kind;
    const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); depth.onBeforeCompile = (s) => vert(s, kind); depth.customProgramCacheKey = () => "crowd-depth-" + kind;
    const m = new THREE.InstancedMesh(geo, mat, n);
    list.forEach((o, i) => { d.position.set(o.x, o.y, o.z); d.rotation.y = o.r; d.scale.set(o.s, o.s * o.sy, o.s); d.updateMatrix(); m.setMatrixAt(i, d.matrix); born[i] = o.born; });
    geo.setAttribute("born", new THREE.InstancedBufferAttribute(born, 1)); m.customDepthMaterial = depth; m.castShadow = shadow; m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m;
  };
  // A real model many times over: one instanced draw for each of its parts, keeping their own materials.
  const real = (proto, list) => {
    proto.updateMatrixWorld(true); const d = new THREE.Object3D(), n = list.length, born = new THREE.InstancedBufferAttribute(Float32Array.from(list, (o) => o.born), 1);
    proto.traverseVisible((o) => {
      if (!o.isMesh || o.material.transparent) return; const geo = o.geometry.clone().applyMatrix4(o.matrixWorld), mat = o.material, before = mat.onBeforeCompile, key = "real-" + mat.type + mat.customProgramCacheKey(); geo.setAttribute("born", born);
      mat.onBeforeCompile = (s) => { before?.call(mat, s); vert(s, "pop"); }; mat.customProgramCacheKey = () => key;
      const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); depth.onBeforeCompile = (s) => vert(s, "pop"); depth.customProgramCacheKey = () => "crowd-depth-pop";
      const m = new THREE.InstancedMesh(geo, mat, n); list.forEach((q, i) => { d.position.set(q.x, q.y, q.z); d.rotation.y = q.r; d.scale.set(q.s, q.s * q.sy, q.s); d.updateMatrix(); m.setMatrixAt(i, d.matrix); }); m.customDepthMaterial = depth; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m);
    });
  };
  return { crowd, real, part, T, yaw };
}

/** Straight line 400 km long that never gets thinner than about a pixel. */
function tether({ THREE }) {
  const N = 90, p = [], ix = []; for (let i = 0; i <= N; i++) { const s = i ? 0.5 * (800000) ** (i / N) : 0; p.push(s, -1, 0, s, 1, 0); if (i < N) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix);
  const u = { D: { value: new THREE.Vector3() } };
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false,
    vertexShader: `uniform vec3 D;varying float vS,vE;void main(){vec4 a=viewMatrix*modelMatrix*vec4(0.,0.,0.,1.);vec3 d=normalize(mat3(viewMatrix)*D);vec3 q=a.xyz+d*position.x;vec3 n=normalize(cross(d,q));float w=max(.045,length(q)*.0016);vS=position.y;vE=position.x;gl_Position=projectionMatrix*vec4(q+n*w*position.y,1.);}`,
    fragmentShader: `varying float vS,vE;void main(){float e=1.-vS*vS;gl_FragColor=vec4(mix(vec3(.5,.55,.62),vec3(1.25,1.2,1.1),e),smoothstep(0.,.5,e)*(1.-.75*smoothstep(3000.,250000.,vE)));
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` }));
  o.frustumCulled = false; o.userData.set = (a, d) => { o.position.copy(a); u.D.value.copy(d); }; return o;
}

/** One curved surface: the kit's cratered ground in the middle, hills beyond, a sphere at large scale. Fine relief is in the shader. */
function ground({ THREE, moonGround, noise, fbm, smooth, realGround }) {
  const base = moonGround({ size: 900, seg: 1, seed: 3 }).heightAt, rings = 330, seg = 420, A = 1.25 * R, pos = [0, 0, 0], qs = [0, 0], ix = [];
  const h = (x, z) => {
    const d = Math.hypot(x, z); let y = d < 520 ? base(x, z) * (1 - smooth(380, 520, d)) : 0;
    if (d > 180) { const f = smooth(180, 1500, d); y += f * 150 * (fbm(x / 900 + 40, z / 900 + 40, 31, 4) - 0.44) + smooth(3000, 30000, d) * 1500 * (noise(x / 14000 + 90, z / 14000 + 90, 8) - 0.5); }
    return y;
  };
  pos[1] = h(0, 0);
  for (let i = 1; i <= rings; i++) { const s = 0.9 * ((A / 0.9 + 60) ** (i / rings) * 1) + i * 0.12, a = s / R; for (let j = 0; j < seg; j++) { const p = j / seg * Math.PI * 2, c = Math.cos(p), e = Math.sin(p), y = h(s * c, s * e), r = R + y; pos.push(r * Math.sin(a) * c, r * Math.cos(a) - R, r * Math.sin(a) * e); qs.push(s * c, s * e); } }
  for (let j = 0; j < seg; j++) ix.push(0, 1 + (j + 1) % seg, 1 + j);
  for (let i = 0; i < rings - 1; i++) for (let j = 0; j < seg; j++) { const a = 1 + i * seg + j, b = 1 + i * seg + (j + 1) % seg; ix.push(a, b, a + seg, b, b + seg, a + seg); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("q", new THREE.Float32BufferAttribute(qs, 2)); g.setIndex(ix); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), U = { town: { value: 0 }, ring: { value: new THREE.Vector3() } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nattribute vec2 q;varying vec2 vQ;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvQ=q;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
      varying vec2 vQ;uniform float town;uniform vec3 ring;float road,edge;
      float hh(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
      float nn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
      // Craters and mottling at every size, from a few pixels wide up to about a hundred times that.
      vec3 lunar(vec2 p,float px){vec2 g=vec2(0.);float al=0.;float k=max(log(px*7.)/log(2.6),.4),k0=floor(k),f=k-k0;
        for(int i=0;i<6;i++){float L=pow(2.6,k0+float(i));if(L>90000.)break;float w=i==0?1.-f:(i==5?f:1.);if(L<60.)w*=.4+.6*smoothstep(4.,18.+L,length(p+vec2(2.,0.))+14.*(nn(p*.13)-.5));
          vec2 u=p/L+17.3*(k0+float(i)),c=floor(u);
          for(int x=-1;x<2;x++)for(int y=-1;y<2;y++){vec2 b=c+vec2(x,y);float r=hh(b+3.1);if(r<.45)continue;vec2 o=u-b-.5-.6*(vec2(hh(b),hh(b+7.7))-.5);r=.08+.36*pow((r-.45)/.55,2.5);float d=length(o)/r;if(d<1.7){float fr=.4+.6*hh(b+21.);g+=w*fr*o/(r*max(d,.01))*(d<1.?.62*d*smoothstep(1.03,.9,d):-.26*smoothstep(1.,1.16,d)*(1.-smoothstep(1.1,1.7,d)));al+=w*.05*fr*(1.-smoothstep(.8,1.7,d));}}
          al+=w*.085*(nn(u*1.7)-.5);}
        return vec3(g,al);}
      vec3 moonV;`)
      .replace("#include <color_fragment>", `vec2 fx=dFdx(vQ),fy=dFdy(vQ);moonV=lunar(vQ,sqrt(length(fx)*length(fy))+.15*max(length(fx),length(fy)));
        float mare=smoothstep(.42,.62,.6*nn(vQ/95000.+4.2)+.4*nn(vQ/31000.+1.7));
        float al=mix(.36,.2,mare*smoothstep(2000.,40000.,length(vQ)))+moonV.z;
        float work=(1.-smoothstep(5.,46.,length(vQ-vec2(-3.,-9.))+16.*nn(vQ*.22)));al*=1.-.2*work;
        float tr=vQ.y+6.+1.6*sin(vQ.x*.09);float ln=smoothstep(.34,.2,abs(abs(tr)-1.1))*(1.-smoothstep(120.,320.,abs(vQ.x)));al*=1.-.3*ln*(.7+.3*sin(vQ.x*9.));
        // Sintered streets on a 44 m grid, and the ground worn darker as the town spreads
        float far=length(vQ);vec2 st=abs(mod(vQ-11.+22.,44.)-22.);float sd=min(st.x,st.y),aa=.15+fwidth(vQ.x)+fwidth(vQ.y);
        float built=smoothstep(far-4.,far+14.,town)*smoothstep(26.,32.,far);road=built*(1.-smoothstep(3.4,3.4+aa,sd));edge=built*(1.-smoothstep(.12,.12+aa,abs(sd-3.55)));
        al=mix(al,al*.82,built*.7);al=mix(al,.09,road*.9);al=mix(al,.5,edge*.5/(1.+aa));moonV.xy*=1.-.9*road-.35*built*(1.-road);
        // The wave of work leaving the pad
        float rr=(far-ring.x)/ring.z;al*=1.+.9*ring.y*exp(-rr*rr);
        diffuseColor.rgb=vec3(1.,.98,.95)*max(al,.05);`)
      .replace("#include <normal_fragment_maps>", `normal=normalize(normal-(viewMatrix*vec4(moonV.x,0.,moonV.y,0.)).xyz);`);
  };
  realGround(m, R); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; o.userData.heightAt = h; o.userData.uniforms = U; return o;
}
