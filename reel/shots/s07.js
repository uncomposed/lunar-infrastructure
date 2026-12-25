// s07: the tug leaves low orbit with cargo, the camera pulls back until the whole system is one closed loop.
// LOOP holds the diagram in its own units (Earth radius 10, x right, y up, z to the viewer). This shot draws it
// at U world units per diagram unit, so the metre-sized tug and the diagram share one scene and one camera move.
export const LOOP = (() => {
  const earth = { pos: [-34, 0, 0], r: 10 }, moon = { pos: [46, 0, 0], r: 4.2 }, l1 = { pos: [23, 0, 0] };
  const rotor = { pos: [37.4, 0, 0], r: 4.4, catchAngle: 2.44, touchAngle: 0, releaseAngle: -2.44 }; // turns clockwise, touches the Moon at angle 0
  const camera = { pos: [-3, -2.5, 132], target: [-3, -2.5, 0], fov: 30 };
  // The orbit plane: NEAR is the point of low orbit that faces the viewer, +x is the way the tug flies there.
  const NEAR = [0, 0.5736, 0.8192], E = earth.pos, out = [], back = [];
  const orbit = (r, a) => [E[0] + r * Math.sin(a), NEAR[1] * r * Math.cos(a), NEAR[2] * r * Math.cos(a)];
  const bez = (to, a, b, c, d, n) => { for (let i = 1; i <= n; i++) { const u = i / n, v = 1 - u; to.push([0, 1, 2].map((j) => v * v * v * a[j] + 3 * v * v * u * b[j] + 3 * v * u * u * c[j] + u * u * u * d[j])); } };
  const rim = (a) => [rotor.pos[0] + rotor.r * Math.cos(a), rotor.r * Math.sin(a), 0], arc = (to, a, b, n) => { for (let i = 1; i <= n; i++) to.push(rim(a + (b - a) * i / n)); };
  // Outbound: three widening turns, over the top to L1, onto the rotor, down to the Moon.
  const leo = 11, wide = 23.5, turns = 3, N = 540, A = turns * 2 * Math.PI;
  for (let i = 0; i <= N; i++) out.push(orbit(leo + (wide - leo) * (i / N) ** 1.15, A * i / N));
  const up = [l1.pos[0], 2, 0], dn = [l1.pos[0], -2, 0], c = rim(rotor.catchAngle), f = rim(rotor.releaseAngle), tx = Math.sin(rotor.catchAngle), ty = -Math.cos(rotor.catchAngle);
  bez(out, out[N], [E[0] + 22, out[N][1] + 1.2, out[N][2]], [4, 3.2, 0], up, 110); const iL1 = out.length - 1;
  bez(out, up, [l1.pos[0] + 4.5, 1.7, 0], [c[0] - 2.6 * tx, c[1] - 2.6 * ty, 0], c, 24); const iCatch = out.length - 1;
  arc(out, rotor.catchAngle, 0, 40);
  // Inbound: up on the other side of the rotor, past L1, through the top of Earth's air, round into low orbit.
  back.push(rim(0)); arc(back, 0, rotor.releaseAngle, 40); const iRelease = back.length - 1;
  bez(back, f, [f[0] - 2.6 * tx, f[1] + 2.6 * ty, 0], [l1.pos[0] + 4.5, -1.7, 0], dn, 24); const iL1Back = back.length - 1;
  const graze = [E[0], -10.35, 0]; bez(back, dn, [4, -3.2, 0], [-19, -10.6, 0], graze, 110); const iAir = back.length - 1;
  for (let i = 1; i <= 90; i++) { // round the limb: foot, left side, then the near side of low orbit
    const u = i / 90, a = Math.PI * u, r = 10.35 + 0.65 * u, y = -Math.cos(a), lean = u > 0.5 ? 1 : 0;
    back.push([E[0] - r * Math.sin(a), r * y * (lean ? NEAR[1] : 1), r * y * (lean ? NEAR[2] : 0)]);
  }
  return { earth, moon, l1, rotor, camera, NEAR, out, back, marks: { iSpiral: N, iL1, iCatch, iRelease, iL1Back, iAir } };
})();

