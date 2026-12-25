// s10: night crosses a lunar town, light comes down from L1, and one pullback shows the whole system.
// One continuous scene. The town sits at the origin on the s04 ground, on a (shrunken) full Moon.
// The camera is defined by the town's place on screen and a log distance, so the pullback never jumps.
const R = 300000, PITCH = 46, LAMP = 23;
const T_SUN = 1.42;                                  // everything is dark: the real Sun direction takes over here
const FIELDS = [[-285, -110, 125], [300, -150, 125], [10, -430, 125]]; // x, z, radius of each panel field
const TOWN = { x0: -3, x1: 3, z0: -6, z1: 2 };        // blocks

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 16 / 9, 1, 3e7);

  // ---- Final picture, laid out in the last camera's own axes (x right, y up, z toward us) ----
  // The diagram is shot 7's (LOOP in s07.js), scaled so its Moon is this one.
  const D7 = R / 4.2, FOV1 = 30, DEPTH = 122 * D7, AIM = [-3, -2.5], F = ([x, y, z]) => V(x - AIM[0], y - AIM[1], z).multiplyScalar(D7);
  const moonF = F([46, 0, 0]), earthF = F([-34, 0, 0]), l1F = F([23, 0, 0]), EARTH_R = 10 * D7, toEarth = V(-1, 0, 0);
  const nF = V(-0.70, 0.565, 0.43).normalize(), sunF = V(0.87, 0.10, 0.34).normalize();
  // World axes seen from that camera: y is up at the town, -z is the ground direction of L1.
  const zw = toEarth.clone().addScaledVector(nF, -toEarth.dot(nF)).normalize().negate(), xw = V().crossVectors(nF, zw);
  const turn = (v) => V(v.dot(xw), v.dot(nF), v.dot(zw)), place = (v) => turn(v.clone().sub(moonF)).add(V(0, -R, 0));
  const right = turn(V(1, 0, 0)), upv = turn(V(0, 1, 0)), back = turn(V(0, 0, 1));
  const Q1 = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, upv, back));
  const Q0 = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.25, 0, 0));
  const townF = moonF.clone().addScaledVector(nF, R), D1 = DEPTH - townF.z, SX = townF.x / D1, SY = townF.y / D1;
  const L1 = place(l1F), S1 = turn(sunF), S0 = V(0.74, 0.30, 0.60).normalize(), sweep = V(0.86, 0, 0.51).normalize();

  // ---- Shared light state ----
  const U = {
    uT: { value: 0 }, uL: { value: -1e9 }, uA: { value: 1 }, uSD: { value: new THREE.Vector2(sweep.x, sweep.z) }, uS: { value: S0.clone() },
    uPool: { value: 0 }, uGrow: { value: 0.3 }, uFloor: { value: 0 }, uF: { value: FIELDS.map((f) => V(...f)) }, uH: { value: 720 }, uFar: { value: 0 }, uPulse: { value: 1 },
  };
  const stars = k.stars(1.2e7); scene.add(stars);
  const { light, fill } = k.sun(scene, S0.toArray(), { reach: 520, fill: 0.07 }); light.shadow.normalBias = 0.6; light.shadow.bias = -0.0004;
  const land = ground(k, U, turn(V(0.45, -0.1, 0.88).normalize())); scene.add(land); const H = land.userData.heightAt;

  // ---- The town ----
  const town = new THREE.Group(); scene.add(town);
  const dummy = new THREE.Object3D(), r = k.rng(77);
  const put = (geo, mat, list, shadow = true) => {
    if (!list.length) return null; const m = new THREE.InstancedMesh(geo, mat, list.length);
    list.forEach((f, i) => { dummy.position.set(0, 0, 0); dummy.rotation.set(0, 0, 0, "YXZ"); dummy.scale.set(1, 1, 1); f(dummy); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); });
    m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; town.add(m); return m;
  };
  const patch = (m, glow = 0) => nightly(m, U, glow);
  const at = (x, y, z, ry = 0, sx = 1, sy = sx, sz = sx) => (o) => { o.position.set(x, H(x, z) + y, z); o.rotation.y = ry; o.scale.set(sx, sy, sz); };
  // Copies a kit prop many times: one instanced draw for each of its parts.
  const crowd = (proto, places) => {
    proto.updateMatrixWorld(true); const M = new THREE.Matrix4(); proto.traverseVisible((o) => {
      if (!o.isMesh || o.material.isMeshBasicMaterial) return;
      const m = new THREE.InstancedMesh(o.geometry, patch(o.material), places.length); places.forEach((f, i) => { f(dummy); dummy.updateMatrix(); m.setMatrixAt(i, M.multiplyMatrices(dummy.matrix, o.matrixWorld)); });
      m.castShadow = m.receiveShadow = true; m.frustumCulled = false; town.add(m);
    });
  };
  const silver = patch(k.std(0x9a9ea3, { metalness: 0.5, roughness: 0.45 })), white = patch(k.std(0xa3a5a7, { metalness: 0.15 })), dark = patch(k.std(0x2d3138));
  const plants = [], vaults = [], ribs = [], tanks = [], caps = [], halls = [], roofs = [], domes = [], collars = [], posts = [], bars = [], hulls = [], win = [], lamps = [], tops = [];
  const seen = [];
  const tower = (x, z, h, w = 7) => { for (const a of [-1, 1]) for (const b of [-1, 1]) posts.push(at(x + a * w, h / 2, z + b * w, 0, 0.45, h, 0.45)); for (let y = 6; y <= h; y += 8) { for (const s of [-1, 1]) { bars.push(at(x, y, z + s * w, 0, 2 * w, 0.4, 0.4), at(x + s * w, y, z, 0, 0.4, 0.4, 2 * w)); } } tops.push([x, h + 1.5, z]); };
  for (let i = TOWN.x0; i <= TOWN.x1; i++) for (let j = TOWN.z0; j <= TOWN.z1; j++) {
    const x = i * PITCH, z = j * PITCH, q = r(), e = r();
    seen.push([q < 0.22 ? "plant" : q < 0.42 ? "vault" : q < 0.56 ? "silo" : q < 0.78 ? "hall" : q < 0.9 ? "home" : "tower", x, z, q < 0.9 ? 7 : 25, 13]);
    if (q < 0.22) { plants.push(at(x, 0, z, e < 0.5 ? 0.0 : Math.PI, 2.1)); win.push([x + (e < 0.5 ? 9.8 : -9.8), 5, z, 0.3, 1.2, 4]); }
    else if (q < 0.42) { for (const s of [-1, 1]) { vaults.push(at(x + s * 8.6, 0, z, 0, 7.4, 7.4, 30)); for (let n = -3; n <= 3; n++) ribs.push(at(x + s * 8.6, 0, z + n * 4.8, 0, 7.6)); win.push([x + s * 8.6, 2.4, z + 15.1, 7, 2.6, 0.3], [x + s * 8.6 + s * 7.5, 1.6, z, 0.3, 0.8, 22]); } }
    else if (q < 0.56) { for (let n = 0; n < 6; n++) { const a = x - 10 + (n % 3) * 10, b = z - 6 + (n > 2 ? 12 : 0), h = 9 + 5 * r(); tanks.push(at(a, h / 2, b, 0, 4.2, h, 4.2)); caps.push(at(a, h, b, 0, 4.2, 1.8, 4.2)); } win.push([x, 1.6, z, 22, 0.5, 0.4]); }
    else if (q < 0.78) { const h = 7 + 9 * e; halls.push(at(x, h / 2, z, 0, 30, h, 22)); roofs.push(at(x - 7, h + 1.2, z, 0, 9, 2.4, 14), at(x + 8, h + 0.8, z - 4, 0, 6, 1.6, 6)); for (let y = 2.6; y < h - 1; y += 3.4) win.push([x, y, z + 11.05, 26, 0.9, 0.2], [x + 15.05, y, z, 0.2, 0.9, 18]); }
    else if (q < 0.9) { domes.push(at(x, 0, z, 0, 14, 11, 14)); collars.push(at(x, 0.9, z, 0, 14.4, 1.8, 14.4)); for (let n = 0; n < 14; n++) { const a = n / 14 * 6.283; win.push([x + 13.9 * Math.cos(a), 3.0, z + 13.9 * Math.sin(a), 1.6, 1.3, 1.6]); } }
    else { tower(x, z, 46 + 18 * e, 8); const h = 26 + 10 * e; hulls.push(at(x, 3 + h / 2, z, 0, 5.5, h, 5.5)); caps.push(at(x, 3 + h, z, 0, 5.5, 8, 5.5)); win.push([x, 4, z + 8.4, 14, 0.7, 0.3], [x, 22, z + 8.4, 14, 0.5, 0.3]); }
  }
  tower(-160, 60, 58, 5); tower(158, -260, 66, 5);
  crowd(k.plant(), plants);
  crowd(k.lander(), [at(-215, 0, 96, 0.4, 1.7), at(-262, 0, 60, 1.1, 1.7), at(228, 0, 70, 0.2, 1.7)]);
  const cylinder = new THREE.CylinderGeometry(1, 1, 1, 28), cube = new THREE.BoxGeometry(1, 1, 1), half = new THREE.SphereGeometry(1, 32, 14, 0, 6.2832, 0, Math.PI / 2);
  const arch = new THREE.CylinderGeometry(1, 1, 1, 28, 1, false, Math.PI / 2, Math.PI).rotateX(Math.PI / 2), hoop = new THREE.TorusGeometry(1, 0.035, 6, 24, Math.PI);
  put(arch, silver, vaults); put(hoop, dark, ribs); put(cylinder, silver, tanks); put(half, silver, caps); put(cube, white, halls); put(cube, dark, roofs); put(half, white, domes); put(cylinder, dark, collars); put(cube, silver, posts); put(cube, silver, bars); put(cylinder, silver, hulls);
  // Mass driver: a long silver line running out to the horizon
  const rail = []; for (let z = 150; z > -1500; z -= 15) rail.push(z); const rx = 181;
  put(new THREE.TorusGeometry(4, 0.42, 8, 24), silver, rail.map((z) => at(rx, 5.2, z))); put(cube, silver, rail.map((z) => at(rx, 1.6, z - 7.5, 0, 1.6, 0.8, 15.2))); put(cube, dark, rail.map((z) => at(rx, 0.7, z, 0, 5, 1.6, 1.2)));
  // Panel fields, tilted toward L1
  const cells = []; for (const [fx, fz, fr] of FIELDS) for (let a = -fr; a <= fr; a += 11.5) for (let b = -fr; b <= fr; b += 11.5) if (Math.abs(fx + a) > 20 || fz + b < -330) if (Math.hypot(a, b) < fr * 1.12 && Math.abs(fx + a - rx) > 14 && Math.abs(a) > 4) cells.push([fx + a, fz + b]);
  put(new THREE.BoxGeometry(9.6, 6.4, 0.16), patch(k.std(0x0c1730, { metalness: 0.5, roughness: 0.3 }), 1), cells.map(([x, z]) => (o) => { o.position.set(x, H(x, z) + 4.2, z); o.rotation.set(-0.85, 0, 0, "YXZ"); }));
  put(new THREE.BoxGeometry(10.3, 7.1, 0.1), silver, cells.map(([x, z]) => (o) => { o.position.set(x, H(x, z) + 4.13, z - 0.06); o.rotation.set(-0.85, 0, 0, "YXZ"); }));
  put(new THREE.CylinderGeometry(0.2, 0.3, 4, 6), silver, cells.map(([x, z]) => at(x, 2, z)));
  const rock = k.boulder(3);
  put(rock, patch(k.std(0x77736d, { roughness: 1, metalness: 0 })), Array.from({ length: 500 }, () => { const a = r() * 6.283, d = 190 + 700 * r(), s = 0.4 + 5 * r() ** 6, y = r() * 6; return at(d * Math.cos(a), s * 0.1, d * Math.sin(a) + 40, y, s); }));

  // Windows and lamps share one on/off rule, so the light spreads the same way everywhere
  put(cube, new THREE.ShaderMaterial({ uniforms: U, vertexShader: `varying float vOn;${LIGHTS}void main(){vec4 w=modelMatrix*instanceMatrix*vec4(position,1.);vec4 c=modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.);vOn=lampOn(c.xz);gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: `varying float vOn;void main(){gl_FragColor=vec4(mix(vec3(.004,.005,.007),vec3(1.9,1.22,.42),vOn),1.);}` }), win.map(([x, y, z, a, b, c]) => at(x, y, z, 0, a, b, c)), false);
  const X0 = (TOWN.x0 - 0.5) * PITCH, X1 = (TOWN.x1 + 0.5) * PITCH, Z0 = (TOWN.z0 - 0.5) * PITCH, Z1 = (TOWN.z1 + 0.5) * PITCH;
  for (let x = X0; x <= X1 + 1; x += PITCH) for (let z = Z0; z <= Z1 + 1; z += LAMP) lamps.push([x, 5, z, 4.2]);
  for (let z = Z0; z <= Z1 + 1; z += PITCH) for (let x = X0 + LAMP; x <= X1; x += PITCH) lamps.push([x, 5, z, 4.2]);
  for (const p of tops) lamps.push([...p, 7]);
  for (const z of rail) if (z > -900) lamps.push([rx, 10, z, 3]);
  const lg = new THREE.BufferGeometry(); lg.setAttribute("position", new THREE.Float32BufferAttribute(lamps.flatMap(([x, y, z]) => [x, H(x, z) + y, z]), 3)); lg.setAttribute("aS", new THREE.Float32BufferAttribute(lamps.map((l) => l[3]), 1));
  const lampPts = new THREE.Points(lg, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aS;uniform float uH;varying float vB;${LIGHTS}void main(){vec4 p=viewMatrix*vec4(position,1.);float s=aS*uH*projectionMatrix[1][1]/-p.z*.5,m=max(s,2.2);vB=lampOn(position.xz)*mix(1.,.35,dayAt(position))*min(1.,s/m+.12)*(1.-uFar);gl_Position=vB<.004?vec4(2.,2.,2.,1.):projectionMatrix*p;gl_PointSize=m;}`,
    fragmentShader: `varying float vB;void main(){float d=length(gl_PointCoord-.5)*2.;float g=max(0.,1.-d);gl_FragColor=vec4(vec3(1.7,1.12,.42)*vB*(g*g*.7+smoothstep(.35,.1,d)),1.);}` })); lampPts.frustumCulled = false; lampPts.onBeforeRender = (ren) => { U.uH.value = ren.domElement.height; }; town.add(lampPts);

  // ---- Space ----
  const space = new THREE.Group(); scene.add(space);
  const E = k.earth(EARTH_R, S1); E.position.copy(place(earthF));
  E.quaternion.copy(Q1).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.25, -1.0, 0.1))); space.add(E);
  E.userData.expose = 0.8; E.userData.uniforms.FLOOR.value = 1;
  // Stations at L1: ring, hub and wide wings, seen as a small bright cluster
  const spots = [[0, 0, 0, 1.25], [-0.55, 0.95, -0.3, 0.8], [0.75, 0.72, 0.2, 0.72], [-0.75, -0.75, 0.3, 0.72], [0.45, -0.95, -0.2, 0.85]].map(([x, y, z, s]) => ({ p: place(V(x, y, z).multiplyScalar(1.5 * D7).add(l1F)), s }));
  const stationMat = k.std(PAL.metal, { metalness: 0.3, roughness: 0.4, emissive: 0x39404a }), wingMat = k.std(PAL.power, { metalness: 0.4, roughness: 0.35, emissive: PAL.power, emissiveIntensity: 0.22 });
  const many = (geo, mat) => { const m = new THREE.InstancedMesh(geo, mat, spots.length); spots.forEach((o, i) => { dummy.position.copy(o.p); dummy.quaternion.copy(Q1).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.5 + i * 0.12, 0.35 - i * 0.16, 0.12))); dummy.scale.setScalar(o.s * 0.7 * D7); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); }); m.frustumCulled = false; space.add(m); };
  many(new THREE.TorusGeometry(0.72, 0.085, 8, 40), stationMat); many(new THREE.CylinderGeometry(0.17, 0.17, 1.3, 14).rotateX(Math.PI / 2), stationMat); many(new THREE.BoxGeometry(3.1, 0.05, 0.05), stationMat);
  many(new THREE.BoxGeometry(0.72, 0.62, 0.03).translate(1.25, 0, 0), wingMat); many(new THREE.BoxGeometry(0.72, 0.62, 0.03).translate(-1.25, 0, 0), wingMat);
  const halo = spots.map((o) => { const g = k.glow(PAL.power, 1, 0.8); g.position.copy(o.p); space.add(g); return g; });
  const l1Glow = k.glow(PAL.power, 7 * D7, 0.28); l1Glow.position.copy(L1); space.add(l1Glow);
  const spark = k.glow(PAL.power, 1, 1.4), wash = k.glow(PAL.power, 1, 0.5); for (const s of [spark, wash]) { s.material.depthTest = false; scene.add(s); }

  // Beams: from three stations to three fields. Light only, so nothing blocks them.
  const beams = FIELDS.map(([x, z, fr], i) => { const a = V(x, H(x, z) + 3, z), b = spots[[1, 2, 0][i]].p, n = 80, len = a.distanceTo(b), pts = [], w = []; for (let j = 0; j <= n; j++) { const s = (j ? 30 * (len / 30) ** (j / n) : 0) - fr * 0.9; pts.push(a.clone().lerp(b, s / len)); w.push(fr * 1.05 + Math.max(0, s) * 0.012); } const m = ribbon(k, pts, w, 0xffe0a6, { px: 0.0026, beam: fr, depthTest: false }); scene.add(m); return m; });
  // Flows. Offsets are in the final picture's axes.
  const arc = (pts, color, o) => { const m = ribbon(k, pts.map((p) => place(F(p))), pts.map(() => 1), color, o); space.add(m); return m; };
  const loop = loopPoints(), SPACING = 13, flow = (n) => ({ px: 0.0034, packets: n / SPACING, speed: 0.5 });
  const out = arc(loop.out, PAL.cargo, flow(length(loop.out))), home = arc(loop.back, PAL.oxygen, flow(length(loop.back)));
  const metal = arc(new THREE.CatmullRomCurve3([V(42.2, -1.1, 1.4), V(36, -1.75, 0.8), V(29, -1.45, 0.4), V(23.6, -0.35, 0)]).getPoints(60).map((v) => v.toArray()), PAL.metal, { px: 0.0019, packets: 15, speed: 0.7 });
  // The tether, as shot 7 draws it
  const rotor = new THREE.Group(), pale = k.lit(PAL.metal, 1); pale.transparent = true; pale.depthWrite = false; rotor.position.copy(place(F([37.4, 0, 0]))); rotor.quaternion.copy(Q1); rotor.scale.setScalar(D7); space.add(rotor);
  rotor.add(new THREE.Mesh(new THREE.BoxGeometry(8.8, 0.13, 0.13), pale), new THREE.Mesh(new THREE.SphereGeometry(0.42, 20, 14), pale)); for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.24, 16, 12), pale); e.position.x = s * 4.4; rotor.add(e); }

  const q = new THREE.Quaternion(), tmp = V(), o3 = V();
  const shot = {
    marks(t) {
      if (town.visible && camera.position.length() < 9000) { const out = seen.map(([c, x, z, y, s]) => [c, V(x, H(x, z) + y, z), s]); for (const z of rail) if (z > -500) out.push(["driver", V(rx, H(rx, z) + 5, z), 6]); for (const [x, z, s] of FIELDS) out.push([t > 1.95 ? "field" : "panel", V(x, H(x, z) + 5, z), s * 0.7]);
        if (t > 2) FIELDS.forEach(([x, z], i) => { const a = V(x, H(x, z), z), b = spots[[1, 2, 0][i]].p; out.push(["light", a.addScaledVector(b.clone().sub(a).normalize(), 190), 30]); }); return out; }
      const out = [["town", V(0, 0, 0), D7 * 1.2], ["l1", L1.clone(), D7 * 2.4], ["earth", E.position.clone(), EARTH_R], ["moon", V(0, -R, 0), R]]; if (t > 4.6) { const mid = (p, k) => place(F(p[Math.floor(k * (p.length - 1))])); out.push(["wheel", rotor.position.clone(), D7 * 4], ["wayout", mid(loop.out, 0.86), D7 * 2], ["wayback", mid(loop.back, 0.45), D7 * 2]); } return out;
    },
    scene, camera, bloom: 0.38,
    update(t) {
      const dayPart = t < T_SUN;
      U.uT.value = t; U.uA.value = dayPart ? 1 : 0; U.uL.value = dayPart ? -470 + 560 * t + 3e5 * Math.max(0, t - 0.98) ** 3 : -1e9; U.uS.value.copy(dayPart ? S0 : S1);
      light.position.copy(U.uS.value).multiplyScalar(1500).add(light.target.position.set(0, 0, -150)); light.target.updateMatrixWorld();
      fill.intensity = 0.28;

      // Camera: a slow drift, then one long pull
      const e = pull(clamp((t - 2.3) / 2.72)), d = Math.exp(lerp(Math.log(300), Math.log(D1), e)) * (1 + 0.05 * Math.min(t, 2.35) / 2.35) * lerp(1, 0.985 + 0.004 * Math.max(0, t - 4), e);
      const turnE = smooth(0.12, 0.97, e), pan = smooth(0.25, 1, e); q.slerpQuaternions(Q0, Q1, turnE); camera.quaternion.copy(q); camera.fov = lerp(50, FOV1, smooth(0.1, 1, e));
      o3.set(lerp(-0.02 + 0.012 * t, SX, pan), lerp(-0.13, SY, pan), -1).applyQuaternion(q); camera.position.copy(o3).multiplyScalar(-d);
      camera.near = Math.max(1.5, d * 0.03); camera.far = 3e7;
      stars.position.copy(camera.position);

      // Beams arrive, fields fill with light, lamps follow (see LIGHTS)
      const arrive = smooth(1.58, 2.0, t), far = smooth(9.6, 12.4, Math.log(d)), beat = 0.5 + 0.5 * Math.sin((t - 4.2) * 3.6), pulse = lerp(1, 0.86 + 0.24 * beat, smooth(4, 5, t));
      U.uPool.value = smooth(1.8, 2.4, t) * pulse; U.uGrow.value = lerp(0.35, 1, smooth(1.8, 2.5, t)); U.uFar.value = far; U.uFloor.value = smooth(2.7, 3.8, t);
      beams.forEach((b, i) => b.userData.set(smooth(1.52 + i * 0.05, 1.95 + i * 0.05, t), t, lerp(0.105, 0.42, far) * pulse * arrive));
      town.visible = d < 120000;
      const sp = smooth(8.2, 12, Math.log(d)); spark.position.set(0, d * 0.002, 0); wash.position.copy(spark.position);
      spark.visible = wash.visible = sp > 0.002; spark.scale.setScalar(d * 0.036 * lerp(1, pulse, 0.5)); spark.material.opacity = sp; wash.scale.setScalar(d * 0.075); wash.material.opacity = 0.5 * sp * pulse;

      // System
      shot.bloom = lerp(0.38, 0.22, far);
      space.visible = d > 1500; pale.opacity = smooth(4.25, 4.7, t); rotor.visible = pale.opacity > 0.01; E.userData.drift = 0.35 + t * 0.006;
      const show = smooth(3.9, 4.6, t);
      out.userData.set(smooth(3.9, 4.8, t), t, show * pulse); home.userData.set(smooth(3.9, 4.8, t), t, show * pulse); metal.userData.set(smooth(3.9, 4.8, t), t, show * pulse * 0.8);
      halo.forEach((g, i) => { g.scale.setScalar(2.2 * D7 * spots[i].s * pulse); g.material.opacity = 0.55; }); l1Glow.material.opacity = 0.4 * pulse;
    },
  };
  return shot;
}

