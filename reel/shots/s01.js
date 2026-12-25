import { ROOF } from "../landers.js";
// s01: a rocket climbs out of dawn, its upper stage tips over into orbit and turns out to be the first
// in a very long queue of propellant tankers, all waiting to fill one ship with one small orange cargo.
// Nothing cuts: the tanker we follow stays at the origin, and Earth and sky are ray-traced behind it
// from the real altitude (in km), so the horizon bends by itself.
// One ship plus four tankers: about the 4.9 tonnes launched per tonne landed that the counter shows.
const DOCK = [2.75, 3.3, 3.85, 4.4], GAP = 34, QUEUE = 4, BASE = -52, HOLD = 0.14;

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth, std, mesh: M } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(45, 16 / 9, 1, 40000);
  const sky = backdrop(k); scene.add(sky);
  const stars = k.stars(20000, 1700), sp = stars.geometry.attributes.position;
  for (let i = 0; i < sp.count; i++) if (sp.getY(i) < -20000 * 0.315) sp.setXYZ(i, 0, 21000, 0); // none in front of Earth
  scene.add(stars);
  const { light, fill } = k.sun(scene, undefined, { reach: 75 });
  light.shadow.normalBias = 0.12;

  // Train: local +y is the way we fly. It turns from straight up to level.
  const train = new THREE.Group(); scene.add(train);
  const frost = std(0xffffff, { roughness: 0.75, metalness: 0, map: frostMap(k) }), dark = std(0x2b2f36, { metalness: 0.2, roughness: 0.6 }), white = std(0xe9ebee, { metalness: 0.05, roughness: 0.55 });
  const cyl = (a, b, h, y = 0, n = 40, open = false) => new THREE.CylinderGeometry(a, b, h, n, 1, open).translate(0, y, 0);
  const bell = (x, y, z, r = 0.8, h = 2) => new THREE.CylinderGeometry(r * 0.4, r, h, 20, 1, true).translate(x, y, z);

  // Tanker: about 20 long, 6 wide. The booster, the queue and the leavers all share this shape.
  const nose = []; for (let i = 0; i <= 14; i++) { const a = i / 14; nose.push(new THREE.Vector2(3 - 2.05 * a ** 2.1, 6 + 4.4 * a)); }
  const skin = join(THREE, [cyl(3, 3, 14, -1), new THREE.LatheGeometry(nose, 40)]);
  const trim = join(THREE, [cyl(3.05, 3.05, 0.5, -8.2), cyl(3.04, 3.04, 0.22, -2.4), cyl(3.04, 3.04, 0.22, 3.4), cyl(3.04, 3.04, 0.35, 6), cyl(0.95, 0.95, 0.7, 10.6), cyl(2.7, 2.1, 0.6, -8.7), bell(1.2, -10, 0), bell(-0.6, -10, 1.04), bell(-0.6, -10, -1.04)]);
  dark.side = 2;
  const inst = (g, m) => { const o = new THREE.InstancedMesh(g, m, QUEUE); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; train.add(o); return o; };
  const skins = inst(skin, frost), trims = inst(trim, dark);

  // Booster
  const booster = new THREE.Group(); train.add(booster);
  const fin = new THREE.Shape(); fin.moveTo(0, 0); fin.lineTo(3.4, -4); fin.lineTo(3.4, -6.5); fin.lineTo(0, -6); fin.closePath();
  const fins = []; for (let i = 0; i < 4; i++) fins.push(new THREE.ExtrudeGeometry(fin, { depth: 0.3, bevelEnabled: false }).translate(2.9, -43, -0.15).rotateY(i * Math.PI / 2 + 0.6));
  const bells = []; for (let i = 0; i < 6; i++) bells.push(bell(1.9 * Math.cos(i * 1.047), -51.2, 1.9 * Math.sin(i * 1.047), 0.85, 2.2)); bells.push(bell(0, -51.2, 0, 0.85, 2.2));
  booster.add(M(cyl(3, 3, 37, -31.5), white), M(join(THREE, [cyl(3.02, 3.02, 3.4, -11.2, 40, true), cyl(3.04, 3.04, 0.5, -24), cyl(3.04, 3.04, 0.5, -37), cyl(3.05, 3.25, 1.6, -49.4), ...bells, ...fins]), dark));

  // The one ship: a bare dark tank that frosts white from the tail as each tanker empties into it
  const ship = new THREE.Group(); train.add(ship);
  const hull = std(0x474c55, { metalness: 0.25, roughness: 0.5 }), SEG = 4.125, S0 = 14;
  ship.add(M(cyl(2.92, 2.92, SEG * 4, S0 + SEG * 2), hull), M(cyl(2.2, 1.1, 2.4, 12.6), dark), M(cyl(1.05, 1.05, 0.5, 11.25), white), M(cyl(2.1, 3, 1.8, S0 + SEG * 4 + 0.9), white));
  for (let i = 0; i <= 4; i++) ship.add(M(cyl(3.12, 3.12, 0.34, S0 + SEG * i), dark));
  const level = M(cyl(3.03, 3.03, 1, 0.5), frost); level.position.y = S0; ship.add(level);
  const top = S0 + SEG * 4 + 1.6, lander = k.lander(); lander.position.y = top - 0.9; lander.scale.setScalar(1.02); ship.add(lander);
  ship.userData.is = "ship-1"; const pod = k.cargoPod("pod-0-0"); pod.scale.setScalar(1.02); pod.position.y = top - 0.9 + 1.02 * ROOF; ship.add(pod);
  const rim = std(PAL.white, { metalness: 0.1 }); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; ship.add(k.strut(V(2 * Math.cos(a), top - 0.2, 2 * Math.sin(a)), V(1.8 * Math.cos(a), top + 1.6, 1.8 * Math.sin(a)), 0.12, rim)); }

  // Fire, smoke, tower
  const main = plume(THREE), upper = plume(THREE); main.position.y = BASE; upper.position.y = -11; train.add(main, upper); upper.material.uniforms.tint.value.set(0.85, 0.85, 0.9);
  const hot = k.glow(0xffb070, 60, 1.0), hot2 = k.glow(0xcfe0ff, 18, 1.6); hot.position.y = BASE - 5; hot2.position.y = -12; train.add(hot, hot2);
  const smoke = puffs(THREE, 420); train.add(smoke);
  const tower = new THREE.Group(), T = std(0x30343a, { metalness: 0.3 }), bars = []; scene.add(tower);
  for (const [x, z] of [[-3, -3], [3, -3], [-3, 3], [3, 3]]) bars.push(new THREE.BoxGeometry(0.7, 74, 0.7).translate(x, 37, z));
  for (let y = 4; y < 74; y += 7) for (const s of [-3, 3]) bars.push(new THREE.BoxGeometry(6, 0.4, 0.4).translate(0, y, s), new THREE.BoxGeometry(0.4, 0.4, 6).translate(s, y, 0), new THREE.BoxGeometry(9, 0.3, 0.3).rotateZ(0.86).translate(0, y + 3.5, s));
  for (const y of [30, 52]) bars.push(new THREE.BoxGeometry(9, 1.2, 1.6).translate(6, y, 0));
  tower.add(M(join(THREE, bars), T)); const lamps = [20, 45, 75].map((y) => { const g = k.glow(0xfff1dc, 7, 1.6); g.position.y = y; tower.add(g); return g; });

  const vent = k.particles(240, 0xe8eef5, 2.2, { seed: 4, opacity: 0.5 }); train.add(vent);
  const burn = DOCK.map(() => { const g = k.glow(0xdfe9ff, 9, 1.5); train.add(g); return g; });

  // Altitude as log10 km
  const alt = track([[0, -2.0], [0.4, -1.5], [0.8, -0.65], [1.2, 0.8], [1.6, 1.72], [2.1, 2.35], [2.7, 2.6], [5, 2.62]]);
  // Camera: position, look-at point, field of view. The tanker we follow is at the origin.
  const cam = track([
    [0.0, 22, -48, 116, -3, -20, 0, 50],
    [0.6, 20, -44, 122, -2, -32, 0, 50],
    [1.1, 14, -8, 132, 0, -36, 0, 50],
    [1.6, 10, 30, 122, 2, -20, 0, 48],
    [2.1, 24, 34, 84, 8, -4, 0, 48],
    [2.7, 62, 22, 50, 6, -3, -4, 46],
    [3.5, 65, 19, 39, -1, -5, -8, 46],
    [5.0, 68, 16, 29, -3, -5, -11, 46],
  ]);
  const c = new Float64Array(7), a1 = new Float64Array(1), look = V(), d = V(), o = new THREE.Object3D(), warm = new THREE.Color(0xff9a5c), day = new THREE.Color(0xfff4e6);
  const suns = track([[0, -0.62, 0.05, -0.8], [1.1, -0.8, 0.1, -0.62], [1.8, -0.95, 0.3, 0.05], [2.6, -0.35, 0.55, 0.75], [5, -0.3, 0.57, 0.77]]), s3 = new Float64Array(3);
  let now = 0;
  const ventAt = (i, a, b, e, out) => {
    const j = i % QUEUE, s = now - DOCK[j] - (i % 2 ? HOLD : 0) - 0.05 * a, ang = b * 6.283, v = 10 + 26 * e;
    out.set(Math.cos(ang) * (1.2 + v * s), 11 + (a - 0.5) * 7 * s, Math.sin(ang) * (1.2 + v * s)); return s > 0 && s < 0.4 ? 0.55 * (1 - s / 0.4) ** 1.5 : 0;
  };

  return {
    scene, camera, bloom: 0.45,
    // What a paused film can point at besides the tagged models: [card, place, radius]
    marks(t) {
      train.updateWorldMatrix(true, true); if (t < 1.95) return [["rocket", train.localToWorld(V(0, -30, 0)), 16], ["earth", camera.localToWorld(V(75, -18, -140)), 30]];
      const out = [["ship", train.localToWorld(V(0, ship.position.y + S0 + SEG * 2, 0)), 7]];
      for (let j = 0; j < QUEUE; j++) { skins.getMatrixAt(j, o.matrix); if (o.matrix.elements[0] ** 2 + o.matrix.elements[1] ** 2 > 0.01) out.push(["tanker", train.localToWorld(V().setFromMatrixPosition(o.matrix)), 8]); }
      return out;
    },
    update(t) {
      now = t; alt(t, a1); const h = 10 ** a1[0], pitch = Math.PI / 2 * smooth(1.25, 2.45, t), air = Math.exp(-h / 12);
      train.rotation.z = -pitch;
      cam(t, c); const shake = 0.35 * (1 - smooth(1.2, 2, t));
      camera.position.set(c[0] + shake * Math.sin(t * 9) * 0.5, c[1] + shake * Math.sin(t * 7 + 1), c[2]); look.set(c[3], c[4], c[5]); camera.fov = c[6]; camera.lookAt(look);

      suns(t, s3); d.set(s3[0], s3[1], s3[2]).normalize(); const up = smooth(0.08, 0.4, d.y);
      light.target.position.set(lerp(0, 5, smooth(2, 2.6, t)), lerp(-22, 0, smooth(1.6, 2.4, t)), 0); light.position.copy(light.target.position).addScaledVector(d, 300);
      light.color.copy(warm).lerp(day, up); light.intensity = lerp(2.6, 5, up);
      fill.color.setHex(0x7f93c4); fill.groundColor.setHex(0x8fb0d8); fill.intensity = lerp(0.22, 0.95, air);
      const u = sky.material.uniforms; u.S.value.copy(d); u.h.value = h; u.off.value.set(26 * t, 4 * t); u.fire.value = air * smooth(0, 0.3, t);
      stars.position.copy(camera.position); stars.material.opacity = smooth(60, 260, h);

      // Climb
      const sep = Math.max(0, t - 1.95), on = sep > 0 ? 0 : 1;
      booster.position.y = main.position.y = -210 * sep ** 1.6; main.position.y += BASE; booster.position.x = 260 * sep * sep; booster.rotation.z = -0.8 * sep; booster.visible = t < 2.75;
      main.visible = hot.visible = on > 0; const thin = smooth(8, 90, h), flick = 1 + 0.03 * Math.sin(t * 9) + 0.02 * Math.sin(t * 14);
      main.scale.set(lerp(3, 9, thin), lerp(48, 78, thin) * flick, lerp(3, 9, thin)); main.material.uniforms.k.value = lerp(1.15, 0.6, thin); main.material.uniforms.t.value = t;
      hot.scale.setScalar(lerp(62, 46, thin) * flick); hot.material.opacity = lerp(0.7, 0.45, thin);
      const kick = smooth(2.02, 2.1, t) * (1 - smooth(2.42, 2.55, t)); upper.visible = hot2.visible = kick > 0; upper.scale.set(4.5, 30 * flick, 4.5); upper.material.uniforms.k.value = 0.5 * kick; upper.material.uniforms.t.value = t; hot2.material.opacity = kick * 0.8;
      smoke.visible = h < 90; const su = smoke.material.uniforms; su.s.value = 0.35 * t + 0.45 * t * t; su.g.value = h * 1000; su.a.value = 1 - smooth(18, 80, h); su.wide.value = 1 + smooth(3, 50, h) * 1.8;
      tower.visible = h < 0.6; tower.position.set(-19, BASE - h * 1000, -8);

      // Queue: each step brings the next tanker up to the ship
      let step = 0; for (let i = 1; i < QUEUE; i++) step += smooth(DOCK[i] - 0.25, DOCK[i], t);
      const near = 1 - smooth(1.7, 2.72, t), back = 5200 * near ** 2, ahead = 1500 * (1 - clamp((t - 1.9) / 0.85)) ** 2.4;
      for (let j = 0; j < QUEUE; j++) {
        const s = t - DOCK[j] - HOLD; o.rotation.set(0, j * 1.3, 0); o.scale.setScalar(1);
        const q = j ? (j - step) * GAP + back : 0;
        o.position.set(q * q / 8000, -q, q * q / 6500); o.rotation.set(q / 3250, j * 1.3, q / 4000, "ZXY");
        if (s > 0) { o.position.set(9.5 * smooth(-0.05, 0.19, s) + 26 * s * s, -330 * s * s, 60 * s * s); o.rotation.set(0, j * 1.3, 0.5 * smooth(0, 0.6, s), "ZXY"); }
        if (j && t < 1.95) o.scale.setScalar(0);
        o.updateMatrix(); skins.setMatrixAt(j, o.matrix); trims.setMatrixAt(j, o.matrix);
        { const g = burn[j]; g.visible = s > 0.12; g.position.set(0, -11.5, 0).applyMatrix4(o.matrix); g.material.opacity = smooth(0.12, 0.2, s) * (1 - smooth(0.7, 1.2, s)); }
      }
      skins.instanceMatrix.needsUpdate = trims.instanceMatrix.needsUpdate = true;

      ship.visible = t > 1.92; ship.position.y = ahead;
      let f = 0; for (let i = 0; i < QUEUE; i++) f += smooth(DOCK[i] + 0.02, DOCK[i] + 0.27, t); level.visible = f > 0; level.scale.y = Math.max(0.001, f * SEG);
      vent.visible = t > 2.7; if (vent.visible) vent.userData.update(ventAt);
    },
  };
}

