// s05: the quiet breath at L1. The tank settles into the shuttle's bay, the tug
// folds its wings and tucks in beside it, and a soft push starts the fall to Earth.
export function create(kit) {
  const { THREE, clamp, lerp, smooth, PAL } = kit;
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), RAD = Math.PI / 180;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, 16 / 9, 0.3, 80000);
  // Azimuth 0 looks down -z, positive turns right.
  const heading = (az, el, out = V()) => out.set(Math.sin(az * RAD) * Math.cos(el * RAD), Math.sin(el * RAD), -Math.cos(az * RAD) * Math.cos(el * RAD));

  // Sun from the upper right front: wings lit, Earth about half lit.
  const { dir } = kit.sun(scene, [0.62, 0.45, 0.64], { reach: 22, fill: 0.09 });
  const stars = kit.stars(30000, 2600); scene.add(stars);
  const eDir = heading(40, -22), mDir = heading(-50, -1);
  const earth = kit.earth(520, dir); scene.add(earth);
  const moon = kit.moon(1050, dir); moon.userData.face(mDir.clone().negate(), 8, 38); /* from L1 you see the near side */ scene.add(moon);

  const ship = new THREE.Group(); scene.add(ship);
  ship.add(kit.shuttle());
  // Lean the shield toward Earth and the open bay toward the Moon.
  ship.rotation.z = 0.24;

  // The tank stands on the deck (the kit's nominal bay height would sink it through).
  const TANK = V(-1.1, 2.38, 0);
  const tank = kit.tank("tank-1"); ship.add(tank); ship.userData.is = "shuttle";
  const halo = tank.children.find((c) => c.isSprite); halo.scale.setScalar(4.2);

  // The tug is slightly reduced so the folded stack passes inside the ring.
  const S = 0.85, TUG = V(0.95, 2.47, 0.5);
  const tug = kit.tug(); tug.scale.setScalar(S); ship.add(tug);
  tug.userData.thrust(0);
  // Wing joints, so the fold can ripple from the tips inward.
  const wings = tug.children.filter((c) => c.isGroup).map((root) => {
    const s = Math.sign(root.position.x), set = [];
    for (let j = root.children.find((c) => c.isGroup); j; j = j.children.find((c) => c.isGroup)) set.push(j);
    return [s, set];
  });

  // Cradles: a saddle ring on the deck for each, with clamps that close.
  const metal = kit.std(PAL.metal, { metalness: 0.75, roughness: 0.4 }), dark = kit.std(0x2a2d33), clamps = [];
  const cradle = (x, z, r, high) => {
    const g = new THREE.Group(); g.position.set(x, 0.9, z); ship.add(g);
    g.add(kit.mesh(new THREE.TorusGeometry(r, 0.07, 8, 40).rotateX(Math.PI / 2), dark, 0, 0.07));
    for (let i = 0; i < 4; i++) {
      const a = i * Math.PI / 2 + Math.PI / 4, p = new THREE.Group(), j = new THREE.Group();
      p.position.set(r * Math.cos(a), 0, r * Math.sin(a)); p.rotation.y = -a; p.add(j); g.add(p);
      j.add(kit.mesh(new THREE.BoxGeometry(0.1, high, 0.18), metal, 0, high / 2), kit.mesh(new THREE.BoxGeometry(0.2, 0.1, 0.18), metal, -0.07, high));
      clamps.push([j, x < 0 ? 1.45 : 3.0]);
    }
  };
  cradle(TANK.x, 0, 0.98, 0.62);
  cradle(TUG.x, 0, 0.82, 0.3);

  // Latch lamps, a quiet blink as each load seats.
  const latch = [[TANK.x, 1.6], [TUG.x, 3.12]].map(([x, at]) => { const g = kit.glow(0xffffff, 1.3, 1.1); g.position.set(x, 1.1, 1.1); ship.add(g); return [g, at]; });

  // Cold gas jets on the deck rim: they blow back toward the Moon.
  const jets = [30, 150, 210, 330].map((a) => { const g = kit.glow(0xdfe8f5, 1, 0.9); g.position.set(3.9 * Math.cos(a * RAD), 1.0, 3.9 * Math.sin(a * RAD)); ship.add(g); return g; });
  const gas = kit.particles(360, 0xc8d2e0, 0.3, { opacity: 0.45, additive: true }); ship.add(gas);
  let now = 0;
  const puff = (i, a, b, c, out) => {
    const j = jets[i % 4].position, age = (now - 3.2 - c * 0.55), k = Math.max(0, age);
    out.set(j.x + (a - 0.5) * 2.4 * k, j.y + (3 + 4 * b) * k, j.z + (b - 0.5) * 2.4 * k);
    return age < 0 ? 0 : 0.8 * Math.max(0, 1 - age / 0.5);
  };

  const target = V(), view = V(), away = V();

  function update(t) {
    now = t;
    // Tank: the last metre into the cradle, easing to rest.
    const seat = 1 - smooth(-0.9, 1.6, t);
    tank.position.set(TANK.x, TANK.y + 2.6 * seat, TANK.z);
    tank.rotation.y = 0.5 * seat;

    // Wings: tips first, then the whole stack swings back.
    for (const [s, set] of wings) {
      for (let i = 1; i < set.length; i++) { const at = 0.6 + (set.length - 1 - i) * 0.15; set[i].rotation.y = (i % 2 ? 1 : -1) * Math.PI * 0.985 * smooth(at, at + 0.75, t); }
      set[0].rotation.y = s * Math.PI / 2 * smooth(1.35, 2.25, t);
    }
    // Slide down only once the wings are narrow enough to clear the ring.
    const sink = smooth(1.5, 3.15, t);
    tug.position.set(TUG.x, lerp(8.5, TUG.y, sink) + 0.12 * Math.sin(t * 1.3) * (1 - sink), TUG.z);

    for (const [j, at] of clamps) j.rotation.z = -0.6 * (1 - smooth(at - 0.25, at + 0.1, t));
    for (const [g, at] of latch) { const k = t > at ? Math.exp(-(t - at) * 6) : 0; g.material.opacity = k; g.visible = k > 0.02; }

    // The push: gentle, still gathering speed as the shot ends.
    const go = clamp((t - 3.25) / 0.75);
    ship.position.copy(eDir).multiplyScalar(8 * go * go);
    const puffing = smooth(3.2, 3.3, t) * (1 - smooth(3.55, 3.9, t));
    for (const g of jets) { g.visible = puffing > 0.01; g.material.opacity = puffing; g.scale.setScalar(0.6 + 1.1 * puffing); }
    gas.userData.update(puff);

    // Camera: one slow drift round, from the Moon side to the Earth side.
    const u = 0.3 * (t / 4) + 0.7 * smooth(0, 4, t), az = lerp(-19, 20, u), el = lerp(-11, -18, u);
    const close = smooth(0.7, 3.1, t), dist = lerp(27, 18, close);
    target.set(0, lerp(5.3, 2.5, close), 0).addScaledVector(away.copy(ship.position), 0.3);
    heading(az, el, view);
    camera.position.copy(target).addScaledVector(view, -dist);
    camera.lookAt(target);

    stars.position.copy(camera.position);
    earth.position.copy(camera.position).addScaledVector(eDir, 4600); earth.userData.drift = t * 0.003;
    moon.position.copy(camera.position).addScaledVector(mDir, 2600);
  }
  return { scene, camera, update, bloom: 0.55 };
}