/** Slow start, long even middle, very soft landing. */
function pull(x) { const s = x * x * x * (x * (6 * x - 15) + 10); return s; }

// GLSL shared by ground, buildings, windows and lamps. Day is a line sweeping over the plain; lamps come back
// one street at a time, by distance from the nearest panel field.
const LIGHTS = `
uniform float uT,uL,uA,uPool,uGrow,uFloor,uFar;uniform vec2 uSD;uniform vec3 uS;uniform vec3 uF[3];
float dayAt(vec3 w){float s=dot(w.xz,uSD)+9.*sin(w.x*.006+w.z*.004);return smoothstep(uL-14.,uL+14.,s)*smoothstep(-.02,.07,dot(normalize(w+vec3(0.,${R.toFixed(1)},0.)),uS));}
float lampOn(vec2 p){float s=dot(p,uSD);vec2 c=floor(p/${PITCH.toFixed(1)}+.5)*${PITCH.toFixed(1)};float d=1e9;for(int i=0;i<3;i++)d=min(d,length(c-uF[i].xy)-uF[i].z);float a=2.05+max(d,0.)/230.,x=clamp((uT-a)/.1,0.,1.);
  return .3+.7*uA*(1.-smoothstep(40.,85.,uL-s))+.7*x*(1.+.8*exp(-max(uT-a,0.)*7.));}
float poolAt(vec2 p){float g=0.;for(int i=0;i<3;i++){float d=length(p-uF[i].xy)/(uF[i].z*uGrow);g+=exp(-d*d*1.5);}return g*uPool;}`;

