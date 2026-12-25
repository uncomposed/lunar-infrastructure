// The landers of the base, shared by the shots that show it. Three came early and stay for good. The two pads
// by the plant are for newer ones, which refill with lunar oxygen for their own next trip and fly again.
// When each comes and goes is in ledger.js. Every lander arrives with an orange pod on its roof, swings it down to the ground, and leaves without it.
import * as THREE from "three";
import { PAL, lerp, clamp, smooth, glow, lit, std, mesh, particles, lander, cargoPod, rover, digger, shelter, boulder, plant as makePlant, panel, strut, rng } from "./kit.js";
import { STAY, REFILL, PADS, VISITS, UNLOAD, landerId, podId, SITE } from "./ledger.js";
export { STAY, PADS };
/** Height of a pod's middle: on a lander's roof, and on the ground. */
export const ROOF = 7.45, FLOOR = 1.1;
/** The first pod, which held the plant, stands beside it. */
const FIRST_POD = [-2.5, -19];
export const nearPad = (x, z, d = 5.5) => PADS.some(([a, b]) => Math.hypot(x - a, z - b) < d);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), SEG = 120, RAD = 8, PULSE = 7, Y = V(0, 1, 0);

/** The soil conveyor and its heap, on the plant's hopper side. Returns update(how far the belt has run). */
function feed(plant) {
  const d = new THREE.Object3D(), g = new THREE.Group(), frame = std(PAL.metal, { metalness: 0.6, roughness: 0.5 }), belt = std(0x23262c, { roughness: 0.9, metalness: 0.05 }); g.userData.fixture = g.userData.card = "belt"; plant.add(g);
  const A = V(-10, 0.6, 0), B = V(-4.7, 6.3, 0), span = V().subVectors(B, A), len = span.length(), at = (u, z, y = 0) => V(A.x + span.x * u, A.y + span.y * u + y, z);
  const bed = mesh(new THREE.BoxGeometry(len, 0.1, 1.15), belt); bed.position.copy(at(0.5, 0)); bed.rotation.z = Math.atan2(span.y, span.x); g.add(bed);
  // A trussed boom: two side rails with a lower chord and lacing, rollers under the belt, a pair of legs, drums at each end.
  const bars = [], bar = (a, b, r) => bars.push([a, b, r]);
  for (const z of [-0.68, 0.68]) { bar(at(0, z, 0.12), at(1, z, 0.12), 0.07); bar(at(0.05, z, -0.55), at(0.97, z, -0.55), 0.05); for (let i = 0; i < 12; i++) bar(at(i / 12, z, i % 2 ? 0.12 : -0.5), at((i + 1) / 12, z, i % 2 ? -0.5 : 0.12), 0.028); for (const u of [0.35, 0.7]) bar(V(at(u, 0).x - 0.5, 0, z * 1.8), at(u, z, -0.5), 0.07), bar(V(at(u, 0).x + 0.6, 0, z * 1.8), at(u, z, -0.5), 0.05); }
  for (let i = 0; i <= 14; i++) bar(at(i / 14, -0.68, -0.09), at(i / 14, 0.68, -0.09), 0.05); bar(at(0, -0.72), at(0, 0.72), 0.26); bar(at(1, -0.72), at(1, 0.72), 0.26);
  const rods = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 10), frame, bars.length), w = V(); bars.forEach(([a, b, r], i) => { w.subVectors(b, a); d.position.addVectors(a, b).multiplyScalar(0.5); d.scale.set(r, w.length(), r); d.quaternion.setFromUnitVectors(Y, w.normalize()); d.updateMatrix(); rods.setMatrixAt(i, d.matrix); }); rods.castShadow = rods.receiveShadow = true; rods.frustumCulled = false; g.add(rods);
  const soil = std(0x5d564e, { roughness: 1, metalness: 0 }), clod = boulder(1, 8), N = 420, r = rng(31), R = Array.from({ length: N }, () => [r(), r(), r()]), clods = new THREE.InstancedMesh(clod, soil, N), heap = new THREE.InstancedMesh(clod, soil, 700);
  for (const m of [clods, heap]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; g.add(m); }
  for (let i = 0; i < 700; i++) { const a = r() * 6.2832, q = Math.sqrt(r()) * 2.3, s = 0.06 + 0.24 * r() ** 3; d.position.set(-10.9 + q * Math.cos(a), Math.max(0.03, (2.1 - q) * 0.6 * (0.6 + 0.4 * r())), q * Math.sin(a)); d.rotation.set(r() * 6, r() * 6, 0); d.scale.setScalar(s); d.updateMatrix(); heap.setMatrixAt(i, d.matrix); }
  return (run) => {
    for (let i = 0; i < N; i++) {
      const [a, b, c] = R[i], u = ((i / N + run * 0.24) % 1) * 1.14;
      if (u < 1) d.position.copy(at(u, (a - 0.5) * 0.86, 0.08 + 0.08 * b)); else { const f = (u - 1) / 0.14; d.position.set(lerp(B.x, -3.6 + (b - 0.5), f), B.y + 0.22 + 0.5 * f - 2 * f * f, (a - 0.5) * (0.8 + f)); }
      d.rotation.set(b * 6 + u * 3, c * 6, 0); d.scale.setScalar(0.06 + 0.13 * c * c); d.updateMatrix(); clods.setMatrixAt(i, d.matrix);
    }
    clods.instanceMatrix.needsUpdate = true;
  };
}
/** Everything that stands at the base from the first year on, built in this one place so that no shot can leave a piece out:
 *  the plant with its conveyor, two panels, two diggers, a rover on its rounds, a shelter. Returns { plant, panels, update(film time, belt run) }. */
