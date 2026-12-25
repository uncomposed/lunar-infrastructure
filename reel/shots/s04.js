// s04: a rotating orbital tether sets down cargo, grabs the oxygen tank and carries it off the Moon.
// The ground is one continuous curved surface from the plant to the limb, so there is no swap to hide:
// the camera really does climb about 60 km above a (shrunken) Moon.
import { landers, base, nearPad } from "../landers.js";
import { clock } from "../timeline.js";
const R = 300000, TANK_Y = 1.49, POD_X = -4.6, POD_Y = 1.13, RING = 0.45;
const T_POD = 2.9, T_LIFT = 4.45;
// The whole tether, from the model: a hub about 50 km up, 45 km of cable below it and 21 km above.
// It turns as it orbits, like a wheel rolling on the ground, so its lower end stops for a moment where it touches.
const ARM = 45000, UPPER = 21300;
// Turning speed for the pull-back (radians a second), when it takes over, the angle where it throws the tank, and the angle
// a moment later where it catches the next cargo, which it carries down to its next touch at a full turn.
const RATE = 1.05, T_TURN = 3.5, LET_GO = 3.2, CATCH = 3.42;

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(55, 16 / 9, 0.3, 2e6); camera.rotation.order = "YXZ";
  const stars = k.stars(1.2e6); scene.add(stars);
  const { light, fill, dir } = k.sun(scene, undefined, { reach: 34, fill: 0.07 });
  light.shadow.mapSize.set(4096, 4096);
  const add = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); scene.add(o); return o; };

  const land = ground(k); scene.add(land);
  const H = land.userData.heightAt;

  // The base
  const fleet = landers(scene, H), film = clock("s04"), site = base(scene, H), { plant } = site; // still coming and going below
  const dummy = new THREE.Object3D();
  const inst = (geo, mat, list, shadow = true) => { const m = new THREE.InstancedMesh(geo, mat, list.length); list.forEach((f, i) => { dummy.position.set(0, 0, 0); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1); f(dummy); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); }); m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; scene.add(m); return m; };
  const farm = []; for (let i = 0; i < 9; i++) for (let j = 0; j < 6; j++) farm.push([-62 + i * 9 - j * 2, -52 - j * 10]);
  inst(new THREE.BoxGeometry(7, 3.4, 0.08), k.std(0x122a5c, { metalness: 0.6, roughness: 0.22, emissive: 0x06112e }), farm.map(([x, z]) => (o) => { o.position.set(x, H(x, z) + 2.6, z); o.rotation.set(-0.6, -0.9, 0, "YXZ"); }));
  inst(new THREE.CylinderGeometry(0.1, 0.15, 2.6, 6), k.std(PAL.metal), farm.map(([x, z]) => (o) => o.position.set(x, H(x, z) + 1.3, z)));
  // Gold marker lamps round the two landing spots
  const lamps = []; for (const cx of [POD_X, 0]) for (let i = 0; i < 8; i++) { const a = (i + 0.5) * Math.PI / 4; lamps.push([cx + 2.05 * Math.cos(a), 2.05 * Math.sin(a)]); }
  inst(new THREE.CylinderGeometry(0.06, 0.09, 0.22, 8), k.lit(PAL.power, 1.7), lamps.map(([x, z]) => (o) => o.position.set(x, H(x, z) + 0.1, z)), false);
  const rock = k.boulder(5), rr = k.rng(41);
 
  inst(rock, k.rockSkin(), Array.from({ length: 420 }, () => { const a = rr() * 6.283, d = 5 + 110 * rr() ** 1.6, s = 0.05 + 0.75 * rr() ** 7, y = rr() * 6; return (o) => { const x = d * Math.cos(a) - 2, z = d * Math.sin(a); o.position.set(x, H(x, z) + s * 0.15, z); o.rotation.y = y; o.scale.setScalar(nearPad(x, z) ? 0 : s); }; }));
  const dot = k.glow(PAL.power, 1, 2.2); dot.position.set(-4, 3, -12); scene.add(dot);

  // Moving parts
  const tank = add(k.tank("tank-1")), pod = add(k.cargoPod("pod-t1")), next = add(k.cargoPod("pod-t2")), tip = add(k.tetherTip()), spark = k.glow(PAL.power, 1, 1.5); scene.add(spark);
  const flash = k.glow(PAL.power, 3.5, 1); scene.add(flash);
  const line = tether(k); scene.add(line);
  const beads = Array.from({ length: 9 }, () => { const s = k.glow(PAL.power, 1, 0.8); scene.add(s); return s; });
  const dust = k.particles(420, 0xb5b0a8, 0.16, { seed: 12, opacity: 0.35 }); scene.add(dust);

  const E = k.earth(72000, dir); E.rotation.set(0.35, 3.6, 0.1); scene.add(E);
  const earthLeft = V(-0.5, 0.02, -1).normalize(); // clear of the tether in the wide view

  // The rest of the tether: hub with wings, far end, and the looping path the lower end follows. Drawn far larger than life so they can be seen.
  const hub = k.tetherHub(), far2 = k.tetherTip(); scene.add(hub, far2);
  const load = k.glow(PAL.oxygen, 1, 0.9), warm = k.glow(PAL.cargo, 1, 0.9), land2 = k.glow(PAL.power, 1, 1); scene.add(load, warm, land2); tip.userData.is = "tether";
  // Position on the wheel at turn a: rolling without slipping on a round Moon. Zero is the touch at the base.
  const roll = (a, tipOut, hubOut, upOut) => { const f = ARM * a / (R + ARM); hubOut.set((R + ARM) * Math.sin(f), (R + ARM) * Math.cos(f) - R, 0); upOut.set(Math.sin(a), Math.cos(a), 0); tipOut.copy(hubOut).addScaledVector(upOut, -ARM); };
  const loops = []; for (let i = 0; i <= 360; i++) { const p = V(), h = V(), n = V(); roll((i / 180 - 1) * 2 * Math.PI, p, h, n); loops.push(p); }
  const trail = new THREE.Line(new THREE.BufferGeometry().setFromPoints(loops), new THREE.LineBasicMaterial({ color: PAL.power, transparent: true, opacity: 0, depthWrite: false })); trail.frustumCulled = false; scene.add(trail);
  const hubAt = V(), aim = V(), aimOut = V(), gone = V(), speed = V(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), eul = new THREE.Euler(0, 0, 0, "YXZ");

  // Camera: offset from the tank, then yaw, pitch and field of view
  const cam = track([
    [0.0, -0.5, -0.95, 4.7, 0.24, 0.94, 58],
    [1.0, -0.5, -0.92, 5.1, 0.24, 0.92, 58],
    [1.75, -0.4, -0.75, 6.6, 0.22, 0.74, 57],
    [2.3, -0.3, -0.30, 8.2, 0.21, 0.36, 54],
    [2.95, -0.2, 0.40, 8.8, 0.20, 0.10, 50],
    [3.8, 0.6, 1.30, 8.0, 0.17, 0.02, 46],
    [4.55, 1.0, 1.70, 7.6, 0.19, -0.01, 47],
    [5.25, 1.5, 4.60, 6.6, 0.22, -0.52, 52],
    [6.0, 1.3, 7.20, 6.4, 0.18, -0.96, 56],
    [6.8, 0.8, 7.40, 7.0, 0.12, -0.97, 56],
    [7.7, -0.4, 4.40, 11.5, 0.07, -0.40, 52],
    [8.3, -0.9, 4.30, 16, 0.06, -0.26, 48],
    [9.0, -1.3, 5.20, 24, 0.06, -0.22, 45],
  ]), c = new Float64Array(6);

  const P = V(), up = V(), q = new THREE.Quaternion(), qs = new THREE.Quaternion(), Y = V(0, 1, 0), Z = V(0, 0, 1), tmp = V(), hang = V();
  const FLIP = new THREE.Quaternion().setFromAxisAngle(Z, Math.PI);
  const podTop = POD_Y + 1.6 + RING, tankTop = TANK_Y + 1.82 + RING;

  const wide = V(), mid = V();
  return {
    marks() {
      if (!hub.visible) return tip.visible ? [["line", mid.copy(tip.position).addScaledVector(wide.set(0, 1, 0).applyQuaternion(tip.quaternion), 7 * tip.scale.x).clone(), 2]] : [];
      const d = camera.position.distanceTo(hub.position), at = (k) => tip.position.clone().lerp(hub.position, k);
      return [["line", at(0.5), d * 0.02], ["end", far2.position.clone(), d * 0.03], ["dip", V(0, 0, 0), d * 0.03]];
    },
    scene, camera, bloom: 0.5,
    update(t) {
      const local = t; t += 1; // starts with the tip already falling
      // Tip path. Down and up follow the same shape: fast high up, nearly still at the ground.
      const down = Math.max(0, T_POD - t), rise = Math.max(0, t - T_LIFT);
      let x, y, z;
      let turn = 0;
      if (t < 3.1) { const h = 11 * down ** 5; turn = -Math.acos(1 - h / ARM); roll(turn, tmp, hubAt, up); x = POD_X + tmp.x; y = podTop + h; z = 0; }
      else if (t < T_LIFT) {
        const go = smooth(3.22, 3.88, t); x = lerp(POD_X, 0, go); z = 0;
        y = lerp(podTop, tankTop, smooth(3.2, 3.7, t)) + 0.72 * smooth(3.1, 3.4, t) * (1 - smooth(3.78, 4.12, t));
      } else {
        const high = (r) => Math.acos(1 - (3.2 * r ** 2 + 8 * r ** 5.85) / ARM); turn = rise < T_TURN ? high(rise) : high(T_TURN) + RATE * (rise - T_TURN);
        roll(turn, tmp, hubAt, up); x = tmp.x; y = tankTop + tmp.y; z = 0;
      }
      P.set(x, y, z);
      // The line stands upright at the ground and leans over either side of it.
      up.set(Math.sin(turn), Math.cos(turn), 0); q.setFromUnitVectors(Y, up);
      tip.position.copy(P); tip.quaternion.copy(q);
      tip.userData.grip(t < 3.6 ? 1 - smooth(3.0, 3.16, t) : smooth(4.12, 4.3, t));

      // Cargo hangs until it is set down. The tank hangs once it is taken, with a small dying swing.
      if (t < T_POD + 0.1) { hang.set(0, -RING - 1.6, 0).applyQuaternion(q); pod.position.copy(P).add(hang); pod.quaternion.copy(q); }
      else { pod.position.set(POD_X, POD_Y, 0); pod.quaternion.identity(); }
      if (rise > 0) {
        qs.setFromAxisAngle(Z, 0.09 * Math.sin(rise * 5) * Math.exp(-rise * 1.1) * smooth(0, 0.3, rise)).premultiply(q);
        hang.set(0, -1.82, 0).applyQuaternion(qs); tmp.set(0, -RING, 0).applyQuaternion(q); tank.position.copy(P).add(tmp).add(hang); tank.quaternion.copy(qs);
      } else { tank.position.set(0, TANK_Y, 0); tank.quaternion.identity(); }

      // Camera rides with the tank
      cam(t, c); const shake = 0.012 * smooth(4.5, 5, t) * (1 - smooth(6.5, 8, t));
      camera.position.set(tank.position.x + c[0], tank.position.y + c[1], tank.position.z + c[2]);
      camera.rotation.set(c[4] + shake * Math.sin(t * 31) * 0.4, c[3] + shake * Math.sin(t * 23 + 1) * 0.4, 0); camera.fov = c[5];
      camera.near = lerp(0.3, 2.5, smooth(5, 6.5, t));
      // Pull back by a steady factor until the whole tether is in view. 
      const g = smooth(5.95, 9.3, t), d0 = 8, d1 = 185000, dist = d0 * (d1 / d0) ** g * lerp(1, 1.24, smooth(9.3, 13.2, t)), far01 = smooth(3000, 60000, dist), spot = smooth(25, 300, dist);
      if (g > 0) {
        qa.copy(camera.quaternion); eul.set(-0.1, 0, 0); qb.setFromEuler(eul); tmp.set(0, 0, -d0).applyQuaternion(qa); aim.copy(camera.position).add(tmp);
        const w = (dist - d0) / (d1 - d0), on = smooth(8.4, 13.2, t); aim.lerp(aimOut.set(lerp(45000, 128000, on), lerp(32000, 6000, on), 0), clamp(w));
        camera.quaternion.slerpQuaternions(qa, qb, smooth(5.95, 8.2, t)); tmp.set(0, 0, dist).applyQuaternion(camera.quaternion); camera.position.copy(aim).add(tmp);
        camera.fov = lerp(c[5], 44, g); camera.near = Math.max(camera.near, dist * 0.02);
      }
      camera.updateMatrixWorld();
      stars.position.copy(camera.position); E.position.copy(camera.position).addScaledVector(earthLeft, 600000); E.userData.drift = t * 0.004;

      light.target.position.copy(t < T_LIFT ? tmp.set(-2, 0, -14) : tmp.set(-2, 0, -14).lerp(tank.position, smooth(20, 60, y))); light.position.copy(light.target.position).addScaledVector(dir, 300);
      const reach = lerp(45, 120, smooth(4.6, 5.6, t)), sc = light.shadow.camera; sc.left = sc.bottom = -reach; sc.right = sc.top = reach; sc.near = 1; sc.far = 700; sc.updateProjectionMatrix(); light.shadow.normalBias = reach * 0.0014;
      fill.intensity = 0.28;
      // Far away, the tip, its load and the hub are drawn larger than life so they stay in sight, and the sun's shadows move to the hub.
      const big = Math.max(1, dist * 0.0085), hubBig = Math.max(1, dist * 0.0085) * far01 + 0.01; tip.scale.setScalar(big); tank.scale.setScalar(big);
      if (big > 1) {
        tank.position.sub(P).multiplyScalar(big).add(P);
        const loose = (turn - LET_GO) / RATE; if (loose > 0) { roll(LET_GO, gone, hubAt, tmp); roll(LET_GO + 0.01, speed, hubAt, tmp); speed.sub(gone).multiplyScalar(100 * RATE); tmp.set(Math.sin(LET_GO), Math.cos(LET_GO), 0); tank.position.copy(gone).addScaledVector(tmp, -2.27 * big).addScaledVector(speed, loose); }
      }
      // The next cargo flies in along the same line the tank leaves on, is caught at the top, and rides down.
      const wait = (turn - CATCH) / RATE; next.visible = warm.visible = wait > -2.4 && far01 > 0; next.scale.setScalar(big);
      if (turn > LET_GO) tip.userData.grip(1 - smooth(0, 0.08, (turn - LET_GO) / RATE) + smooth(-0.05, 0.05, wait));
      if (next.visible) {
        const a = Math.max(turn, CATCH); roll(a, gone, hubAt, tmp); next.position.copy(gone).addScaledVector(tmp, -2.05 * big); next.quaternion.setFromUnitVectors(Y, tmp);
        if (wait < 0) { roll(CATCH + 0.01, speed, hubAt, tmp); speed.sub(gone).multiplyScalar(100 * RATE); next.position.addScaledVector(speed, wait); }
        warm.position.copy(next.position); warm.scale.setScalar(dist * 0.06); warm.material.opacity = 0.9 * smooth(-2.4, -1.8, wait);
      }
      const down2 = (turn - 2 * Math.PI) / RATE; land2.visible = down2 > -0.35; if (land2.visible) { roll(2 * Math.PI, gone, hubAt, tmp); land2.position.copy(gone); land2.scale.setScalar(dist * 0.12); land2.material.opacity = smooth(-0.35, 0.05, down2) * (1 - 0.6 * smooth(0.05, 0.5, down2)); }
      if (far01 > 0) { const b = hubBig * 15; light.target.position.copy(P).addScaledVector(up, ARM); light.position.copy(light.target.position).addScaledVector(dir, b * 3); sc.left = sc.bottom = -b; sc.right = sc.top = b; sc.near = b; sc.far = b * 5; sc.updateProjectionMatrix(); light.shadow.normalBias = b * 0.0014; }

      // Line and lights
      line.userData.set(tmp.copy(P).addScaledVector(up, 2.35 * big), up);
      line.userData.wide(far01);
      const far = camera.position.distanceTo(P);
      hub.visible = far2.visible = trail.visible = far01 > 0; load.visible = spot > 0;
      hub.position.copy(P).addScaledVector(up, ARM); hub.quaternion.copy(q); hub.scale.setScalar(hubBig);
      far2.position.copy(P).addScaledVector(up, ARM + UPPER); far2.quaternion.copy(q).multiply(FLIP); far2.scale.setScalar(big * far01 + 0.01);
      load.position.copy(tank.position); load.scale.setScalar(dist * 0.06 * spot + 0.01); trail.material.opacity = 0.42 * far01;
      spark.position.copy(P).addScaledVector(up, 1); spark.scale.setScalar(far * lerp(0.15, 0.06, smooth(20, 1500, far))); spark.material.opacity = smooth(12, 45, far) * (1 - spot);
      beads.forEach((s, i) => { const d = 26 * 2.3 ** i; s.position.copy(P).addScaledVector(up, d); const e = camera.position.distanceTo(s.position); s.scale.setScalar(Math.max(0.5, e * 0.011)); s.visible = d < ARM && far01 < 1; });
      flash.position.copy(P); flash.position.y -= 0.35; flash.material.opacity = 0.9 * smooth(4.2, 4.3, t) * (1 - smooth(4.3, 4.75, t));
      tip.userData.beacon.material.opacity = 0.35 + 0.3 * smooth(4.25, 4.35, t);
      const cd = Math.hypot(camera.position.x, camera.position.y, camera.position.z); dot.scale.setScalar(cd * 0.05); dot.position.y = 3 + cd * 0.02; dot.material.opacity = 1 * smooth(250, 1200, cd);
      plant.userData.run(t); plant.userData.glow(0.8 + 0.2 * Math.sin(t * 9)); fleet(film(local), cd < 9000); site.update(film(local));

      // A little dust, thrown in clean arcs because there is no air
      dust.visible = t > 2.6 && t < 6;
      if (dust.visible) dust.userData.update((i, a, b, e, o) => {
        const lift = i % 2, t0 = lift ? T_LIFT + 0.03 : 2.78, s = Math.max(0, t - t0 - e * 0.1), ang = a * 6.283, v = 0.5 + 1.5 * b, w = 0.35 + 0.75 * e * b, yy = w * s - 0.81 * s * s;
        o.set((lift ? 0 : POD_X) + Math.cos(ang) * (0.8 + v * s), Math.max(0.03, 0.05 + yy), Math.sin(ang) * (0.8 + v * s)); return s > 0 && yy > 0 ? 0.55 * smooth(0, 0.05, s) : 0;
      });
    },
  };
}