/** Smooth keyed track, as in s04: rows of [time, ...values], never overshoots. */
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

/** Merge geometries so each vehicle is only a couple of draw calls. */
function join(THREE, list) {
  const g = new THREE.BufferGeometry(), parts = list.map((x) => x.index ? x.toNonIndexed() : x);
  for (const [name, n] of [["position", 3], ["normal", 3], ["uv", 2]]) { const a = new Float32Array(parts.reduce((s, p) => s + p.attributes[name].array.length, 0)); let i = 0; for (const p of parts) { a.set(p.attributes[name].array, i); i += p.attributes[name].array.length; } g.setAttribute(name, new THREE.BufferAttribute(a, n)); }
  return g;
}

/** Patchy frost, a little streaked along the tank. */
function frostMap({ THREE, fbm, clamp }) {
  const w = 256, c = document.createElement("canvas"); c.width = c.height = w; const x = c.getContext("2d"), im = x.createImageData(w, w);
  for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) {
    const e = Math.min(i, w - i) / 128, v = 0.84 + 0.2 * clamp((fbm(e * 9, j / 60, 3) - 0.3) * 2.6) - 0.07 * fbm(e * 40, j / 9, 9), p = (j * w + i) * 4;
    im.data[p] = 255 * v * 0.985; im.data[p + 1] = 255 * v; im.data[p + 2] = 255 * v; im.data[p + 3] = 255;
  }
  x.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}