const U = 600; // world units (metres) per diagram unit
const T = { catch: 3.35, touch: 3.7, release: 4.05, l1Back: 4.17, air: 4.62, leo: 4.95 };

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D = (a) => V(...a).multiplyScalar(U);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.5, 1.2e6);
  const stars = k.stars(5e5); scene.add(stars);
  const { light, fill, dir } = k.sun(scene, [-0.62, 0.35, 0.7], { reach: 26, fill: 0.16 });

  const earth = k.earth(LOOP.earth.r * U, dir); earth.position.copy(D(LOOP.earth.pos)); earth.rotation.set(0.25, -1.0, 0.1); scene.add(earth);
  earth.userData.expose = 0.8;
  const moon = k.moon(LOOP.moon.r * U, dir); moon.position.copy(D(LOOP.moon.pos)); moon.rotation.y = Math.PI; scene.add(moon);

  // Local frame at the start of the loop: X the way of flight, R away from Earth, W toward the viewer.
  const X = V(1, 0, 0), R = V(...LOOP.NEAR), W = V().crossVectors(X, R), start = D(LOOP.out[0]);
  const near = new THREE.Group(); near.position.copy(start); near.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, R, W)); scene.add(near);
  const depot = station(k); depot.position.set(-10, -4.5, -9); depot.rotation.set(0.1, 0.35, 0.06); near.add(depot);

  // The tug tows the empty shuttle home, cargo riding where the tank was. The shuttle's ring faces the tug.
  const tug = k.tug(), pod = k.cargoPod("pod-tug"), ferry = k.shuttle(), bar = k.std(PAL.metal, { metalness: 0.6 }); ferry.rotation.x = Math.PI; ferry.position.y = 6.5; pod.position.y = 4.5; tug.userData.is = "tug"; tug.add(pod, ferry); scene.add(tug);
  for (let i = 0; i < 4; i++) { const a = (i + 0.5) * Math.PI / 2; tug.add(k.strut(V(0.6 * Math.cos(a), 1.75, 0.6 * Math.sin(a)), V(2.45 * Math.cos(a), 2.3, 2.45 * Math.sin(a)), 0.07, bar)); }
  const qTug = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(R, X, W.clone().negate())).multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -1));
  const jet = k.glow(0x9fd2ff, 9, 1); jet.position.y = -2.6; tug.add(jet);

  // The loop
  const pts = [...LOOP.out, ...LOOP.back.slice(1)].map(D), S = new Float64Array(pts.length); for (let i = 1; i < pts.length; i++) S[i] = S[i - 1] + pts[i].distanceTo(pts[i - 1]);
  const nOut = LOOP.out.length - 1, m = LOOP.marks, sEnd = S[S.length - 1], sMoon = S[nOut], sSpiral = S[m.iSpiral], sL1 = S[m.iL1], sCatch = S[m.iCatch], sRel = S[nOut + m.iRelease], sL1b = S[nOut + m.iL1Back], sAir = S[nOut + m.iAir];
  const line = loopLine(k, pts, S, sMoon); scene.add(line); const u = line.material.uniforms;
  const at = (s, o) => { s = clamp(s, 0, sEnd); let a = 0, b = S.length - 1; while (b - a > 1) { const c = (a + b) >> 1; if (S[c] <= s) a = c; else b = c; } return o.lerpVectors(pts[a], pts[b], (s - S[a]) / (S[b] - S[a])); };

  const spark = k.glow(0xffffff, 1, 1), halo = k.glow(0xffffff, 1, 1), air = k.glow(0xcfe6ff, 1, 1), land = k.glow(0xffffff, 1, 1); scene.add(spark, halo, air, land);
  air.position.copy(pts[nOut + m.iAir]); land.position.copy(pts[nOut]);
  const orange = new THREE.Color(PAL.cargo), blue = new THREE.Color(PAL.oxygen);

  // Rotor: a silver line with a small body at its middle and one at each end
  const rotor = new THREE.Group(), silver = k.lit(PAL.metal, 1.1), rr = LOOP.rotor.r * U; rotor.position.copy(D(LOOP.rotor.pos)); scene.add(rotor);
  rotor.add(new THREE.Mesh(new THREE.BoxGeometry(rr * 2, 0.13 * U, 0.13 * U), silver), new THREE.Mesh(new THREE.SphereGeometry(0.42 * U, 20, 14), silver)); for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.24 * U, 16, 12), silver); e.position.x = s * rr; rotor.add(e); }
  // L1: a small white ring and point
  const l1 = new THREE.Group(), white = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, toneMapped: false }); l1.position.copy(D(LOOP.l1.pos)); scene.add(l1);
  l1.add(new THREE.Mesh(new THREE.RingGeometry(1 * U, 1.2 * U, 48), white), new THREE.Mesh(new THREE.CircleGeometry(0.36 * U, 24), white));

  // Camera: distance grows by a steady factor while the aim slides from the tug to the middle of the diagram
  const c1 = D(LOOP.camera.pos), aim1 = D(LOOP.camera.target), d0 = 32, d1 = c1.distanceTo(aim1), look = new THREE.Matrix4(), Q = (from, to, up) => new THREE.Quaternion().setFromRotationMatrix(look.lookAt(from, to, up));
  const off0 = V().addScaledVector(X, 0.5).addScaledVector(R, 0.24).addScaledVector(W, 0.84).normalize(), q0 = Q(off0, V(), R), q1 = Q(c1, aim1, V(0, 1, 0));
  const pos = V(), aim = V(), back = V(), shift = V().addScaledVector(X, 0.3).addScaledVector(R, -1.1);

  // Distance flown. Grows by a steady factor at first, like the camera, then settles to a steady sweep.
  const sp = (t) => Math.log1p(Math.exp(9 * (t - 2.5))), spA = sp(0.95), spB = sp(3.1);
  const flown = (t) => {
    if (t < 0.95) return 0;
    if (t < 3.1) { const e = (sp(t) - spA) / (spB - spA); return Math.min(9 * (t - 0.95) ** 2, 9) * (1 - e) + sSpiral * e; }
    if (t < T.catch) { const e = (t - 3.1) / (T.catch - 3.1); return lerp(sSpiral, sCatch, e * lerp(1.25, 1, e)); }
    if (t < T.touch) return lerp(sCatch, sMoon, (t - T.catch) / (T.touch - T.catch));
    if (t < T.release) return lerp(sMoon, sRel, (t - T.touch) / (T.release - T.touch));
    if (t < T.l1Back) return lerp(sRel, sL1b, (t - T.release) / (T.l1Back - T.release));
    if (t < T.air) return lerp(sL1b, sAir, (t - T.l1Back) / (T.air - T.l1Back));
    if (t < T.leo) return lerp(sAir, sEnd, (t - T.air) / (T.leo - T.air));
    return lerp(0, sL1 + 0.35 * (sCatch - sL1), ((t - T.leo) / (6 - T.leo)) ** 1.1);
  };

  const mid = (a, b, k) => { const s = lerp(a, b, k); return at(s, V()).clone(); };
  return {
    marks(t) {
      if (rotor.visible) { const s = flown(t), lap = t >= T.leo, out = [["wheel", rotor.position.clone(), rr], ["l1", l1.position.clone(), 1.6 * U]];
        if (lap || s > sSpiral) out.push(["wayout", mid(sSpiral, sL1, 0.45), 2 * U]); if (lap || s > sL1b) out.push(["wayback", mid(sL1b, sAir, 0.4), 2 * U]); if (lap || s > sAir) out.push(["brake", pts[nOut + m.iAir].clone(), 2 * U]); return out; }
      return near.visible ? [["ship", depot.localToWorld(V(-12.5, 0, 0)), 3], ["depot", depot.localToWorld(V(4.6, 0, 0)), 2.4]] : [];
    },
    scene, camera, bloom: 0.2,
    update(t) {
      const s = flown(t), lap = t >= T.leo; at(s, pos);
      const g = smooth(1.25, 2.95, t), dist = d0 * (d1 / d0) ** g * (1 - 0.06 * smooth(0, 1.5, t) * (1 - g)) * (1 + 0.05 * (1 - smooth(3, 6, t)) * smooth(2.5, 2.95, t));
      const w = clamp((dist - d0) / (d1 - d0));

      // Tug: wings open, engines light, off it goes. Past a few kilometres it is only a spark.
      tug.visible = near.visible = dist < 9000; tug.position.copy(pos); tug.quaternion.copy(qTug);
      tug.userData.fold(1 - smooth(0.05, 1.05, t)); const fire = smooth(0.85, 1.1, t); tug.userData.thrust(fire * (0.93 + 0.07 * Math.sin(t * 70))); jet.material.opacity = fire * 0.55;
      light.target.position.copy(pos); light.position.copy(pos).addScaledVector(dir, 78);

      depot.userData.fill(0.3 + 0.7 * smooth(0, 1.7, t));

      // Camera
      aim.copy(start).lerp(pos, 1 - smooth(2000, 11000, dist)).addScaledVector(shift, 1 - smooth(1.2, 2, t)).lerp(aim1, w);
      camera.quaternion.slerpQuaternions(q0, q1, smooth(1.45, 2.75, t)); back.set(0, 0, dist).applyQuaternion(camera.quaternion);
      camera.position.copy(aim).add(back); camera.fov = lerp(42, LOOP.camera.fov, smooth(1.4, 2.95, t)); camera.near = Math.max(0.5, dist * 0.02);
      stars.position.copy(camera.position); earth.userData.drift = t * 0.01; fill.intensity = 0.5;

      this.bloom = lerp(0.18, 0.5, smooth(300, 30000, dist)); // the bright limb fills the frame up close

      // Lines and the running pulse
      const px = 2 * Math.tan(camera.fov * Math.PI / 360), show = smooth(120, 900, dist), onBlue = !lap && s > sMoon;
      u.W.value = px * 0.0021; u.head.value = lap ? sEnd * 2 : s; u.P.value = s; u.show.value = show; u.L.value = sEnd;
      u.shut.value = smooth(T.leo - 0.05, T.leo + 0.05, t) * (1 - smooth(T.leo + 0.05, T.leo + 0.7, t)); u.wrap.value = lap ? 1 : 0;
      const e = camera.position.distanceTo(pos) * px; spark.position.copy(pos); halo.position.copy(pos);
      spark.scale.setScalar(e * 0.045); halo.scale.setScalar(e * 0.15); spark.material.opacity = show; halo.material.opacity = 0.75 * show;
      halo.material.color.copy(onBlue ? blue : orange).multiplyScalar(1.3);

      rotor.rotation.z = t < T.touch ? (T.touch - t) / (T.touch - T.catch) * LOOP.rotor.catchAngle : (t - T.touch) / (T.release - T.touch) * LOOP.rotor.releaseAngle;
      const seen = smooth(2.5, 3.0, t); rotor.visible = l1.visible = seen > 0; white.opacity = seen; l1.quaternion.copy(camera.quaternion);
      land.scale.setScalar(U * 9); land.material.opacity = kick(T.touch, 0.6, t); air.scale.set(U * 13, U * 6, 1); air.material.opacity = 0.9 * kick(T.air, 0.5, t);
    },
  };
  function kick(a, b, t) { return smooth(a - 0.06, a, t) * (1 - smooth(a, a + b, t)); }
}