/** Smooth keyed track: rows of [time, ...values]. Tangents are limited so it never overshoots. */
function track(rows) {
  const n = rows.length, w = rows[0].length - 1, m = rows.map((r, i) => Array.from({ length: w }, (_, j) => {
    if (!i || i === n - 1) return 0; const a = (r[j + 1] - rows[i - 1][j + 1]) / (r[0] - rows[i - 1][0]), b = (rows[i + 1][j + 1] - r[j + 1]) / (rows[i + 1][0] - r[0]); return a * b <= 0 ? 0 : 2 * a * b / (a + b);
  }));
  for (let j = 0; j < w; j++) m[n - 1][j] = (rows[n - 1][j + 1] - rows[n - 2][j + 1]) / (rows[n - 1][0] - rows[n - 2][0]);
  return (t, out) => {
    let i = 0; while (i < n - 2 && t > rows[i + 1][0]) i++; const a = rows[i], b = rows[i + 1], d = b[0] - a[0], u = Math.min(1, Math.max(0, (t - a[0]) / d)), v = u * u, x = v * u;
    for (let j = 0; j < w; j++) out[j] = (2 * x - 3 * v + 1) * a[j + 1] + (x - 2 * v + u) * d * m[i][j] + (3 * v - 2 * x) * b[j + 1] + (x - v) * d * m[i + 1][j];
  };
}

