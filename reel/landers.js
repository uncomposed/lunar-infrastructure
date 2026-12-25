// The landers of the base, shared by the shots that show it. Three came early and stay for good. The two pads
// by the plant are for newer ones, which refill with lunar oxygen for their own next trip and fly again.
// Every lander arrives with an orange pod on its roof, swings it down to the ground, and leaves without it.
import * as THREE from "three";
import { PAL, lerp, clamp, smooth, glow, lit, std, mesh, particles, lander, cargoPod } from "./kit.js";
export const STAY = [[44, -48], [30, -62], [62, -36]], REFILL = [[6, -42], [24, -37]], PADS = [...STAY, ...REFILL];
/** Height of a pod's middle: on a lander's roof, and on the ground. */
export const ROOF = 7.45, FLOOR = 1.1;
/** The first pod, which held the plant, stands beside it. */
const FIRST_POD = [-2.5, -19];
export const nearPad = (x, z, d = 5.5) => PADS.some(([a, b]) => Math.hypot(x - a, z - b) < d);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), SEG = 120, RAD = 8, PULSE = 7, Y = V(0, 1, 0);

/** plan: one list per pad of visits { down, up, fill: [from, to] }. A visit with down below zero is already standing there. */
export function landers(scene, H, plan, source = [-3.5, -20]) {
  const d = new THREE.Object3D(), tan = V(), steel = std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 });
  const lamps = REFILL.flatMap(([x, z]) => Array.from({ length: 10 }, (_, i) => [x + 5.4 * Math.cos(i * Math.PI / 5), z + 5.4 * Math.sin(i * Math.PI / 5)]));
  const lampMesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.07, 0.1, 0.26, 8), lit(PAL.power, 1.7), lamps.length); lamps.forEach(([x, z], i) => { d.position.set(x, H(x, z) + 0.12, z); d.updateMatrix(); lampMesh.setMatrixAt(i, d.matrix); }); lampMesh.frustumCulled = false; scene.add(lampMesh);
  const ships = PADS.map(([x, z], n) => {
    const g = H(x, z), ship = lander(), s = { ship, x, z, g, plan: plan[n] }; ship.rotation.y = n * 1.3; scene.add(ship); for (const o of ship.children) if (o.isSprite) o.scale.setScalar(2.2);
    if (n < STAY.length) return s;
    // Its oxygen level is a blue band that rises round the tanks. The hose comes from the plant.
    s.band = new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.12, 1, 8, 1, true).translate(0, 0.5, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(PAL.oxygen).multiplyScalar(0.75), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: 2 }));
    s.halo = glow(PAL.oxygen, 8, 0.2); s.band.position.y = 2.15; s.halo.position.y = 3; ship.add(s.band, s.halo);
    const [sx, sz] = source, a = Math.atan2(sz - z, sx - x), side = (R, h) => V(x + R * Math.cos(a), g + h, z + R * Math.sin(a)), at = (u, off) => { const px = lerp(sx, x, u) + off * Math.sin(a), pz = lerp(sz, z, u) - off * Math.cos(a); return V(px, H(px, pz) + 0.18, pz); };
    const path = new THREE.CatmullRomCurve3([at(0, 0).setY(H(sx, sz) + 0.9), at(0.12, 0.3), at(0.45, 1.6), at(0.75, -0.8), side(3.6, 0.25), side(2.05, 2.4)], false, "centripetal");
    const geo = new THREE.TubeGeometry(path, SEG, 0.14, RAD); s.hose = mesh(geo, steel); s.hose.frustumCulled = false; scene.add(s.hose);
    return Object.assign(s, { hp: geo.attributes.position, rest: geo.attributes.position.array.slice(), pts: path.getSpacedPoints(SEG), out: side(3.9, 0.15) });
  });
  const pulses = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.22, 0.22, 1.1, 10), lit(PAL.oxygen, 1.7), PULSE * REFILL.length); pulses.frustumCulled = false; scene.add(pulses);
  const events = ships.flatMap((s, n) => s.plan.flatMap((v) => [...(v.down > 0 ? [[n, v.down - 0.35]] : []), ...(v.up < 90 ? [[n, v.up]] : [])]));
  const dust = events.length ? particles(400 * events.length, 0xb5b0a8, 0.3, { seed: 23, opacity: 0.4 }) : null; if (dust) scene.add(dust);
  // Cargo: one pod a visit, with the small crane that sets it down.
  const cargo = [], beam = std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 }); { const [x, z] = FIRST_POD, o = cargoPod(); o.position.set(x, H(x, z) + FLOOR, z); o.rotation.y = 0.5; scene.add(o); cargo.push({ o }); }
  ships.forEach((s, n) => s.plan.forEach((v, i) => {
    const o = cargoPod(), arm = mesh(new THREE.BoxGeometry(1, 0.16, 0.16), beam), line = mesh(new THREE.CylinderGeometry(0.035, 0.035, 1, 6), beam), a = [2.2, 0.75, 1.5, 1.35, 1.35][n] + i * 0.55, x = s.x + 4.5 * Math.cos(a), z = s.z + 4.5 * Math.sin(a);
    arm.rotation.y = -a; o.rotation.y = a; scene.add(o, arm, line); cargo.push({ o, arm, line, s, v, a, floor: H(x, z) + FLOOR });
  }));
  let now = 0;
  const blow = (i, a, b, c, o) => { const [n, at] = events[i % events.length], s = now - at - c * 0.5, p = ships[n], q = a * 6.283, R = 1.5 + (6 + 16 * b) * s; o.set(p.x + R * Math.cos(q), p.g + 0.1 + 1.6 * c * s, p.z + R * Math.sin(q)); return s > 0 && s < 0.7 ? 0.7 * (1 - s / 0.7) : 0; };
  return (t, seen = true) => {
    now = t; if (dust) dust.userData.update(blow); lampMesh.visible = seen;
    ships.forEach((s, n) => {
      const v = s.plan.find((q) => t < q.up + 2) ?? s.plan.at(-1); let h = 1e4, k = 0;
      if (v) { const a = v.down - t, b = t - v.up; if (a > 0) { if (a < 1.8) { h = 14 * a * a + 3 * a; k = 0.9; } } else if (b < 0) h = 0; else if (b < 2) { h = 9 * b * b + 4 * b ** 3; k = 1; } }
      s.ship.visible = seen && h < 5000; s.ship.position.set(s.x + 0.12 * h, s.g + h, s.z - 0.1 * h); s.ship.userData.engine(k * (0.92 + 0.08 * Math.sin(t * 71 + n)));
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
      const w = t - v.down, out = 4.5 * smooth(0.25, 0.7, w), y = lerp(s.g + ROOF + 0.25 * smooth(0.1, 0.3, w), floor, smooth(0.65, 1.3, w)), hook = s.g + ROOF + 2.4, busy = seen && w > 0.1 && w < 1.6;
      if (w < 0) { o.visible = seen && s.ship.visible && t > v.down - 2; o.position.copy(s.ship.position); o.position.y += ROOF; } else o.position.set(s.x + out * Math.cos(a), y, s.z + out * Math.sin(a));
      arm.visible = line.visible = busy; if (!busy) continue;
      arm.scale.x = Math.max(0.3, out); arm.position.set(s.x + out / 2 * Math.cos(a), hook, s.z + out / 2 * Math.sin(a)); line.scale.y = hook - y - 1.6; line.position.set(o.position.x, (hook + y + 1.6) / 2, o.position.z);
    }
    pulses.instanceMatrix.needsUpdate = true; d.quaternion.identity(); d.scale.setScalar(1);
  };
}
