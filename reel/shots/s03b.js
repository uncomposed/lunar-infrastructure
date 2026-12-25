// s03b: more landers come and stay, lunar oxygen refills them, and they start to fly back and forth.
import { ground } from "./s03.js";
const FILL = [2.0, 2.75]; // when the oxygen runs
// Each lander's life: [touchdown time, lift-off time]. A touchdown at -1 means it was already standing there.
const FLIGHTS = [[[-1, 2.95], [4.75, 99]], [[0.75, 3.85]], [[1.25, 99]], [[1.7, 3.4]]];

export function create(kit) {
  const { THREE, PAL, clamp, lerp, smooth, PADS } = kit, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, 16 / 9, 0.3, 2e6);
  const { light, fill, dir } = kit.sun(scene, undefined, { reach: 40, fill: 0.07 });
  light.shadow.mapSize.set(4096, 4096); light.target.position.set(59, 0, -51); light.position.copy(light.target.position).addScaledVector(dir, 220); light.shadow.camera.far = 500; light.shadow.normalBias = 0.05;
  const stars = kit.stars(1.2e6), earth = kit.earth(100, dir); scene.add(stars, earth);
  const land = ground(kit), H = land.userData.heightAt, d = new THREE.Object3D(); scene.add(land);
  const add = (o, x, y, z) => { o.position.set(x, y, z); scene.add(o); return o; };

  // Rocks, clear of the pads, and a ring of lamps round each one
  const r = kit.rng(57), clear = (x, z) => PADS.every(([a, b]) => Math.hypot(x - a, z - b) > 6.5) && Math.hypot(x - 57, z + 51) > 5, list = [], lamps = [];
  while (list.length < 260) { const x = 20 + 80 * r(), z = -110 + 100 * r(), s = 0.06 + 0.8 * r() ** 7, a = r() * 6; if (clear(x, z)) list.push([x, z, s, a]); }
  for (const [x, z] of PADS) for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5; lamps.push([x + 5.6 * Math.cos(a), z + 5.6 * Math.sin(a), 1, 0]); }
  const rock = new THREE.IcosahedronGeometry(1, 1), rp = rock.attributes.position;
  for (let i = 0; i < rp.count; i++) { const f = 0.75 + 0.5 * kit.noise(rp.getX(i) * 2 + 9, rp.getY(i) * 2 + rp.getZ(i) * 3 + 9, 4); rp.setXYZ(i, rp.getX(i) * f, rp.getY(i) * f * 0.7, rp.getZ(i) * f); } rock.computeVertexNormals();
  const inst = (geo, mat, all, up, shadow) => { const m = new THREE.InstancedMesh(geo, mat, all.length); all.forEach(([x, z, s, a], i) => { d.position.set(x, H(x, z) + up * s, z); d.rotation.set(0, a, 0); d.scale.setScalar(s); d.updateMatrix(); m.setMatrixAt(i, d.matrix); }); m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; scene.add(m); };
  inst(rock, kit.std(0x77736d, { roughness: 1, metalness: 0, flatShading: true }), list, 0.15, true);
  inst(new THREE.CylinderGeometry(0.06, 0.09, 0.22, 8), kit.lit(PAL.power, 1.7), lamps, 0.1, false);

  // Oxygen store in the middle, with a hose to every pad
  const store = [[55.6, -51.6], [58.4, -50.4]].map(([x, z]) => { const t = add(kit.tank(), x, H(x, z) + 1.49, z); return t; });
  const SEG = 90, RAD = 8, Y = V(0, 1, 0), tan = V(), steel = kit.std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 });
  const ships = PADS.map(([x, z], n) => {
    const g = H(x, z), ship = add(kit.lander(), x, g, z), from = store[n === 1 || n === 3 ? 1 : 0].position, a = Math.atan2(from.z - z, from.x - x), side = (R, h) => V(x + R * Math.cos(a), g + h, z + R * Math.sin(a));
    for (const o of ship.children) if (o.isSprite) o.scale.setScalar(2.2);
    // Its oxygen level, a blue band that rises round the tanks
    const band = new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.12, 1, 8, 1, true).translate(0, 0.5, 0).rotateY(0), new THREE.MeshBasicMaterial({ color: new THREE.Color(PAL.oxygen).multiplyScalar(0.75), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: 2 })), halo = kit.glow(PAL.oxygen, 8, 0.3);
    band.position.y = 2.15; halo.position.y = 3; ship.add(band, halo);
    const mid = V().lerpVectors(from, side(0, 0), 0.5), path = new THREE.CatmullRomCurve3([V(lerp(from.x, x, 0.08), g + 0.7, lerp(from.z, z, 0.08)), V(mid.x + 0.9, H(mid.x + 0.9, mid.z) + 0.2, mid.z + 0.7), side(3.4, 0.3), side(2.05, 2.4)], false, "centripetal");
    const geo = new THREE.TubeGeometry(path, SEG, 0.13, RAD), hose = kit.mesh(geo, steel); hose.frustumCulled = false; scene.add(hose);
    return { ship, x, z, g, band, halo, hose, hp: geo.attributes.position, rest: geo.attributes.position.array.slice(), pts: path.getSpacedPoints(SEG), out: side(3.6, 0.15) };
  });
  const PULSE = 5, pulses = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.2, 0.2, 1, 10), kit.lit(PAL.oxygen, 1.7), PULSE * 4); pulses.frustumCulled = false; scene.add(pulses);
  // Dust thrown out low and flat by every engine
  const dust = kit.particles(2400, 0xb5b0a8, 0.3, { seed: 23, opacity: 0.4 }); scene.add(dust);
  let now = 0;
  const events = FLIGHTS.flatMap((f, n) => f.flatMap(([down, up]) => [...(down > 0 ? [[n, down - 0.35]] : []), ...(up < 9 ? [[n, up]] : [])]));
  const blow = (i, a, b, c, o) => { const [n, at] = events[i % events.length], s = now - at - c * 0.5, p = ships[n], q = a * 6.283, v = 6 + 16 * b, R = 1.5 + v * s; o.set(p.x + R * Math.cos(q), p.g + 0.1 + 1.6 * c * s, p.z + R * Math.sin(q)); return s > 0 && s < 0.7 ? 0.7 * (1 - s / 0.7) : 0; };

  // Height above the pad, engine power, and whether it is standing
  const fly = (f, t) => {
    for (const [down, up] of f) {
      if (t < down) { const s = down - t; if (s < 1.6) return [16 * s * s + 3 * s, 0.9]; return [1e4, 0]; }
      if (t < up) return [0, 0]; const s = t - up; if (s < 1.75) return [11 * s * s + 4 * s ** 3, 1];
    }
    return [1e4, 0];
  };
  const p0 = V(46, 4.2, -15), p1 = V(41, 6.5, -11), l0 = V(59, 5.5, -51), l1 = V(59.5, 11, -52), look = V(), eDir = V(0.62, 0.3, -1).normalize();

  return { scene, camera, bloom: 0.22, update(t) {
    now = t; fill.intensity = 0.28;
    ships.forEach((s, n) => {
      const [h, k] = fly(FLIGHTS[n], t); s.ship.visible = h < 5000; s.ship.position.set(s.x + 0.12 * h, s.g + h, s.z - 0.1 * h); s.ship.userData.engine(k * (0.92 + 0.08 * Math.sin(t * 71 + n)));
      const back = t > 3.2 && n === 0 && t > 3.9, level = back ? 0.25 : smooth(FILL[0] + 0.12 * n, FILL[1] + 0.04 * n, t); // the returning ship has burned most of it
      s.band.visible = s.halo.visible = level > 0.005; s.band.scale.set(1, 1.75 * level, 1); s.halo.material.opacity = 0.22 * level;
      // The hose lets go and drops just before lift-off; it is only coupled once the ship is down.
      const down = FLIGHTS[n][0][0], w = Math.min(smooth(down + 0.05, down + 0.25, t), 1 - smooth(FILL[1] + 0.05, FILL[1] + 0.18, t)), low = 1 - w;
      for (let i = 0; i <= SEG; i++) { const e = smooth(0.62, 1, i / SEG), k = low * e; for (let j = i * (RAD + 1), z = j + RAD; j <= z; j++) s.hp.setXYZ(j, s.rest[j * 3] + (s.out.x - s.pts[SEG].x) * k, lerp(s.rest[j * 3 + 1], s.rest[j * 3 + 1] - s.pts[i].y + s.g + 0.15, k), s.rest[j * 3 + 2] + (s.out.z - s.pts[SEG].z) * k); } s.hp.needsUpdate = true;
      for (let i = 0; i < PULSE; i++) {
        const u = ((t - FILL[0] + 0.25) * 1.7 - i / PULSE), on = u > 0 && t < FILL[1], q = u % 1, j = Math.min(SEG - 1, Math.max(1, Math.floor(q * SEG)));
        if (on) { d.position.lerpVectors(s.pts[j], s.pts[j + 1], clamp(q * SEG - j)); d.quaternion.setFromUnitVectors(Y, tan.subVectors(s.pts[j + 1], s.pts[j - 1]).normalize()); d.scale.setScalar(1); } else d.scale.setScalar(0);
        d.updateMatrix(); pulses.setMatrixAt(n * PULSE + i, d.matrix);
      }
    });
    pulses.instanceMatrix.needsUpdate = true; dust.userData.update(blow);
    const e = smooth(0, 5, t); camera.position.lerpVectors(p0, p1, e); camera.lookAt(look.lerpVectors(l0, l1, smooth(2.4, 4.4, t)));
    const shake = 0.012 * (smooth(2.9, 3.1, t) * (1 - smooth(4, 4.6, t))); camera.rotation.z += shake * 0.3 * Math.sin(t * 29); camera.rotation.x += shake * 0.3 * Math.sin(t * 37);
    stars.position.copy(camera.position); earth.position.copy(camera.position).addScaledVector(eDir, 2900); earth.userData.drift = t * 0.004;
  } };
}
