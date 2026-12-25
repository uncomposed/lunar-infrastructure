// s03: the base grows round the first lander. More land and stay, panels open, grey soil rides into the plant.
// Then oxygen runs: newer landers refill for their own next trip while blue fills the first tank. Ends where s04 begins.
import { landers, nearPad } from "../landers.js";
const R = 300000;

export function create(kit) {
  const { THREE, PAL, clamp, lerp, smooth, easeOut } = kit;
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 16 / 9, 0.3, 2e6);
  const { light, fill, dir } = kit.sun(scene, undefined, { reach: 34, fill: 0.07 });
  fill.intensity = 0.28;
  light.target.position.set(-2, 0, -5); light.position.copy(light.target.position).addScaledVector(dir, 300); light.shadow.camera.far = 700; light.shadow.mapSize.set(4096, 4096);
  const stars = kit.stars(1.2e6); scene.add(stars);
  const E = kit.earth(72000, kit.SUN_DIR ?? new THREE.Vector3(...kit.SUN).normalize()), eDir = new THREE.Vector3(-0.5, 0.02, -1).normalize(); E.rotation.set(0.35, 3.6, 0.1); scene.add(E); // as in s04

  const land = ground(kit); scene.add(land);
  const H = land.userData.heightAt;
  const add = (o, x, y, z) => { o.position.set(x, y, z); scene.add(o); return o; };
  const d = new THREE.Object3D();

  const plant = add(kit.plant(), -9, H(-9, -15), -15); plant.rotation.y = 0.35;
  const fleet = landers(scene, H, [[{ down: -1, up: 99 }], [{ down: 0.9, up: 99 }], [{ down: 1.9, up: 99 }],
    [{ down: 3.1, up: 6.7, fill: [4.9, 6.2] }, { down: 9.3, up: 99 }], [{ down: 4.2, up: 7.9, fill: [5.9, 7.3] }]]);
  const panels = [[9, -17, 0.2], [18, -20, 0.2]].map(([x, z, a]) => { const p = add(kit.panel(), x, H(x, z), z); p.rotation.y = a - 0.9; return p; });

  // The base dressing from s04: panel farm, landing lamps, rocks. Same placements.
  const inst = (geo, mat, list, shadow = true) => { const m = new THREE.InstancedMesh(geo, mat, list.length); list.forEach((f, i) => { d.position.set(0, 0, 0); d.rotation.set(0, 0, 0); d.scale.set(1, 1, 1); f(d); d.updateMatrix(); m.setMatrixAt(i, d.matrix); }); m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; scene.add(m); return m; };
  const farm = []; for (let i = 0; i < 9; i++) for (let j = 0; j < 6; j++) { const x = -62 + i * 9 - j * 2, z = -52 - j * 10; farm.push([x, H(x, z), z]); }
  const leaves = inst(new THREE.BoxGeometry(7, 3.4, 0.08), kit.std(0x122a5c, { metalness: 0.6, roughness: 0.22, emissive: 0x06112e }), farm.map(() => () => {}));
  inst(new THREE.CylinderGeometry(0.1, 0.15, 2.6, 6), kit.std(PAL.metal), farm.map(([x, y, z]) => (o) => o.position.set(x, y + 1.3, z)));
  const lamps = []; for (const cx of [-4.6, 0]) for (let i = 0; i < 8; i++) { const a = (i + 0.5) * Math.PI / 4; lamps.push([cx + 2.05 * Math.cos(a), 2.05 * Math.sin(a)]); }
  inst(new THREE.CylinderGeometry(0.06, 0.09, 0.22, 8), kit.lit(PAL.power, 1.7), lamps.map(([x, z]) => (o) => o.position.set(x, H(x, z) + 0.1, z)), false);
  const stone = new THREE.IcosahedronGeometry(1, 1), rr = kit.rng(41), rp = stone.attributes.position;
  for (let i = 0; i < rp.count; i++) { const f = 0.75 + 0.5 * kit.noise(rp.getX(i) * 2 + 9, rp.getY(i) * 2 + rp.getZ(i) * 3 + 9, 4); rp.setXYZ(i, rp.getX(i) * f, rp.getY(i) * f * 0.7, rp.getZ(i) * f); } stone.computeVertexNormals();
  inst(stone, kit.std(0x77736d, { roughness: 1, metalness: 0, flatShading: true }), Array.from({ length: 420 }, () => { const a = rr() * 6.283, q = 5 + 110 * rr() ** 1.6, s = 0.05 + 0.75 * rr() ** 7, y = rr() * 6; return (o) => { const x = q * Math.cos(a) - 2, z = q * Math.sin(a); o.position.set(x, H(x, z) + s * 0.15, z); o.rotation.y = y; o.scale.setScalar(nearPad(x, z) ? 0 : s); }; }));
  // Sun glints: one per farm column, one on each near panel.
  const glint = (x, y, z, at, size) => { const g = add(kit.glow(PAL.power, size, 1.3), x, y, z); return { g, at }; };
  const glints = [...Array.from({ length: 9 }, (_, i) => { const [x, y, z] = farm[i * 6]; return glint(x - 1, y + 3.2, z + 1.2, 0.2 + i * 0.11, 8); }),
    ...panels.map((p, i) => glint(p.position.x - 1.2, p.position.y + 3.3, p.position.z + 0.8, 1.2 + i * 0.15, 5))];
  const leaf = new THREE.Object3D(); leaf.rotation.order = "YXZ";

  // Soil conveyor, in the plant's own coordinates.
  const frame = kit.std(PAL.metal, { metalness: 0.6, roughness: 0.5 }), belt = kit.std(0x23262c, { roughness: 0.9, metalness: 0.05 });
  const A = V(-10, 0.6, 0), B = V(-4.7, 6.3, 0), span = V().subVectors(B, A), len = span.length(), slope = Math.atan2(span.y, span.x);
  const bed = kit.mesh(new THREE.BoxGeometry(len, 0.16, 1.25), belt); bed.position.copy(A).addScaledVector(span, 0.5); bed.rotation.z = slope; plant.add(bed);
  for (const z of [-0.7, 0.7]) plant.add(kit.strut(V(A.x, A.y + 0.15, z), V(B.x, B.y + 0.15, z), 0.09, frame));
  for (const u of [0.35, 0.7]) for (const z of [-0.6, 0.6]) plant.add(kit.strut(V(A.x + span.x * u, 0, z * 1.8), V(A.x + span.x * u, A.y + span.y * u, z), 0.08, frame));
  const soil = new THREE.MeshStandardMaterial({ color: 0x5d564e, roughness: 1, flatShading: true });
  const rock = new THREE.IcosahedronGeometry(1, 0);
  const N = 90, clods = new THREE.InstancedMesh(rock, soil, N); clods.castShadow = true; clods.frustumCulled = false; plant.add(clods);
  const r = kit.rng(31), R = Array.from({ length: N }, () => [r(), r(), r()]);
  // Heap at the foot of the belt, waiting to go in.
  const heap = new THREE.InstancedMesh(rock, soil, 110); heap.castShadow = heap.receiveShadow = true; plant.add(heap);
  for (let i = 0; i < 110; i++) {
    const a = r() * 6.2832, q = Math.sqrt(r()) * 1.9, s = 0.2 + 0.28 * r();
    d.position.set(-10.7 + q * Math.cos(a), Math.max(0.05, (1.9 - q) * 0.62 * r() + 0.1), q * Math.sin(a)); d.rotation.set(r() * 6, r() * 6, 0); d.scale.setScalar(s); d.updateMatrix(); heap.setMatrixAt(i, d.matrix);
  }
  // Furnace mouth that warms up.
  const ember = kit.mesh(new THREE.TorusGeometry(1.53, 0.14, 10, 48), new THREE.MeshBasicMaterial({ color: 0x000000, toneMapped: false }), -2.55, 2.4, 0);
  ember.rotation.set(0, Math.PI / 2, 0); ember.castShadow = false; plant.add(ember);
  const fire = kit.glow(PAL.fire, 6, 0.9); fire.position.set(-2.7, 2.4, 1.7); plant.add(fire);

  const TY = 1.49;
  const tank = kit.tank(); tank.position.set(0, TY, 0); scene.add(tank);
  const [glass, core] = tank.children, halo = tank.children.find((c) => c.isSprite), lamp = tank.children.find((c) => c.isPointLight);
  const emptyGlass = new THREE.Color(0x0a0f18), fullGlass = glass.material.color.clone();

  // Hose from the plant to a coupling low on the tank.
  plant.updateMatrixWorld(true);
  const gy = (x, z, h = 0.25) => V(x, H(x, z) + h, z);
  const port = plant.localToWorld(V(2.6, 0.9, 2.2)), foot = plant.localToWorld(V(3, 0, 4));
  const path = new THREE.CatmullRomCurve3([port, gy(foot.x, foot.z), gy(-4.6, -7.5), gy(-3.8, -2.2), gy(-2.3, 0.1, 0.6), V(-0.7, TY - 0.2, 0.15)], false, "centripetal");
  const SEG = 200, RAD = 10, hoseGeo = new THREE.TubeGeometry(path, SEG, 0.17, RAD), hp = hoseGeo.attributes.position, rest = hp.array.slice();
  const hose = kit.mesh(hoseGeo, kit.std(0x9aa3ad, { metalness: 0.6, roughness: 0.45 })); hose.frustumCulled = false; scene.add(hose);
  const nozzle = kit.mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.4, 16), frame); scene.add(nozzle);
  const pts = path.getSpacedPoints(SEG), Y = V(0, 1, 0), tan = V();
  const P = 9, pulses = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.23, 0.23, 0.9, 12), kit.lit(PAL.oxygen, 1.7), P); pulses.frustumCulled = false; scene.add(pulses);
  const pulseGlow = Array.from({ length: P }, () => { const g = kit.glow(PAL.oxygen, 1.7, 0.7); scene.add(g); return g; });

  // Coupling left on the tank side of the joint, and a breath of vapour as it parts.
  const vapour = kit.particles(60, PAL.oxygen, 0.3, { seed: 9, additive: true, opacity: 0.8 }); scene.add(vapour);
  const drag = V(-0.97 + 0.19, 0, 0.24 + 0.78).normalize();
  let now = 0;
  const hiss = (i, a, b, c, out) => {
    const s = now - 4.5 - c * 0.1, v = 0.6 + 2 * b, q = a * 6.283;
    out.set(-0.95 - v * s * (0.6 + 0.4 * Math.cos(q)), TY - 0.2 + v * s * 0.6 * Math.sin(q), 0.15 + v * s * 0.6 * Math.cos(q * 2));
    return s > 0 ? Math.max(0, 1 - s / 0.4) : 0;
  };

  // Camera: wide on the waking plant, then one push to the tank. It ends on s04's
  // heading with the tank right of centre, so s04 reads as a tilt up to the sky.
  const p0 = V(-11, 12.5, 32), p0b = V(-8, 10.5, 26), p1 = V(0.65, 0.8, 8.55);
  const l0 = V(4, 2, -24), look = V(), from = V();
  const l1 = V(p1.x - 10 * Math.sin(0.24) * Math.cos(0.128), p1.y + 10 * Math.sin(0.128), p1.z - 10 * Math.cos(0.24) * Math.cos(0.128));
  const ease = (x) => { const u = clamp(x); return u * u * u * (u * (u * 6 - 15) + 10); };

  function update(T) {
    // T is the shot's clock. The base wakes about a second in; the hose pops off in the last half second.
    fleet(T); let t = Math.max(0, T - 0.8);
    for (let i = 0; i < farm.length; i++) {
      const [x, y, z] = farm[i], k = easeOut((t - 0.05 - (x + 72) / 80) / 0.6);
      leaf.position.set(x, y + 2.6, z); leaf.rotation.set(lerp(0.85, -0.6, k), -0.9 * k, 0); leaf.scale.set(lerp(0.08, 1, k), 1, 1); leaf.updateMatrix(); leaves.setMatrixAt(i, leaf.matrix);
    }
    leaves.instanceMatrix.needsUpdate = true;
    panels.forEach((p, i) => { const k = easeOut((t - 0.8 - i * 0.18) / 0.65); p.userData.open(k); p.userData.arm.rotation.x = lerp(0.85, -0.5, k); });
    for (const { g, at } of glints) { const a = smooth(at, at + 0.25, t) * (1 - smooth(at + 0.3, at + 0.9, t)); g.material.opacity = a; g.visible = a > 0.01; }

    // Drum and belt spin up together.
    const run = t < 0.8 ? t * t / 1.6 : t - 0.4;
    plant.userData.run(run * 1.6);
    const heat = smooth(0.4, 1.8, t), cool = smooth(2.6, 4.2, t);
    plant.userData.glow(0.85 * heat);
    ember.material.color.set(PAL.fire).multiplyScalar(0.03 + 1.6 * heat);
    fire.material.opacity = heat * (1 - 0.6 * cool) * (0.85 + 0.15 * Math.sin(t * 9));

    for (let i = 0; i < N; i++) {
      const [a, b, c] = R[i], u = ((i / N + run * 0.24) % 1) * 1.14;
      if (u < 1) d.position.set(A.x + span.x * u, A.y + span.y * u + 0.28, (a - 0.5) * 0.8);
      else { const f = (u - 1) / 0.14; d.position.set(lerp(B.x, -3.6 + (b - 0.5), f), B.y + 0.28 + 0.5 * f - 2 * f * f, (a - 0.5) * (0.8 + f)); }
      d.rotation.set(b * 6 + u * 3, c * 6, 0); d.scale.setScalar(0.19 + 0.18 * c); d.updateMatrix(); clods.setMatrixAt(i, d.matrix);
    }
    clods.instanceMatrix.needsUpdate = true;

    // Tank level.
    t = T - 5; now = t;
    const x = clamp((t - 0.2) / 4.3), f = lerp(x, x * x * (3 - 2 * x), 0.6), full = smooth(4.3, 4.5, t) * (1 - smooth(4.5, 4.9, t));
    tank.userData.fill(f);
    core.visible = f > 0.004;
    halo.visible = f > 0.004; halo.position.y = core.position.y; halo.material.opacity = f;
    halo.scale.setScalar(5.2 + 1.2 * full);
    lamp.intensity = 4 * f + 8 * full;
    glass.material.color.lerpColors(emptyGlass, fullGlass, f); glass.material.opacity = lerp(0.72, 0.22, f);

    // The hose pops off the full tank, falls, and is dragged out of the bottom left.
    const pop = smooth(4.5, 4.58, t), drop = clamp((t - 4.52) / 0.2) ** 2, away = clamp((t - 4.66) / 0.3) ** 2;
    for (let i = 0; i <= SEG; i++) {
      const w = smooth(0.78, 1, i / SEG);
      for (let j = i * (RAD + 1), e = j + RAD; j <= e; j++) hp.setXYZ(j, rest[j * 3] - 0.55 * pop * w, rest[j * 3 + 1] - (TY - 0.45) * drop * w * w, rest[j * 3 + 2] + 0.2 * pop * w);
    }
    hp.needsUpdate = true;
    hose.position.copy(drag).multiplyScalar(24 * away); hose.visible = away < 1;
    nozzle.visible = hose.visible; nozzle.position.copy(pts[SEG]); nozzle.position.x -= 0.55 * pop; nozzle.position.y -= (TY - 0.45) * drop; nozzle.position.z += 0.2 * pop; nozzle.position.add(hose.position);
    nozzle.quaternion.setFromUnitVectors(Y, tan.subVectors(pts[SEG], pts[SEG - 3]).normalize());
    vapour.visible = t > 4.5; if (vapour.visible) vapour.userData.update(hiss);

    // Blue packets: the first one reaches the tank as filling starts.
    for (let i = 0; i < P; i++) {
      const s = (t + 0.5) * 1.1 - i / P, on = s > 0 && t < 4.48, u = s % 1, k = Math.min(SEG - 1, Math.max(1, Math.floor(u * SEG)));
      if (on) { d.position.lerpVectors(pts[k], pts[k + 1], clamp(u * SEG - k)); d.quaternion.setFromUnitVectors(Y, tan.subVectors(pts[k + 1], pts[k - 1]).normalize()); d.scale.setScalar(1); }
      else d.scale.setScalar(0);
      d.updateMatrix(); pulses.setMatrixAt(i, d.matrix);
      pulseGlow[i].visible = on; pulseGlow[i].position.copy(d.position);
    }
    pulses.instanceMatrix.needsUpdate = true;

    from.lerpVectors(p0, p0b, smooth(0, 6, T));
    camera.position.lerpVectors(from, p1, ease((T - 4.4) / 5.6));
    look.lerpVectors(l0, l1, ease((T - 4.2) / 5.2));
    light.target.position.set(10, 0, -28).lerp(d.position.set(-2, 0, -14), smooth(6, 9.5, T)); light.position.copy(light.target.position).addScaledVector(dir, 300);
    const reach = lerp(72, 45, smooth(6, 9.5, T)), sc = light.shadow.camera; sc.left = sc.bottom = -reach; sc.right = sc.top = reach; sc.updateProjectionMatrix(); light.shadow.normalBias = reach * 0.0014;
    camera.lookAt(look);
    camera.fov = lerp(46, 50, ease((T - 4.4) / 5.6));
    camera.updateProjectionMatrix();
    stars.position.copy(camera.position); E.position.copy(camera.position).addScaledVector(eDir, 600000);
  }
  return { scene, camera, update, bloom: 0.36 };
}

/** One curved surface: the kit's cratered ground in the middle, hills beyond, a sphere at large scale. Fine relief is in the shader. */
export function ground({ THREE, moonGround, noise, fbm, smooth, realGround }) {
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