/** Makes a standard material obey the sweeping night, the beams and the street lights. */
function nightly(m, U, glow) {
  if (m.userData.nightly) return m; m.userData.nightly = 1;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, { uK: { value: glow } });
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWp;").replace("#include <project_vertex>", "#include <project_vertex>\nvec4 wq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nwq=instanceMatrix*wq;\n#endif\nvWp=(modelMatrix*wq).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vWp;uniform float uK;" + LIGHTS).replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
      float dy=dayAt(vWp);reflectedLight.directDiffuse*=dy;reflectedLight.directSpecular*=dy;reflectedLight.indirectDiffuse*=mix(.004+.05*uFloor,1.,dy);reflectedLight.indirectSpecular*=dy;totalEmissiveRadiance*=dy;
      float po=poolAt(vWp.xz);vec3 wn=normalize((vec4(normal,0.)*viewMatrix).xyz);
      totalEmissiveRadiance+=vec3(1.,.66,.24)*(uK*po*(.62+.3*sin(vWp.x*1.3)*sin(vWp.z*1.1))+(1.-uK)*diffuseColor.rgb*(po*.5*max(0.,.35+.65*wn.y)+min(lampOn(vWp.xz),1.3)*(1.-dy)*(.42*exp(-max(vWp.y,0.)/11.)+.035)*(1.-.6*abs(wn.y))));`);
  }; return m;
}

/** A ribbon that always faces the camera and never gets thinner than px of its distance. With beam it is a shaft of light, otherwise a flow of packets. */
function ribbon({ THREE }, pts, w, color, { px = 0.003, beam = 0, packets = 6, speed = 0.4, depthTest = true } = {}) {
  const pos = [], tan = [], uv = [], ix = [], d = new THREE.Vector3(), a0 = pts[0], n = pts.length, S = [0]; for (let i = 1; i < n; i++) S[i] = S[i - 1] + pts[i].distanceTo(pts[i - 1]);
  pts.forEach((p, i) => { d.subVectors(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]).normalize(); for (const s of [-1, 1]) { pos.push(p.x, p.y, p.z); tan.push(d.x, d.y, d.z); uv.push(beam ? p.distanceTo(a0) : S[i] / S[n - 1], s, w[i]); } if (i < n - 1) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } });
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("aT", new THREE.Float32BufferAttribute(tan, 3)); g.setAttribute("aU", new THREE.Float32BufferAttribute(uv, 3)); g.setIndex(ix);
  const u = { C: { value: new THREE.Color(color) }, D: { value: 0 }, T: { value: 0 }, B: { value: 0 }, L: { value: beam || 1 } };
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false, depthTest, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 aT,aU;varying vec2 v;void main(){vec4 a=viewMatrix*vec4(position,1.);vec3 n=cross(mat3(viewMatrix)*aT,normalize(a.xyz));n/=max(length(n),.0001);float w=max(aU.z,length(a.xyz)*${px.toFixed(5)});v=aU.xy;gl_Position=projectionMatrix*vec4(a.xyz+n*w*aU.y,1.);}`,
    fragmentShader: beam ? `uniform vec3 C;uniform float D,T,B,L;varying vec2 v;void main(){float e=exp(-v.y*v.y*3.2)*(1.-v.y*v.y);float s=v.x,front=mix(6000.,0.,D);float k=smoothstep(front-400.,front+900.,s+500.*D)*smoothstep(0.,L*1.7,s);gl_FragColor=vec4(C*mix(vec3(1.),vec3(1.,.82,.45),smoothstep(.12,.4,B))*e*k*B,1.);}`
      : `uniform vec3 C;uniform float D,T,B;varying vec2 v;void main(){if(v.x>D)discard;float c=exp(-v.y*v.y*22.),h=exp(-v.y*v.y*4.)*(1.-v.y*v.y);float x=fract(v.x*${packets.toFixed(1)}-T*${speed.toFixed(2)});float p=exp(-pow((x-.5)*7.,2.));float ends=smoothstep(0.,.01,v.x)*smoothstep(1.,.99,v.x);gl_FragColor=vec4(C*B*ends*(c*(.42+1.5*p)+h*(.07+.5*p)),1.);}` }));
  m.frustumCulled = false; m.userData = { set: (D, T, B) => { u.D.value = D; u.T.value = T; u.B.value = B; m.visible = B > 0.001; } }; return m;
}