export function base(scene, H) {
  const put = (name, o) => { const p = SITE[name]; o.userData.fixture = name; if (p) o.position.set(p[0], H(...p), p[1]); scene.add(o); return o; };
  const plant = put("plant", makePlant()), run = feed(plant), panels = [put("panel-1", panel()), put("panel-2", panel())], home = put("shelter", shelter()), car = put("rover", rover()), dig = [put("digger-1", digger()), put("digger-2", digger())];
  plant.rotation.y = 0.35; for (const p of panels) p.rotation.y = -0.7;
  const tilt = V(), lean = new THREE.Quaternion(), spin = new THREE.Quaternion();
  const stand = (o, x, z, a, e = 0.9) => { o.position.set(x, H(x, z), z); tilt.set(H(x - e, z) - H(x + e, z), 2 * e, H(x, z - e) - H(x, z + e)).normalize(); o.quaternion.copy(lean.setFromUnitVectors(Y, tilt)).multiply(spin.setFromAxisAngle(Y, a)); };
  stand(home, ...SITE.shelter, 0.25, 2.5);
  return { plant, panels, update(t, belt = t) {
    run(belt);
    // Diggers: slow loops across the pit beside the heap, half a loop apart.
    dig.forEach((o, i) => { const u = (t * 0.03 + i * 0.5) * 2 * Math.PI, z = -8.5 - i * 6; stand(o, -25.5 + 3.2 * Math.cos(u), z + 1.6 * Math.sin(u), Math.atan2(-3.2 * Math.sin(u), 1.6 * Math.cos(u))); });
    // Rover: a long loop between the pad and the panels, at a walking pace.
    const a = 0.9 + t * 0.045, x = 13 + 13 * Math.cos(a), z = -9.5 + 3.4 * Math.sin(a); stand(car, x, z, Math.atan2(-13 * Math.sin(a), 3.4 * Math.cos(a)), 1.6);
  } };
}
/** Returns update(film time, seen). */
export function landers(scene, H, source = [-3.5, -20]) {
  const d = new THREE.Object3D(), tan = V(), steel = std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 });
  const lamps = REFILL.flatMap(([x, z]) => Array.from({ length: 10 }, (_, i) => [x + 5.4 * Math.cos(i * Math.PI / 5), z + 5.4 * Math.sin(i * Math.PI / 5)]));
  const lampMesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.07, 0.1, 0.26, 8), lit(PAL.power, 1.7), lamps.length); lamps.forEach(([x, z], i) => { d.position.set(x, H(x, z) + 0.12, z); d.updateMatrix(); lampMesh.setMatrixAt(i, d.matrix); }); lampMesh.frustumCulled = false; scene.add(lampMesh);
  const ships = PADS.map(([x, z], n) => {
    const g = H(x, z), ship = lander(), s = { ship, x, z, g, plan: VISITS[n] }; ship.rotation.y = n * 1.3; scene.add(ship); for (const o of ship.children) if (o.isSprite) o.scale.setScalar(2.2);
    if (n < STAY.length) return s;
    // Its oxygen level is a blue band that rises round the tanks. The hose comes from the plant.
    s.band = new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.12, 1, 8, 1, true).translate(0, 0.5, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(PAL.oxygen).multiplyScalar(0.75), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: 2 }));
    // Landers that fly again wear blue: a painted collar and four oxygen bottles.
    const paint = std(0x1f86d8, { roughness: 0.4, metalness: 0.1 }); for (const [y, r] of [[4.02, 1.97], [5.5, 1.56]]) { const c = mesh(new THREE.CylinderGeometry(r, r, 0.3, 8), paint); c.position.y = y; c.rotation.y = Math.PI / 8; ship.add(c); }
    for (let i = 0; i < 4; i++) { const b = mesh(new THREE.CapsuleGeometry(0.34, 1.0, 6, 16), paint), q = (i + 0.5) * Math.PI / 2 + Math.PI / 4; b.position.set(2.0 * Math.cos(q), 4.75, 2.0 * Math.sin(q)); ship.add(b); }
    s.halo = glow(PAL.oxygen, 8, 0.2); s.band.position.y = 2.15; s.halo.position.y = 3; ship.add(s.band, s.halo);
    const [sx, sz] = source, a = Math.atan2(sz - z, sx - x), side = (R, h) => V(x + R * Math.cos(a), g + h, z + R * Math.sin(a)), at = (u, off) => { const px = lerp(sx, x, u) + off * Math.sin(a), pz = lerp(sz, z, u) - off * Math.cos(a); return V(px, H(px, pz) + 0.18, pz); };
    const path = new THREE.CatmullRomCurve3([at(0, 0).setY(H(sx, sz) + 0.9), at(0.12, 0.3), at(0.45, 1.6), at(0.75, -0.8), side(3.6, 0.25), side(2.05, 2.4)], false, "centripetal");
    const geo = new THREE.TubeGeometry(path, SEG, 0.14, RAD); s.hose = mesh(geo, steel); s.hose.userData.card = "hose"; s.hose.frustumCulled = false; scene.add(s.hose);
    return Object.assign(s, { hp: geo.attributes.position, rest: geo.attributes.position.array.slice(), pts: path.getSpacedPoints(SEG), out: side(3.9, 0.15) });
  });
  const pulses = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.22, 0.22, 1.1, 10), lit(PAL.oxygen, 1.7), PULSE * REFILL.length); pulses.frustumCulled = false; scene.add(pulses);
  const events = ships.flatMap((s, n) => s.plan.flatMap((v) => [...(v.down > 0 ? [[n, v.down - 0.35]] : []), ...(v.up < 900 ? [[n, v.up]] : [])]));
  const dust = events.length ? particles(400 * events.length, 0xb5b0a8, 0.3, { seed: 23, opacity: 0.4 }) : null; if (dust) scene.add(dust);
  // Cargo: one pod a visit, with the small crane that sets it down.
  const cargo = [], beam = std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 });
  ships.forEach((s, n) => s.plan.forEach((v, i) => {
    if (!n) { const [x, z] = FIRST_POD, o = cargoPod(podId(0, 0)); o.position.set(x, H(x, z) + FLOOR, z); o.rotation.y = 0.5; scene.add(o); cargo.push({ o }); return; }
    const o = cargoPod(podId(n, i)), arm = mesh(new THREE.BoxGeometry(1, 0.16, 0.16), beam), line = mesh(new THREE.CylinderGeometry(0.035, 0.035, 1, 6), beam), a = [0, 0.75, 1.5, 1.35, 1.35][n] + i * 0.55, x = s.x + 4.5 * Math.cos(a), z = s.z + 4.5 * Math.sin(a);
    arm.rotation.y = -a; o.rotation.y = a; scene.add(o, arm, line); cargo.push({ o, arm, line, s, v, a, floor: H(x, z) + FLOOR });
  }));
  let now = 0;
  const blow = (i, a, b, c, o) => { const [n, at] = events[i % events.length], s = now - at - c * 0.5, p = ships[n], q = a * 6.283, R = 1.5 + (6 + 16 * b) * s; o.set(p.x + R * Math.cos(q), p.g + 0.1 + 1.6 * c * s, p.z + R * Math.sin(q)); return s > 0 && s < 0.7 ? 0.7 * (1 - s / 0.7) : 0; };
  return (t, seen = true) => {
    now = t; if (dust) dust.userData.update(blow); lampMesh.visible = seen;
    ships.forEach((s, n) => {
      const v = s.plan.find((q) => t < q.up + 2) ?? s.plan.at(-1); let h = 1e4, k = 0;
      if (v) { const a = v.down - t, b = t - v.up; if (a > 0) { if (a < 1.8) { h = 14 * a * a + 3 * a; k = 0.9; } } else if (b < 0) h = 0; else if (b < 2) { h = 9 * b * b + 4 * b ** 3; k = 1; } }
      if (v) s.ship.userData.is = landerId(n, s.plan.indexOf(v)); s.ship.visible = seen && h < 5000; s.ship.position.set(s.x + 0.12 * h, s.g + h, s.z - 0.1 * h); s.ship.userData.engine(k * (0.92 + 0.08 * Math.sin(t * 71 + n)));
      if (!s.band) return;
      const [f0, f1] = v?.fill ?? [1e9, 2e9], level = 0.12 + 0.88 * smooth(f0, f1, t); s.band.scale.set(1, 1.75 * level, 1); s.halo.material.opacity = 0.2 * level;
      // The hose couples just before filling and drops away after it.
      const low = 1 - Math.min(smooth(f0 - 0.4, f0 - 0.15, t), 1 - smooth(f1 + 0.05, f1 + 0.25, t)); s.hose.visible = seen;
      for (let i = 0; i <= SEG; i++) { const e = low * smooth(0.75, 1, i / SEG); for (let j = i * (RAD + 1), z = j + RAD; j <= z; j++) s.hp.setXYZ(j, s.rest[j * 3] + (s.out.x - s.pts[SEG].x) * e, s.rest[j * 3 + 1] + (s.g + 0.15 - s.pts[i].y) * e, s.rest[j * 3 + 2] + (s.out.z - s.pts[SEG].z) * e); } s.hp.needsUpdate = true;
      for (let i = 0; i < PULSE; i++) {
        const u = (t - f0 + 0.6) * 1.2 - i / PULSE, on = seen && u > 0 && t < f1, q = u % 1, j = Math.min(SEG - 1, Math.max(1, Math.floor(q * SEG)));
        if (on) { d.position.lerpVectors(s.pts[j], s.pts[j + 1], clamp(q * SEG - j)); d.quaternion.setFromUnitVectors(Y, tan.subVectors(s.pts[j + 1], s.pts[j - 1]).normalize()); d.scale.setScalar(1); } else { d.position.set(0, 0, 0); d.scale.setScalar(0); }
        d.updateMatrix(); pulses.setMatrixAt((n - STAY.length) * PULSE + i, d.matrix);
      }
    });
    for (const { o, arm, line, s, v, a, floor } of cargo) {
      o.visible = seen; if (!s) continue;
      const w = (t - v.down - UNLOAD[0]) / (UNLOAD[1] - UNLOAD[0]) * 1.2 + 0.1, out = 4.5 * smooth(0.25, 0.7, w), y = lerp(s.g + ROOF + 0.25 * smooth(0.1, 0.3, w), floor, smooth(0.65, 1.28, w)), hook = s.g + ROOF + 2.4, busy = seen && w > 0.1 && w < 1.6;
      if (t < v.down) { o.visible = seen && s.ship.visible && s.ship.userData.is === landerId(PADS.findIndex((p) => p[0] === s.x && p[1] === s.z), s.plan.indexOf(v)); /* not on the one still leaving */ o.position.copy(s.ship.position); o.position.y += ROOF; } else o.position.set(s.x + out * Math.cos(a), y, s.z + out * Math.sin(a));
      arm.visible = line.visible = busy; if (!busy) continue;
      arm.scale.x = Math.max(0.3, out); arm.position.set(s.x + out / 2 * Math.cos(a), hook, s.z + out / 2 * Math.sin(a)); line.scale.y = hook - y - 1.6; line.position.set(o.position.x, (hook + y + 1.6) / 2, o.position.z);
    }
    pulses.instanceMatrix.needsUpdate = true; d.quaternion.identity(); d.scale.setScalar(1);
  };
}
