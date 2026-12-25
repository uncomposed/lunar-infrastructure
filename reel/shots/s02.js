import { ROOF } from "../landers.js";
// s02: the first lander comes down hard on an empty Moon, then stands alone.
export function create(kit) {
  const { THREE, PAL, clamp, lerp, smooth } = kit;
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), RAD = Math.PI / 180;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 16 / 9, 0.3, 2e6);
  const T = 3.2, SITE_X = 44, SITE_Z = -48, R = 300000;
  const { light, fill, dir } = kit.sun(scene, undefined, { reach: 62, fill: 0.07 });
  fill.intensity = 0.24;
  light.shadow.mapSize.set(4096, 4096);
  light.target.position.set(SITE_X, 0, SITE_Z); light.position.copy(light.target.position).addScaledVector(dir, 220);
  light.shadow.camera.far = 500;
  const stars = kit.stars(1.2e6); scene.add(stars);

  const land = ground(kit, R); scene.add(land);
  const H = land.userData.heightAt, G = H(SITE_X, SITE_Z);
  // Heights round the site, cached so the dust is cheap.
  const M = 96, SPAN = 110, grid = new Float32Array((M + 1) * (M + 1));
  for (let j = 0; j <= M; j++) for (let i = 0; i <= M; i++) grid[j * (M + 1) + i] = H(SITE_X + (i / M - 0.5) * SPAN, SITE_Z + (j / M - 0.5) * SPAN);
  const near = (x, z) => {
    const u = clamp((x - SITE_X) / SPAN + 0.5, 0, 0.999) * M, v = clamp((z - SITE_Z) / SPAN + 0.5, 0, 0.999) * M, i = Math.floor(u), j = Math.floor(v), k = j * (M + 1) + i;
    return lerp(lerp(grid[k], grid[k + 1], u - i), lerp(grid[k + M + 1], grid[k + M + 2], u - i), v - j);
  };

  // The same rocks as s04, cleared from under the feet.
  const rock = new THREE.IcosahedronGeometry(1, 1), rr = kit.rng(41), rp = rock.attributes.position, dummy = new THREE.Object3D();
  for (let i = 0; i < rp.count; i++) { const f = 0.75 + 0.5 * kit.noise(rp.getX(i) * 2 + 9, rp.getY(i) * 2 + rp.getZ(i) * 3 + 9, 4); rp.setXYZ(i, rp.getX(i) * f, rp.getY(i) * f * 0.7, rp.getZ(i) * f); } rock.computeVertexNormals();
  const rocks = new THREE.InstancedMesh(rock, kit.std(0x77736d, { roughness: 1, metalness: 0, flatShading: true }), 420);
  for (let i = 0; i < 420; i++) {
    const a = rr() * 6.283, d = 5 + 110 * rr() ** 1.6, q = 0.05 + 0.75 * rr() ** 7, y = rr() * 6, x = d * Math.cos(a) - 2, z = d * Math.sin(a);
    dummy.position.set(x, H(x, z) + q * 0.15, z); dummy.rotation.y = y; dummy.scale.setScalar(Math.hypot(x - SITE_X, z - SITE_Z) < 5 ? 0 : q); dummy.updateMatrix(); rocks.setMatrixAt(i, dummy.matrix);
  }
  rocks.castShadow = rocks.receiveShadow = true; rocks.frustumCulled = false; scene.add(rocks);

  // Lander, with legs that can give. Feet stay put while the body sinks.
  const ship = kit.lander(), pod = kit.cargoPod(); pod.position.y = ROOF; ship.add(pod); scene.add(ship);
  const body = [], legs = [], pads = [];
  for (const o of [...ship.children]) {
    const q = o.geometry?.parameters;
    if (o.isMesh && q && (q.radiusTop === 0.09 || q.radiusTop === 0.06)) {
      const half = V(0, q.height / 2, 0).applyQuaternion(o.quaternion), a = o.position.clone().sub(half), b = o.position.clone().add(half);
      legs.push({ o, len: q.height, top: a.y > b.y ? a : b, foot: a.y > b.y ? b : a });
    } else if (q && q.height === 0.14) pads.push({ o, x: o.position.x, z: o.position.z });
    else body.push({ o, y: o.position.y });
  }
  const tmp = V(), foot = V(), UP = V(0, 1, 0);
  const squash = (s) => {
    for (const p of body) p.o.position.y = p.y - s; // the plume's y is reset by engine() first
    const out = 1 + 0.16 * s;
    for (const p of pads) { p.o.position.x = p.x * out; p.o.position.z = p.z * out; }
    for (const l of legs) {
      foot.copy(l.foot); foot.x *= out; foot.z *= out;
      tmp.copy(l.top); tmp.y -= s; tmp.sub(foot);
      const d = tmp.length(); l.o.position.copy(foot).addScaledVector(tmp, 0.5); l.o.scale.y = d / l.len; l.o.quaternion.setFromUnitVectors(UP, tmp.divideScalar(d));
    }
  };
  const halo = ship.children.find((c) => c.isSprite);
  const plume = body.find((p) => p.o.geometry?.type === "ConeGeometry");
  // A smaller engine halo than the kit's, so it does not white out the ground at touchdown.
  for (const o of ship.children) if (o.isSprite) o.scale.setScalar(1.6);
  const fire = new THREE.PointLight(0xbfdcff, 0, 45, 1.6); scene.add(fire);

  // Path of the fall: still braking, but arriving too fast.
  const path = (t, out) => {
    const q = 1 - clamp(t / T);
    return out.set(SITE_X - 7 * q * q, G + 7 * q + 45 * q * q, SITE_Z + 5 * q * q);
  };

  // Dust: flat fast sheets thrown out by the engine. No air, so it lands almost at once.
  const born = V();
  // Fine short grains of streak, each with its own reach, length and brightness: most fall out near the pad.
  const LIFE = 0.5, NS = 16000, REACH = 25, seeds = kit.rng(12), S = Array.from({ length: NS }, () => Array.from({ length: 6 }, seeds));
  const sp3 = new Float32Array(NS * 6), sc3 = new Float32Array(NS * 6), sg = new THREE.BufferGeometry();
  sg.setAttribute("position", new THREE.BufferAttribute(sp3, 3)); sg.setAttribute("color", new THREE.BufferAttribute(sc3, 3));
  const sheet = new THREE.LineSegments(sg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); sheet.frustumCulled = false; scene.add(sheet);
  // Under it, a faint low haze that fades the same way.
  const rings = 28, spokes = 96, hp = [], hi = [];
  for (let i = 0; i <= rings; i++) for (let j = 0; j <= spokes; j++) {
    const d = 1 + (REACH - 1) * (i / rings), a = j / spokes * 6.2832, x = d * Math.cos(a), z = d * Math.sin(a);
    hp.push(x, near(SITE_X + x, SITE_Z + z) + 0.22, z);
    if (i < rings && j < spokes) { const k = i * (spokes + 1) + j; hi.push(k, k + 1, k + spokes + 1, k + 1, k + spokes + 2, k + spokes + 1); }
  }
  const hg = new THREE.BufferGeometry(); hg.setAttribute("position", new THREE.Float32BufferAttribute(hp, 3)); hg.setIndex(hi);
  const hu = { K: { value: 0 }, U: { value: 0 } };
  const haze = new THREE.Mesh(hg, new THREE.ShaderMaterial({ uniforms: hu, side: 2, transparent: true, depthWrite: false,
    vertexShader: "varying vec2 p;void main(){p=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
    fragmentShader: `uniform float K,U;varying vec2 p;
      float h(vec2 v){return fract(sin(dot(v,vec2(127.1,311.7)))*43758.5453);}
      float n(vec2 v){vec2 i=floor(v),f=fract(v);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      void main(){float r=length(p);vec2 d=p/r;float m=.6*n(d*14.+vec2(0.,r*.22-U*7.))+.4*n(d*41.+vec2(r*.5-U*15.,0.));
      float a=K*smoothstep(1.,3.5,r)*(1.-smoothstep(5.,${REACH}.,r))*(.25+1.3*m*m);gl_FragColor=vec4(.42,.39,.35,a*.55);}` }));
  haze.frustumCulled = false; scene.add(haze);
  const blow = (now) => {
    const cut = 1 - smooth(T + 0.01, T + 0.18, now);
    path(Math.min(now, T), born);
    haze.position.set(born.x, 0, born.z); hu.K.value = cut * (1 - smooth(1, 20, born.y - G)); hu.U.value = now; haze.visible = hu.K.value > 0.003;
    sheet.visible = cut > 0;
    if (!sheet.visible) return;
    for (let n = 0; n < NS; n++) {
      const [a, b, c, d, f, g] = S[n], life = LIFE * (0.6 + 0.4 * d), age = (((now - c * life) % life) + life) % life, tb = now - age;
      let e = 0;
      if (tb <= T && tb >= 0) { path(tb, born); e = 1 - smooth(1, 22, born.y - G); }
      // Loosely clumped headings, so the sheet is uneven without spokes.
      const jet = Math.floor(a * 40), ang = (jet + ((a * 40) % 1) * 1.6) * 6.2832 / 40, reach = 5 + 20 * b * b, speed = reach / life;
      const r0 = 1.8 + 1.8 * f + speed * age, len = speed * (0.004 + 0.016 * g * g);
      e *= cut * smooth(0, 0.04, age) * (1 - smooth(7, REACH, r0)) * (1 - age / life * 0.5) * (0.035 + 0.3 * f * f * f);
      for (let end = 0; end < 2; end++) {
        const r = r0 - end * len, x = born.x + r * Math.cos(ang), z = born.z + r * Math.sin(ang), o = n * 6 + end * 3, v = end ? e * 0.2 : e;
        sp3[o] = x; sp3[o + 1] = e > 0 ? near(x, z) + 0.12 + (n % 5) * 0.22 * (age / life) : -50; sp3[o + 2] = z;
        sc3[o] = v; sc3[o + 1] = v * 0.93; sc3[o + 2] = v * 0.83;
      }
    }
    sg.attributes.position.needsUpdate = sg.attributes.color.needsUpdate = true;
  };
  let now = 0;
  // The thump: a short ring from each foot.
  const thump = kit.particles(1600, 0x9a958d, 0.4, { seed: 31, opacity: 0.4 }); scene.add(thump);
  const hit = (i, a, b, c, out) => {
    const age = now - T - c * 0.04;
    if (age < 0 || age > 0.8) { out.set(0, -50, 0); return 0; }
    const leg = (i % 4) * Math.PI / 2 + 0.785, ang = a * 6.2832, r = 0.4 + (2 + 8 * b) * age;
    const x = SITE_X + 3.7 * Math.cos(leg) + r * Math.cos(ang), z = SITE_Z + 3.7 * Math.sin(leg) + r * Math.sin(ang);
    out.set(x, near(x, z) + Math.max(0.03, (1 + 3 * c) * age - 6 * age * age), z);
    return 1 - age / 0.8;
  };

  const earth = kit.earth(100, dir); scene.add(earth);
  const eAz = 14 * RAD, eEl = 13 * RAD, eDir = V(Math.sin(eAz) * Math.cos(eEl), Math.sin(eEl), -Math.cos(eAz) * Math.cos(eEl));

  // Camera: distance to the lander, heading, pitch, where the lander sits on screen, lens.
  const FALL = [
    // t,  dist, yaw, pitch, sx,    sy,    fov
    [0.0,  20,   46,  -27,   -0.30,  0.24, 54],
    [1.6,  19,   40,  -22,   -0.24,  0.14, 52],
    [T,    22,   32,  -13,   -0.14, -0.04, 50],
  ];
  const WIDE = [84, 29, 2.8, 0.14, -0.24, 40];
  const rv = [0, 0, 0, 0, 0, 0], subject = V(), fwd = V(), rgt = V(), up = V(), ray = V(), look = V();

  function update(t) {
    now = t;
    path(t, ship.position);
    const burn = t < T ? 1 : 0;
    ship.userData.engine(burn * (0.9 + 0.07 * Math.sin(t * 71) + 0.04 * Math.sin(t * 113)));
    halo.material.opacity *= 0.15 + 0.4 * smooth(0, 8, ship.position.y - G);
    if (plume) plume.y = plume.o.position.y;
    const age = t - T;
    // The legs give once: down, a rebound, then settled.
    squash(age <= 0 ? 0 : age < 0.13 ? 0.42 * Math.sin(age / 0.13 * Math.PI / 2) : age < 0.36 ? lerp(0.42, 0.14, smooth(0.13, 0.36, age)) : lerp(0.14, 0.25, smooth(0.36, 0.58, age)));
    fire.position.set(ship.position.x, ship.position.y + 0.2, ship.position.z);
    fire.intensity = burn * (6 + 16 * smooth(1, 12, ship.position.y - G)) * (0.92 + 0.08 * Math.sin(t * 83));

    // Fall alongside, then ease back to a low wide view and hold.
    const s = Math.min(t, T);
    let i = s > FALL[1][0] ? 1 : 0;
    const a = FALL[i], b = FALL[i + 1], u = smooth(a[0], b[0], s), v = clamp((s - a[0]) / (b[0] - a[0])), m = lerp(v, u, 0.5);
    const x = clamp((t - 3.66) / 1.1), w = x * x * x * (x * (x * 6 - 15) + 10);
    for (let k = 0; k < 6; k++) rv[k] = lerp(lerp(a[k + 1], b[k + 1], m), WIDE[k], w);
    const [d0, yaw, pitch, sx, sy, fov] = rv, dist = d0 + 2.5 * smooth(4.2, 5.4, t);
    subject.copy(ship.position); subject.y += 3.6;
    const cy = Math.cos(yaw * RAD), syaw = Math.sin(yaw * RAD), cp = Math.cos(pitch * RAD), sp = Math.sin(pitch * RAD);
    fwd.set(syaw * cp, sp, -cy * cp); rgt.set(cy, 0, syaw); up.crossVectors(rgt, fwd);
    const th = Math.tan(fov * RAD / 2);
    ray.copy(fwd).addScaledVector(rgt, sx * th * 16 / 9).addScaledVector(up, sy * th).normalize();
    camera.position.copy(subject).addScaledVector(ray, -dist);
    camera.position.y = Math.max(camera.position.y, H(camera.position.x, camera.position.z) + 1.6);
    camera.lookAt(look.copy(camera.position).add(fwd));
    camera.fov = fov; camera.updateProjectionMatrix();
    // Burn rumble, then the jolt of touchdown.
    const rumble = burn * (0.012 + 0.03 * smooth(1.8, T, t));
    const jolt = age > 0 ? Math.exp(-age * 9) : 0;
    camera.position.x += Math.sin(t * 53) * rumble;
    camera.position.y += Math.sin(t * 67 + 1) * rumble - 0.16 * jolt * Math.sin(age * 34);
    camera.rotation.z += 0.012 * jolt * Math.sin(age * 27);

    blow(t); thump.userData.update(hit);
    stars.position.copy(camera.position);
    earth.position.copy(camera.position).addScaledVector(eDir, 2900); earth.userData.drift = t * 0.004;
  }
  return { scene, camera, update, bloom: 0.55 };
}

// Copied from s04 so the shots match, without its worked soil and tracks (nothing has been here yet).
/** One curved surface: the kit's cratered ground in the middle, hills beyond, a sphere at large scale. Fine relief is in the shader. */
function ground({ THREE, moonGround, noise, fbm, smooth, realGround }, R) {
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
        diffuseColor.rgb=vec3(1.,.98,.95)*max(al,.05);`)
      .replace("#include <normal_fragment_maps>", `normal=normalize(normal-(viewMatrix*vec4(moonV.x,0.,moonV.y,0.)).xyz);`);
  };
  realGround(m, R); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; o.userData.heightAt = h; return o;
}