/** The s04 ground, closed into a whole Moon, flattened under the town, with a second crater map where the first would stretch. */
function ground({ THREE, moonGround, noise, fbm, smooth, realGround }, U, c2) {
  const base = moonGround({ size: 900, seg: 1, seed: 3 }).heightAt, rings = 330, seg = 360, A = 3.1 * R, pos = [0, 0, 0], qs = [0, 0], ix = [];
  const h = (x, z) => {
    const d = Math.hypot(x, z), f = smooth(480, 1700, Math.hypot(x, z + 140)); let y = d < 520 ? 0.1 * base(x, z) * (1 - smooth(380, 520, d)) : 0;
    if (f > 0) y += f * 150 * (fbm(x / 900 + 40, z / 900 + 40, 31, 4) - 0.44) * (1 - smooth(20000, 60000, d)) + smooth(3000, 30000, d) * (1 - smooth(60000, 160000, d)) * 1500 * (noise(x / 14000 + 90, z / 14000 + 90, 8) - 0.5);
    return y;
  };
  pos[1] = h(0, 0);
  for (let i = 1; i <= rings; i++) { const s = 0.9 * (A / 0.9) ** (i / rings) + i * 0.12, a = s / R; for (let j = 0; j < seg; j++) { const p = j / seg * Math.PI * 2, c = Math.cos(p), e = Math.sin(p), y = h(s * c, s * e), r = R + y; pos.push(r * Math.sin(a) * c, r * Math.cos(a) - R, r * Math.sin(a) * e); qs.push(s * c, s * e); } }
  for (let j = 0; j < seg; j++) ix.push(0, 1 + (j + 1) % seg, 1 + j);
  for (let i = 0; i < rings - 1; i++) for (let j = 0; j < seg; j++) { const a = 1 + i * seg + j, b = 1 + i * seg + (j + 1) % seg; ix.push(a, b, a + seg, b, b + seg, a + seg); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("q", new THREE.Float32BufferAttribute(qs, 2)); g.setIndex(ix); g.computeVertexNormals();
  const e1 = new THREE.Vector3(0.3, 1, 0.2).cross(c2).normalize(), e2 = new THREE.Vector3().crossVectors(c2, e1);
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, { cA: { value: c2 }, cB: { value: e1 }, cC: { value: e2 } });
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nattribute vec2 q;varying vec2 vQ;varying vec3 vWp;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvQ=q;vWp=position;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
      varying vec2 vQ;varying vec3 vWp;uniform vec3 cA,cB,cC;${LIGHTS}
      float hh(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
      float nn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
      // Craters and mottling at every size, from a few pixels wide up to about a hundred times that.
      vec3 lunar(vec2 p,float px){vec2 g=vec2(0.);float al=0.;float k=max(log(px*7.)/log(2.6),.4),k0=floor(k),f=k-k0;
        for(int i=0;i<6;i++){float L=pow(2.6,k0+float(i));if(L>90000.)break;float w=i==0?1.-f:(i==5?f:1.);if(L<4000.)w*=mix(.22,1.,smoothstep(430.,900.,length(p-vec2(0.,-140.))+160.*(nn(p*.012)-.5)));
          vec2 u=p/L+17.3*(k0+float(i)),c=floor(u);
          for(int x=-1;x<2;x++)for(int y=-1;y<2;y++){vec2 b=c+vec2(x,y);float r=hh(b+3.1);if(r<.45)continue;vec2 o=u-b-.5-.6*(vec2(hh(b),hh(b+7.7))-.5);r=.08+.36*pow((r-.45)/.55,2.5);float d=length(o)/r;if(d<1.7){float fr=.4+.6*hh(b+21.);g+=w*fr*o/(r*max(d,.01))*(d<1.?.62*d*smoothstep(1.03,.9,d):-.26*smoothstep(1.,1.16,d)*(1.-smoothstep(1.1,1.7,d)));al+=w*.05*fr*(1.-smoothstep(.8,1.7,d));}}
          al+=w*.085*(nn(u*1.7)-.5);}
        return vec3(g,al);}
      vec3 moonV,moonG;
      float street(vec2 p){vec2 s=abs(fract(p/${PITCH.toFixed(1)})-.5)*${PITCH.toFixed(1)};float in1=step(${((TOWN.x0 - 0.62) * PITCH).toFixed(1)},p.x)*step(p.x,${((TOWN.x1 + 0.62) * PITCH).toFixed(1)})*step(${((TOWN.z0 - 0.62) * PITCH).toFixed(1)},p.y)*step(p.y,${((TOWN.z1 + 0.62) * PITCH).toFixed(1)});return in1*smoothstep(5.,3.6,min(s.x,s.y));}
      // Pools under the street lamps, which stand on the block edges and half way between
      float lampPool(vec2 p){vec2 g=(floor(p/${PITCH.toFixed(1)})+.5)*${PITCH.toFixed(1)},h=floor(p/${LAMP.toFixed(1)}+.5)*${LAMP.toFixed(1)};float a=length(p-vec2(g.x,h.y)),b=length(p-vec2(h.x,g.y)),d=min(a,b);
        vec2 l=a<b?vec2(g.x,h.y):vec2(h.x,g.y);float in1=step(${(X(TOWN.x0) - 1).toFixed(1)},l.x)*step(l.x,${(X(TOWN.x1 + 1) + 1).toFixed(1)})*step(${(X(TOWN.z0) - 1).toFixed(1)},l.y)*step(l.y,${(X(TOWN.z1 + 1) + 1).toFixed(1)});return in1*lampOn(l)*(exp(-d*d/42.)+.16*exp(-d*d/300.));}`)
      .replace("#include <color_fragment>", `vec2 fx=dFdx(vQ),fy=dFdy(vQ);vec3 dW=normalize(vWp+vec3(0.,${R.toFixed(1)},0.));float ct=clamp(dot(dW,cA),-1.,1.);vec2 cq=vec2(dot(dW,cB),dot(dW,cC));vec2 q2=${R.toFixed(1)}*acos(ct)*cq/max(length(cq),1e-5);
        vec2 gx=dFdx(q2),gy=dFdy(q2);float swap=smoothstep(.35,.75,1.-dW.y);moonV=vec3(0.);moonG=vec3(0.);
        if(swap<1.){vec3 a=lunar(vQ,sqrt(length(fx)*length(fy))+.15*max(length(fx),length(fy)));moonV.z+=a.z*(1.-swap);moonG+=vec3(a.x,0.,a.y)*(1.-swap);}
        if(swap>0.){vec3 a=lunar(q2+9000.,sqrt(length(gx)*length(gy))+.15*max(length(gx),length(gy)));moonV.z+=a.z*swap;moonG+=(cB*a.x+cC*a.y)*swap;}
        vec2 mq=q2+vec2(40000.,-70000.);float mare=smoothstep(.42,.6,.6*nn(mq/150000.+4.2)+.28*nn(mq/52000.+1.7)+.12*nn(mq/17000.));
        float al=mix(.36,.17,mare*smoothstep(2000.,40000.,length(vQ)))+moonV.z;float st=length(vQ)<900.?street(vQ):0.;al*=1.-.42*st;
        diffuseColor.rgb=vec3(1.,.98,.95)*max(al,.05);`)
      .replace("#include <normal_fragment_maps>", `normal=normalize(normal-(viewMatrix*vec4(moonG,0.)).xyz);`)
      .replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
        float dy=dayAt(vWp);reflectedLight.directDiffuse*=dy;reflectedLight.directSpecular*=dy;reflectedLight.indirectDiffuse*=mix(.004,1.,dy);reflectedLight.indirectDiffuse+=diffuseColor.rgb*vec3(.055,.066,.088)*uFloor*mix(1.,.6,uFar)*(1.-dy)*(1.+2.5*pow(1.-abs(dot(normal,normalize(vViewPosition))),3.));
        float near=length(vWp.xz)<2500.?1.:0.;if(near>0.){totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.66,.24)*(poolAt(vWp.xz)*1.1+lampPool(vWp.xz)*(1.-dy)*2.4);}`);
  };
  realGround(m, R); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; o.userData.heightAt = h; return o;
}
/** Block edge number i, in metres. */
function X(i) { return (i - 0.5) * PITCH; }