/** Engine flame: unit cone hanging from its top. Scale it to size; k sets brightness. */
function plume(THREE) {
  const pts = []; for (let i = 0; i <= 24; i++) { const a = i / 24; pts.push(new THREE.Vector2(0.75 + 0.55 * Math.sin(Math.min(1, a * 2.2) * 1.57) - 0.9 * a * a, -a)); }
  const o = new THREE.Mesh(new THREE.LatheGeometry(pts, 40), new THREE.ShaderMaterial({ uniforms: { tint: { value: new THREE.Vector3(1, 0.36, 0.1) }, k: { value: 1 }, t: { value: 0 } }, transparent: true, depthWrite: false, side: 2, blending: THREE.AdditiveBlending,
    vertexShader: `varying float a,e;void main(){a=-position.y;vec3 n=normalize(normalMatrix*normal);vec4 p=modelViewMatrix*vec4(position,1.);e=abs(dot(n,normalize(p.xyz)));gl_Position=projectionMatrix*p;}`,
    fragmentShader: `uniform vec3 tint;uniform float k,t;varying float a,e;void main(){float s=pow(max(1.-a,0.),1.7);float d=.88+.12*sin(a*38.-t*14.);vec3 c=mix(tint,vec3(1.,.82,.55),clamp(s*e,0.,1.));gl_FragColor=vec4(c*k*s*d*pow(e,1.6)*2.6,1.);}` }));
  o.frustumCulled = false; return o;
}