/** The loop as a ribbon of constant width on screen. Orange up to the Moon, blue after it. */
function loopLine({ THREE, PAL }, pts, S, sMoon) {
  const n = pts.length, p = [], d = [], a = [], ix = [], q = new THREE.Vector3();
  for (let i = 0; i < n; i++) { q.subVectors(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]).normalize(); for (const e of [-1, 1]) { p.push(...pts[i].toArray()); d.push(...q.toArray()); a.push(S[i], e); } if (i < n - 1) { const j = i * 2; ix.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("dir", new THREE.Float32BufferAttribute(d, 3)); g.setAttribute("a", new THREE.Float32BufferAttribute(a, 2)); g.setIndex(ix);
  const f = (value) => ({ value }), o = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { W: f(1), head: f(0), P: f(0), L: f(1), show: f(1), shut: f(0), wrap: f(0), M: f(sMoon), CO: f(new THREE.Color(PAL.cargo)), CB: f(new THREE.Color(PAL.oxygen)) },
    transparent: true, depthWrite: false, side: 2, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 dir;attribute vec2 a;uniform float W;varying vec2 v;void main(){vec4 q=modelViewMatrix*vec4(position,1.);vec3 n=normalize(cross(normalize(mat3(modelViewMatrix)*dir),normalize(q.xyz)));q.xyz+=n*a.y*length(q.xyz)*W*2.2;v=a;gl_Position=projectionMatrix*q;}`,
    fragmentShader: `uniform float head,P,L,show,shut,wrap,M;uniform vec3 CO,CB;varying vec2 v;void main(){if(v.x>head)discard;
      float blue=step(M,v.x),e=abs(v.y),core=1.-smoothstep(.3,.62,e),soft=(1.-e)*(1.-e)*.35;
      float b=P-v.x;if(b<0.)b+=wrap>.5?L:1e9;float tail=exp(-b/(L*.035));
      float base=mix(mix(.42,.95,smoothstep(.0,.8,v.x/M)),1.15,blue);
      gl_FragColor=vec4(mix(CO,CB,blue)*(core+soft)*(base+2.6*tail+1.1*shut)*show+vec3(1.)*core*tail*tail*.9*show,1.);}` }));
  o.frustumCulled = false; o.renderOrder = 2; return o;
}

/** Small depot: a truss spine, the delivered oxygen tank in its cradle, and a cargo ship filling from it. */
function station(k) {
  const { THREE, PAL } = k, g = new THREE.Group(), V = (x, y, z) => new THREE.Vector3(x, y, z), m = k.std(PAL.metal, { metalness: 0.7 }), w = k.std(PAL.white), d = k.std(0x2a2d33), cyl = (a, b, h, n = 28) => new THREE.CylinderGeometry(a, b, h, n);
  const seg = []; for (const [y, z] of [[-0.6, -0.6], [0.6, -0.6], [0.6, 0.6], [-0.6, 0.6]]) seg.push([V(-7, y, z), V(7, y, z), 0.07]);
  for (let i = 0; i < 10; i++) { const x = -7 + i * 1.4, s = i % 2 ? 1 : -1; for (const q of [-0.6, 0.6]) seg.push([V(x, -0.6 * s, q), V(x + 1.4, 0.6 * s, q), 0.045], [V(x, q, -0.6 * s), V(x + 1.4, q, 0.6 * s), 0.045]); }
  const inst = new THREE.InstancedMesh(cyl(1, 1, 1, 8), m, seg.length), o = new THREE.Object3D(), Y = V(0, 1, 0), dv = V(0, 0, 0);
  seg.forEach(([a, b, r], i) => { dv.subVectors(b, a); o.position.copy(a).addScaledVector(dv, 0.5); o.scale.set(r, dv.length(), r); o.quaternion.setFromUnitVectors(Y, dv.normalize()); o.updateMatrix(); inst.setMatrixAt(i, o.matrix); }); inst.castShadow = inst.receiveShadow = true; inst.frustumCulled = false; g.add(inst);
  const hub = k.mesh(cyl(1.5, 1.5, 4, 32), w, 4.6, 0, 0); hub.rotation.z = Math.PI / 2; g.add(hub); for (const x of [2.7, 6.5]) { const c = k.mesh(cyl(1.58, 1.58, 0.18, 32), d, x, 0, 0); c.rotation.z = Math.PI / 2; g.add(c); }
  const cradle = k.mesh(cyl(1, 1.2, 0.5, 24), d, 0, 0.9, 0), tank = k.tank("tank-1"); g.userData.is = "depot"; tank.position.set(0, 2.65, 0); g.add(cradle, tank);
  // The ship is the one from s01 without the lander: the tether will take this pod down. Frost shows how full it is.
  const ship = new THREE.Group(), L = 8.8, r = 1.6, frost = k.std(0xeef2f6, { roughness: 0.9 }); ship.position.set(-8.2, 0, 0); ship.rotation.z = Math.PI / 2; g.add(ship);
  ship.add(k.mesh(cyl(r, r, L, 48), k.std(0x474c55, { roughness: 0.5 }), 0, L / 2, 0), k.mesh(cyl(1.15, r, 1, 48), w, 0, L + 0.5, 0)); for (let i = 0; i <= 4; i++) ship.add(k.mesh(cyl(r * 1.06, r * 1.06, 0.2, 48), d, 0, L * i / 4, 0));
  const ice = k.mesh(cyl(r * 1.03, r * 1.03, 1, 48), frost), load = k.cargoPod("pod-ship-2"); ship.userData.is = "ship-2";  load.position.y = L + 2.15; ship.add(ice, load);
  const hose = k.mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-0.8, 2.2, 0.3), V(-3, 2.9, 1.2), V(-6, 2, 1.3), V(-8.4, 1.5, 0.7)]), 40, 0.13, 8), k.lit(PAL.oxygen, 1.3)); g.add(hose);
  g.userData.fill = (q) => { ice.scale.y = L * q; ice.position.y = L * q / 2; };
  return g;
}