/** The whole cable, a straight line that never gets thinner than about a pixel. */
function tether({ THREE, SUN }) {
  const SUNWARD = new THREE.Vector3(...SUN).normalize();
  const N = 90, p = [], ix = []; for (let i = 0; i <= N; i++) { const s = i ? 0.5 * ((ARM + UPPER) / 0.5) ** (i / N) : 0; p.push(s, -1, 0, s, 1, 0); if (i < N) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix);
  const u = { S: { value: SUNWARD }, D: { value: new THREE.Vector3() }, F: { value: 0 } };
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false,
    vertexShader: `uniform vec3 D,S;uniform float F;varying float vS,vE,vT;varying vec2 vL;void main(){vec4 a=viewMatrix*modelMatrix*vec4(0.,0.,0.,1.);vec3 d=normalize(mat3(viewMatrix)*D);vec3 q=a.xyz+d*position.x;vec3 n=normalize(cross(d,q));float w=max(.045,length(q)*mix(.0011,.0026,F));vS=position.y;vE=position.x;vT=smoothstep(15.,60.,length(q));vec3 s=mat3(viewMatrix)*S;vL=vec2(dot(n,s),dot(-normalize(q),s));gl_Position=projectionMatrix*vec4(q+n*w*position.y,1.);}`,
    fragmentShader: `uniform float F;varying float vS,vE,vT;varying vec2 vL;void main(){float e=max(0.,1.-vS*vS),l=max(0.,vS*vL.x+sqrt(e)*vL.y);gl_FragColor=vec4(vec3(1.,.96,.9)*mix(.05+2.4*l,.62,vT),smoothstep(0.,.5,e)*(1.-.6*(1.-F)*smoothstep(3000.,60000.,vE)));
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` }));
  o.frustumCulled = false; o.userData.set = (a, d) => { o.position.copy(a); u.D.value.copy(d); }; o.userData.wide = (f) => { u.F.value = f; }; return o;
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
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nattribute vec2 q;varying vec2 vQ;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvQ=q;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
      varying vec2 vQ;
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
        diffuseColor.rgb=vec3(1.,.98,.95)*max(al,.05);`)
      .replace("#include <normal_fragment_maps>", `normal=normalize(normal-(viewMatrix*vec4(moonV.x,0.,moonV.y,0.)).xyz);`);
  };
  realGround(m, R); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; o.userData.heightAt = h; return o;
}