/** Exhaust column. Puffs run down from the nozzle and roll outward where they meet the ground. All motion is in the shader. */
function puffs(THREE, n) {
  const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(2, 2), r = new Float32Array(n * 4);
  g.index = q.index; g.setAttribute("position", q.attributes.position); g.instanceCount = n;
  for (let i = 0; i < n; i++) r.set([(i + 0.5) / n, (i * 0.61803) % 1, (i * 0.75488) % 1, (i * 0.56984) % 1], i * 4);
  g.setAttribute("r", new THREE.InstancedBufferAttribute(r, 4));
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { s: { value: 0 }, g: { value: 0 }, a: { value: 1 }, wide: { value: 1 } },
    vertexShader: `attribute vec4 r;uniform float s,g,wide;varying vec2 v;varying float al,hot,sd;void main(){float x=fract(r.x+s);float d=8.+460.*pow(x,1.5);float over=max(0.,d-g);d=min(d,g);
      float A=r.y*6.283;float sz=(3.2+.075*d*(.6+r.z))*wide+min(over,150.)*.12;float R=(.05*d*r.w)*wide+over*(.35+.35*r.z);
      vec3 p=vec3(cos(A)*R,${BASE.toFixed(1)}-d+min(sz*.6+over*.1*r.w,24.)*step(.01,over),sin(A)*R);
      vec4 q=modelViewMatrix*vec4(p,1.);float ro=r.z*6.283+x*2.;q.xy+=mat2(cos(ro),sin(ro),-sin(ro),cos(ro))*position.xy*sz;v=position.xy;sd=r.w*40.;al=smoothstep(0.,.05,x)*smoothstep(1.,.75,x);hot=exp(-(d+over*.8)/55.);gl_Position=projectionMatrix*q;}`,
    fragmentShader: `uniform float a;varying vec2 v;varying float al,hot,sd;float H(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float N(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}
      void main(){float n=.6*N(v*2.+sd)+.3*N(v*5.+sd)+.15*N(v*11.);float m=smoothstep(.05,.75,(1.-length(v))*1.25-.55*(1.-n)+.1);vec3 c=mix(vec3(.2,.17,.2),vec3(.62,.5,.47),n)+vec3(2.6,1.15,.42)*hot*(.5+n);gl_FragColor=vec4(c,m*al*a*.5);}` }));
  o.frustumCulled = false; o.renderOrder = 2; return o;
}