const length = (p) => p.reduce((s, a, i) => i ? s + Math.hypot(a[0] - p[i - 1][0], a[1] - p[i - 1][1], a[2] - p[i - 1][2]) : 0, 0);
/** The paths of shot 7, copied from LOOP in s07.js so the two diagrams match. */
function loopPoints() {
  const E = [-34, 0, 0], l1 = 23, NEAR = [0, 0.5736, 0.8192], out = [], back = [], A = 6 * Math.PI, N = 540, ca = 2.44;
  const orbit = (r, a) => [E[0] + r * Math.sin(a), NEAR[1] * r * Math.cos(a), NEAR[2] * r * Math.cos(a)], rim = (a) => [37.4 + 4.4 * Math.cos(a), 4.4 * Math.sin(a), 0];
  const bez = (to, a, b, c, d, n) => { for (let i = 1; i <= n; i++) { const u = i / n, v = 1 - u; to.push([0, 1, 2].map((j) => v * v * v * a[j] + 3 * v * v * u * b[j] + 3 * v * u * u * c[j] + u * u * u * d[j])); } };
  const arc = (to, a, b, n) => { for (let i = 1; i <= n; i++) to.push(rim(a + (b - a) * i / n)); };
  for (let i = 0; i <= N; i++) out.push(orbit(11 + 12.5 * (i / N) ** 1.15, A * i / N));
  const up = [l1, 2, 0], dn = [l1, -2, 0], c = rim(ca), f = rim(-ca), tx = Math.sin(ca), ty = -Math.cos(ca), last = out[N];
  bez(out, last, [E[0] + 22, last[1] + 1.2, last[2]], [4, 3.2, 0], up, 110); bez(out, up, [l1 + 4.5, 1.7, 0], [c[0] - 2.6 * tx, c[1] - 2.6 * ty, 0], c, 24); arc(out, ca, 0, 40);
  back.push(rim(0)); arc(back, 0, -ca, 40); bez(back, f, [f[0] - 2.6 * tx, f[1] + 2.6 * ty, 0], [l1 + 4.5, -1.7, 0], dn, 24); bez(back, dn, [4, -3.2, 0], [-19, -10.6, 0], [E[0], -10.35, 0], 110);
  for (let i = 1; i <= 90; i++) { const u = i / 90, a = Math.PI * u, r = 10.35 + 0.65 * u, y = -Math.cos(a), lean = u > 0.5; back.push([E[0] - r * Math.sin(a), r * y * (lean ? NEAR[1] : 1), r * y * (lean ? NEAR[2] : 0)]); }
  return { out, back };
}