/** Sky, air, sea, land and cloud from one full-screen ray trace. Units are km; y is up at the camera. */
function backdrop({ THREE, MAPS, GEO, place }) {
  const c = place(28.6, -80.6), site = new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().makeBasis(c.east, c.up, c.north.clone().negate()));
  const o = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthWrite: false, depthTest: false,
    uniforms: { S: { value: new THREE.Vector3(0, 1, 0) }, h: { value: 1 }, off: { value: new THREE.Vector2() }, fire: { value: 0 }, site: { value: site }, mE: MAPS.earth },
    vertexShader: `varying vec3 ray;void main(){vec4 p=inverse(projectionMatrix)*vec4(position.xy,1.,1.);ray=transpose(mat3(viewMatrix))*(p.xyz/p.w);gl_Position=vec4(position.xy,1.,1.);}`,
    fragmentShader: `precision highp float;uniform mat3 site;uniform sampler2D mE;${GEO}uniform vec3 S;uniform float h,fire;uniform vec2 off;varying vec3 ray;const float R=6371.;
    float H(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
    float N(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}
    // fbm that stops at detail finer than a pixel. L is the largest feature, px the pixel size, both km.
    float F(vec2 p,float L,float px){float r=0.,a=.5;mat2 m=mat2(.8,.6,-.6,.8);for(int i=0;i<8;i++){float w=smoothstep(1.2,3.5,L/px);r+=a*mix(.5,N(p/L),w);if(w<=0.){r+=a*.5;break;}p=m*p+31.7;L*=.49;a*=.5;}return r;}
    vec2 warp(vec2 p,float px){px=max(px,8.);return p+330.*(vec2(F(p+90.,420.,px),F(p-700.,420.,px))-.5);}
    float cloud(vec2 p,vec2 q,float px){float c=F(q,260.,px),big=N(p/900.+3.3),near=1.-smoothstep(60.,420.,length(p));c=smoothstep(.45,.82,c+.35*(big-.5));
      return near>0.?max(c,near*(.6+.4*smoothstep(.40,.78,F(p*vec2(.7,1.2)+11.,26.,px)))):c;} // broken deck round the launch site
    void main(){vec3 d=normalize(ray);float mu=d.y,r=R+h,day=smoothstep(.06,.42,S.y),px0=length(fwidth(d));
      vec3 B=vec3(.0055,.0125,.030);float Hs=9.;
      float am=1./(abs(mu)+.026),ht=mu<0.?max(r*sqrt(1.-mu*mu)-R,-.0):h;
      float dens=exp(-h/Hs),col=mu>=0.?dens*am:2.*exp(-ht/Hs)*38.-dens*am;
      vec3 scat=(1.-exp(-col*B*1.15))*vec3(1.,1.02,1.08);
      float dip=acos(clamp(R/r,0.,1.)),e=abs(asin(mu)+dip);
      vec2 az=normalize(d.xz+1e-5),sz=normalize(S.xz);float tow=.5+.5*dot(az,sz);
      // Dawn: bands packed toward the horizon, and tighter as the air thins
      float x=e*(1.+h/9.);vec3 dawn=mix(vec3(.012,.035,.13),vec3(.05,.12,.30),exp(-x*2.6));
      dawn=mix(dawn,vec3(.62,.30,.26),exp(-x*7.)*(.35+.65*tow));dawn=mix(dawn,vec3(1.5,.62,.2),exp(-x*15.)*tow*tow);
      dawn+=vec3(1.5,.7,.3)*pow(max(dot(d,S),0.),90.)*.35*exp(-h/60.);dawn*=mix(1.,exp(-x*.6),smoothstep(2.,40.,h));
      vec3 lit=mix(vec3(1.25,.72,.46),vec3(1.12),day);
      float lo=1.-smoothstep(.0,1.,day);vec3 air=mix(scat*lit,dawn,lo);vec3 c=air;
      float b=r*mu,disc=b*b-h*(2.*R+h);
      if(mu<0.&&disc>0.){
        float D=h*(2.*R+h)/(-b+sqrt(disc));vec2 p=d.xz*D;vec3 n=normalize(vec3(p.x,sqrt(R*R-dot(p,p)),p.y));float g=max(dot(-d,n),.004);
        float px=max(D*px0/sqrt(g),.0004);vec2 q=p+off+vec2(40.,-60.);
        // The real coast. The map is about 10 km a pixel, so finer detail and a crisper shoreline are added on top.
        vec3 m=geo(mE,site*n).rgb;float l=1.-smoothstep(.004,.03,m.b-m.r)+.5*(F(q,34.,px)-.5),land=smoothstep(.44,.56,l);
        vec3 gr=max(m,vec3(.035,.04,.022))*1.7*(.7+.6*F(q,22.,px));
        vec3 sea=m*.3+vec3(.003,.013,.036);
        float sun=max(dot(n,S),0.);vec3 L=lit*(sun*2.1+.10);vec3 s=mix(sea,gr,land)*L;
        vec3 rf=reflect(d,n);s+=(1.-land)*(mix(dawn,vec3(.10,.2,.36),day)*(.02+.75*pow(1.-g,5.))*.8+lit*pow(max(dot(rf,S),0.),60.)*.8);
        if(h>7.){float cd=(h-7.)*(2.*R+h+7.)/(-b+sqrt(max(b*b-(h-7.)*(2.*R+h+7.),0.)));vec2 cp=d.xz*cd+off;vec2 cq=warp(cp,px),st=S.xz*(2.+px*2.);float k=cloud(cp,cq,px),k2=cloud(cp+st,cq+st,px);
          float sh=clamp(.80+(k-k2)*1.8,.35,1.15);s=mix(s,mix(vec3(.30,.19,.25)+vec3(.75,.36,.2)*tow*max(0.,sh-.45),lit*(sun+.12),day)*sh,k*.94*smoothstep(7.,16.,h));}
        float hz=(1.-exp(-h/Hs))*min(1./g,38.);if(h<Hs)hz=max(hz,min(D/Hs,38.)*dens);vec3 T=exp(-hz*B*mix(1.,.5,lo));
        vec3 far=mix((1.-T)*lit,(1.-T)*mix(dawn,vec3(.26,.17,.24),.75)*(.35+.65*tow),lo);c=s*T+far;
        c+=fire*vec3(1.,.42,.14)*.35*exp(-length(p)/.12);
      } else if(h<7.&&mu>0.){ // high cloud, lit from below
        float cd=-b+sqrt(b*b+(7.-h)*(2.*R+h+7.));vec2 cp=d.xz*cd;float w=F(cp*vec2(.5,1.3)+7.,16.,cd*px0),k=smoothstep(.46,.78,w);
        k*=smoothstep(.02,.16,mu)*(1.-smoothstep(4.,7.,h));c=mix(c,mix(vec3(.16,.13,.24),vec3(1.05,.45,.28),tow*exp(-e*1.6)),k*.65);}
      c+=vec3(.50,.34,.34)*exp(-pow((h-7.)/2.6,2.))*.38; // through the cloud deck
      gl_FragColor=vec4(max(c,0.)+(H(gl_FragCoord.xy)-.5)*.004,1.);}` }));
  o.frustumCulled = false; o.renderOrder = -10; return o;
}
