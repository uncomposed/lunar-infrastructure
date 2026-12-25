// s09: a mass driver throws packets of lunar metal off the Moon. Each opens a thin spinning sail,
// steady light trims them onto one line, and the line leads to a shipyard at L1.
// Everything is drawn in the packet's own frame: the hero packet stays at the origin flying toward -z,
// and the Moon, track and shipyard move past it. That keeps the close-up precise at any distance.
const R = 300000, AXIS = 3.2, GAP = 36, T_END = 1.35, BAY = 12, V0 = 110, ACC = 110;
const FIRST = -4, COUNT = 44, HERO = 4.7, T_OPEN = 2.15; // stream index 0 is the hero; positive is ahead

export function create(k) {
  const { THREE, PAL, clamp, lerp, smooth } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(55, 16 / 9, 0.3, 2e6); camera.rotation.order = "YXZ";
  const stars = k.stars(1.2e6); scene.add(stars);
  // The driver is at another site, so the Sun is more to the side here: it rakes across the sails and keeps the ground ahead lit.
  const { light, fill, dir } = k.sun(scene, [-0.86, 0.36, 0.3], { reach: 40, fill: 0.07 });
  // Sunlight bounced off the Moon, so the shaded side of the metal still reads as silver
  const bounce = new THREE.DirectionalLight(0xe8e4dc, 0.75); bounce.position.set(0.7, -0.55, 0.6); scene.add(bounce);
  const dummy = new THREE.Object3D(), col = new THREE.Color(), gold = new THREE.Color(PAL.power);
  const inst = (parent, geo, mat, list, shadow = true) => { const m = new THREE.InstancedMesh(geo, mat, list.length); list.forEach((f, i) => { dummy.position.set(0, 0, 0); dummy.quaternion.identity(); dummy.scale.set(1, 1, 1); f(dummy); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); }); m.castShadow = m.receiveShadow = shadow; m.frustumCulled = false; parent.add(m); return m; };
  const box = new THREE.BoxGeometry(1, 1, 1), metal = k.std(PAL.metal, { metalness: 0.55, roughness: 0.35 }), dark = k.std(0x3a3f48, { metalness: 0.4 });

  // ---- Moon and mass driver. The muzzle is at the origin of this group and the track runs back along +z.
  const site = new THREE.Group(); scene.add(site);
  const land = ground(k), H = land.userData.heightAt; land.position.y = -AXIS; site.add(land);
  const track0 = new THREE.Group(); site.add(track0);
  const bays = 42, coilZ = Array.from({ length: bays }, (_, i) => i * BAY + 0.5);
  const ring = (r, w, d) => { const s = new THREE.Shape(), n = 8, p = new THREE.Path(); for (let i = 0; i <= n; i++) { const a = (i + 0.5) / n * Math.PI * 2; s[i ? "lineTo" : "moveTo"](Math.cos(a) * (r + w), Math.sin(a) * (r + w)); p[i ? "lineTo" : "moveTo"](Math.cos(a) * r, Math.sin(a) * r); } s.holes.push(p); const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); g.translate(0, 0, -d / 2); return g; };
  inst(track0, ring(2.0, 0.42, 0.9), metal, coilZ.map((z) => (o) => o.position.z = z));
  inst(track0, ring(1.96, 0.62, 0.34), dark, coilZ.map((z) => (o) => o.position.z = z));
  const coilGlow = [-0.52, 0.52].map((dz) => inst(track0, ring(2.03, 0.13, 0.05), new THREE.MeshBasicMaterial({ toneMapped: false }), coilZ.map((z) => (o) => o.position.z = z + dz), false));
  inst(track0, box, dark, coilZ.flatMap((z) => [-1, 1].map((s) => (o) => { o.position.set(s * 1.75, -2.75, z); o.rotation.z = s * 0.35; o.scale.set(0.24, 1.9, 0.5); })));
  const len = bays * BAY, long = (x, y, w, h, m, sh = true) => { const o = k.mesh(box, m, x, y, len / 2 - 6); o.scale.set(w, h, len - 12); o.castShadow = sh; track0.add(o); };
  long(-1.62, -1.3, 0.16, 0.3, metal); long(1.62, -1.3, 0.16, 0.3, metal); long(0, -2.55, 1.1, 0.3, dark); long(-2.5, 0, 0.12, 0.12, metal, false); long(2.5, 0, 0.12, 0.12, metal, false);
  const barZ = Array.from({ length: bays * 4 }, (_, i) => i * 3 + 1.5);
  inst(track0, box, metal, barZ.map((z) => (o) => { o.position.set(0, -1.52, z); o.scale.set(3.3, 0.1, 0.22); }));
  const bars = [-1, 1].map((s) => inst(track0, box, new THREE.MeshBasicMaterial({ toneMapped: false }), barZ.map((z) => (o) => { o.position.set(s * 1.62, -1.12, z); o.scale.set(0.08, 0.05, 2.5); }), false));
  // Solar rows that feed the driver
  const farm = []; for (let i = 0; i < 40; i++) for (let j = 0; j < 4; j++) farm.push([22 + j * 13, 26 + i * 11.5]); for (let i = 0; i < 26; i++) farm.push([-30, 40 + i * 13]);
  inst(track0, new THREE.BoxGeometry(8, 4, 0.08), k.std(0x122a5c, { metalness: 0.6, roughness: 0.22, emissive: 0x06112e }), farm.map(([x, z]) => (o) => { o.position.set(x, H(x, z) - AXIS + 2.9, z); o.rotation.set(-0.7, -1.2, 0, "YXZ"); }));
  inst(track0, new THREE.CylinderGeometry(0.1, 0.15, 3, 6), metal, farm.map(([x, z]) => (o) => o.position.set(x, H(x, z) - AXIS + 1.4, z)));
  const plant = k.plant(); plant.position.set(-19, H(-19, 90) - AXIS, 90); plant.rotation.y = 0.35; track0.add(plant);
  const rock = k.boulder(5), rr = k.rng(41);
 
  inst(track0, rock, k.rockSkin(), Array.from({ length: 700 }, () => { const x = (rr() < 0.5 ? -1 : 1) * (5 + 70 * rr() ** 1.7), z = rr() * 420 - 25, s = 0.08 + 1.1 * rr() ** 6, y = rr() * 6; return (o) => { o.position.set(x, H(x, z) - AXIS + s * 0.15, z); o.rotation.y = y; o.scale.setScalar(s); }; }));

  plant.userData.glow(0.15);

  // ---- The stream. Listed far to near so the slightly see-through film blends in the right order.
  const order = Array.from({ length: COUNT }, (_, i) => COUNT + FIRST - 1 - i), jr = k.rng(77);
  const packs = order.map((n) => { const a = jr() * 6.283, q = 2 + 2.2 * jr(); return { n, ox: Math.cos(a) * q, oy: Math.sin(a) * q * 0.8, seed: jr(), spin: jr() * 6.28, open: T_OPEN + (n >= 0 ? 0.21 * n ** 0.85 : 0.18 * -n), lit: 3.8 + 0.07 * Math.max(0, n) }; });
  for (const p of packs) if (!p.n) { p.ox = 0.5; p.oy = -0.45; }
  const drumZ = (a, b, h, z) => new THREE.CylinderGeometry(a, b, h, 40).rotateX(Math.PI / 2).translate(0, 0, z);
  const shell = join(THREE, [drumZ(0.5, 0.5, 0.5, -0.38), drumZ(0.5, 0.26, 0.3, -0.78), drumZ(0.455, 0.455, 1.1, 0), drumZ(0.5, 0.5, 0.36, 0.1), drumZ(0.44, 0.5, 0.07, 0.62), drumZ(0.5, 0.5, 0.05, 0.56), drumZ(0.13, 0.13, 0.16, 0.7), new THREE.TorusGeometry(0.29, 0.025, 8, 36).translate(0, 0, 0.665)]);
  const bits = []; for (let i = 0; i < 3; i++) bits.push(new THREE.BoxGeometry(0.2, 0.045, 0.03).translate(0.29, 0, 0.665).rotateZ(i * 2.094));
  for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3 + Math.PI / 6, q = i % 2 ? 0.04 : 0.09; bits.push(new THREE.BoxGeometry(0.06, q, 0.95).translate(0.5, 0, -0.05).rotateZ(a), new THREE.BoxGeometry(0.12, 0.2, 0.2).translate(0.5, 0, 0.42).rotateZ(a - Math.PI / 6)); }
  bits.push(drumZ(0.53, 0.53, 0.07, 0.5), drumZ(0.2, 0.2, 0.03, 0.665), new THREE.CylinderGeometry(0.53, 0.53, 0.05, 30).rotateX(Math.PI / 2).translate(0, 0, 0.34));
  const body = inst(scene, shell, k.std(0xdfe4ea, { metalness: 0.45, roughness: 0.3 }), packs.map(() => () => {})), trim = inst(scene, join(THREE, bits), dark, packs.map(() => () => {}));
  const film = sails(k, dir, packs.filter((p) => p.n > 1 || p.n < 0), 9, 14), hero = sails(k, dir, packs.filter((p) => p.n === 0 || p.n === 1), 22, 40); film.renderOrder = 2; hero.renderOrder = 3; scene.add(film, hero);
  const chase = new THREE.PointLight(PAL.power, 4, 9, 1.7); scene.add(chase);

  // ---- Shipyard, Earth and guiding light
  const yard = shipyard(k, inst); scene.add(yard);
  const beacon = k.glow(0xfff1d8, 1, 1); scene.add(beacon);
  const E = k.earth(72000, dir); E.rotation.set(0.35, 3.6, 0.1); scene.add(E); const earthDir = V(0.175, 0.02, -1).normalize();
  const beams = light2(k, 26); scene.add(beams); const station = k.glow(0xf4fff8, 1, 1); scene.add(station);

  const cam = track([
    // t, x, y, z, yaw (left is positive), pitch, field of view, roll
    [0.0, 0.9, 1.0, 5.0, 0.12, -0.09, 66, 0],
    [1.1, 1.0, 1.0, 4.4, 0.14, -0.1, 68, 0],
    [1.6, 1.6, 1.05, 4.0, 0.26, -0.18, 62, 0.02],
    [2.3, 3.2, 1.0, 3.7, 0.62, -0.25, 48, 0.03],
    [2.75, 6.9, 1.7, 8.0, 0.64, -0.235, 47, 0.03],
    [3.3, 10.2, 2.4, 11.6, 0.6, -0.225, 46, 0.02],
    [4.4, 13.0, 3.4, 14.2, 0.5, -0.215, 46, 0],
    [5.2, 14.5, 5.6, 8.0, 0.2, -0.095, 44, 0],
    [6.0, 13.6, 6.2, 1.0, 0.08, -0.045, 42, 0],
  ]), c = new Float64Array(7);
  const way = track([[T_END, Math.log(200)], [1.75, 6.2], [2.05, 8.0], [2.45, 10.3], [2.9, 10.9], [4.4, 11.25], [6, 11.75]]), w1 = new Float64Array(1);
  const near = track([[2, 11.4], [3.7, 10.4], [4.4, 8.3], [5.2, 6.2], [6, 5.4]]);
  const tmp = V(), st = V(), y0 = V();

  return {
    marks(t) {
      const out = packs.filter((p) => p.gone > 0.5).flatMap((p) => { const at = V(p.x, p.y, p.z); return p.T > 0.5 ? [["sail", at.clone().add(V(p.n ? 2 : 5 * Math.cos(p.th + 0.5), p.n ? 2 : 5 * Math.sin(p.th + 0.5), 0)), p.n ? 4 : 7], ["packet", at, 0.8]] : [["packet", at, 0.8]]; });
      if (track0.visible) out.push(...coilZ.map((z) => ["driver", site.localToWorld(V(-1.2, 1.9, z)), 1.6]), ...farm.map(([x, z]) => ["panel", site.localToWorld(V(x, H(x, z) - AXIS + 2.9, z)), 3.5]));
      if (station.visible && station.material.opacity > 0.3) out.push(["light", station.position.clone(), station.scale.x * 0.4]);
      if (yard.visible) out.push(["catcher", yard.localToWorld(V(0, 0, 6)), 40], ["hull", yard.localToWorld(V(-96, 14, -58)), 45], ["yard", yard.localToWorld(V(50, 55, -62)), 20]); return out;
    },
    scene, camera, bloom: 0.42,
    update(t) {
      cam(t, c); camera.position.set(c[0], c[1], c[2]); camera.rotation.set(c[4], c[3], c[6]); camera.fov = c[5];
      if (t < T_END) { const s = 1 - t / T_END; camera.position.x += 0.02 * Math.sin(t * 47) * s; camera.position.y += 0.02 * Math.sin(t * 61) * s; }

      // How far the packet is past the muzzle (negative while still on the track)
      let s; if (t < T_END) { const T = T_END; s = V0 * (t - T) + 0.5 * ACC * (t * t - T * T); } else { way(t, w1); s = Math.exp(w1[0]) - 200; }
      const climb = s > 0 ? 0.05 * s * s / (s + 400) : 0; site.position.set(0, -climb, s); track0.visible = s < 4000;
      stars.position.copy(camera.position); E.position.copy(camera.position).addScaledVector(earthDir, 600000); E.userData.drift = t * 0.004;

      // Gold power pulse just behind every packet that is still on the track
      if (track0.visible) {
        const heat = (z) => { let b = 0.04; for (let n = -3; n < 9; n++) { const d = z + s + n * GAP - 2.2; b += n * GAP + s > 2 ? 0 : 1.15 * Math.exp(-(d > 0 ? d * d / 30 : d * d / 7)); } return b; };
        for (let i = 0; i < bays; i++) { col.copy(gold).multiplyScalar(heat(coilZ[i])); coilGlow[0].setColorAt(i, col); coilGlow[1].setColorAt(i, col); }
        for (let i = 0; i < barZ.length; i++) { col.copy(gold).multiplyScalar(heat(barZ[i])); bars[0].setColorAt(i, col); bars[1].setColorAt(i, col); }
        for (const m of [...coilGlow, ...bars]) m.instanceColor.needsUpdate = true;
        plant.userData.run(t);
      }
      chase.position.set(0, -1.1, 1.9); chase.intensity = 4 * (1 - smooth(T_END - 0.03, T_END + 0.1, t));
      light.target.position.set(0, 0, s < 300 ? -14 : 0); light.position.copy(light.target.position).addScaledVector(dir, 120); fill.intensity = 0.28; bounce.intensity = lerp(0.12, 1.5, smooth(T_END, 2.2, t));
      const reach = s < 300 ? 40 : 9, sc = light.shadow.camera; if (sc.right !== reach) { sc.left = sc.bottom = -reach; sc.right = sc.top = reach; sc.updateProjectionMatrix(); } light.shadow.normalBias = reach * 0.0014;

      // Shipyard slides in from far ahead
      near(t, w1); const yz = -Math.exp(w1[0]); yard.position.set(0, 0, yz); yard.visible = t > 3.6; yard.userData.turn(t);
      beacon.position.set(0, 0, yz + 5); const yd = camera.position.distanceTo(beacon.position); beacon.scale.setScalar(yd * 0.035); beacon.material.opacity = smooth(3.2, 4, t) * smooth(700, 4000, yd);

      // Packets: a small scatter grows after launch, then the light trims it away
      const drift = smooth(T_END, 3.2, t);
      packs.forEach((p, i) => {
        const fix = smooth(p.lit + 0.15, p.lit + 1.0, t), a = drift * (1 - fix), z = -p.n * GAP;
        const T = t - p.open, th = p.spin + (T < 0 ? 2.6 * T : 0.55 * T + 1.7 * (1 - Math.exp(-1.2 * T))), gone = smooth(yz + 4, yz + 26, z);
        p.x = p.ox * a; p.y = p.oy * a; p.z = z; p.th = th; p.T = T; p.b = smooth(p.lit, p.lit + 0.5, t); p.gone = gone; p.out = smooth(-0.3, 0, T);
        dummy.position.set(p.x, p.y, z); dummy.rotation.set(0, 0, th); dummy.scale.setScalar(Math.max(gone, 1e-4)); dummy.updateMatrix(); body.setMatrixAt(i, dummy.matrix); trim.setMatrixAt(i, dummy.matrix);
      });
      body.instanceMatrix.needsUpdate = trim.instanceMatrix.needsUpdate = true;
      film.visible = hero.visible = t > T_OPEN - 0.25; if (film.visible) { film.userData.set(); hero.userData.set(); }

      // Light from a station on the Moon, just inside the limb, and from the rim of the catcher
      const on = smooth(3.75, 4.2, t); beams.visible = station.visible = on > 0;
      if (beams.visible) {
        const cy = -climb - AXIS - R, cz = s, D = Math.hypot(cy, cz), wide = Math.asin(Math.min(1, R / D)) - 0.06, yaw = 0.62;
        tmp.set(0, cy / D, cz / D); st.set(-Math.sin(yaw), 0, -Math.cos(yaw)); st.addScaledVector(tmp, -st.dot(tmp)).normalize().multiplyScalar(Math.sin(wide)).addScaledVector(tmp, Math.cos(wide)); const bq = st.y * cy + st.z * cz, dist = bq - Math.sqrt(Math.max(0, bq * bq - D * D + R * R)); st.multiplyScalar(dist);
        station.position.copy(st); station.scale.setScalar(dist * 0.03); station.material.opacity = 0.8 * on;
        let q = 0; for (const p of packs) { if (p.n >= -1 && p.n < 9) beams.userData.put(q++, st, tmp.set(p.x, p.y, p.z), p.b * 0.75 * p.gone); }
        for (const p of packs) { if (p.n >= 0 && p.n < 14 && q < 26) { const a = (p.n % 4 + 0.5) * Math.PI / 2; y0.set(41 * Math.cos(a), 41 * Math.sin(a), yz + 8); beams.userData.put(q++, y0, tmp.set(p.x, p.y, p.z), p.b * 0.6 * p.gone); } }
        while (q < 26) beams.userData.put(q++, st, st, 0); beams.userData.done();
      }
    },
  };
}

/** Join simple geometries into one. */
function join(THREE, list) {
  const p = [], n = []; for (let g of list) { g = g.index ? g.toNonIndexed() : g; p.push(...g.attributes.position.array); n.push(...g.attributes.normal.array); }
  const o = new THREE.BufferGeometry(); o.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); o.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3)); return o;
}

/** Thin spinning sails, six petals each. The petals start pleated against the packet and the spin throws them out flat. */
function sails({ THREE }, sun, packs, nu, nv) {
  const g = new THREE.InstancedBufferGeometry(), uv = [], bead = [], ix = [], oct = new THREE.OctahedronGeometry(0.075, 1).attributes.position;
  for (let s = 0; s < 6; s++) {
    const o = uv.length / 3; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { uv.push(i / nu * 2 - 1, j / nv, s); bead.push(0, 0, 0, 0); if (i < nu && j < nv) { const a = o + j * (nu + 1) + i; ix.push(a, a + 1, a + nu + 1, a + 1, a + nu + 2, a + nu + 1); } }
    const b = uv.length / 3; for (let i = 0; i < oct.count; i++) { uv.push(0, 1, s); bead.push(oct.getX(i), oct.getY(i), oct.getZ(i), 1); ix.push(b + i); }
  }
  g.setAttribute("position", new THREE.Float32BufferAttribute(uv, 3)); g.setAttribute("bead", new THREE.Float32BufferAttribute(bead, 4)); g.setIndex(ix); g.instanceCount = packs.length;
  const A = new THREE.InstancedBufferAttribute(new Float32Array(packs.length * 4), 4), B = new THREE.InstancedBufferAttribute(new Float32Array(packs.length * 4), 4); A.setUsage(THREE.DynamicDrawUsage); B.setUsage(THREE.DynamicDrawUsage); g.setAttribute("iA", A); g.setAttribute("iB", B);
  const m = new THREE.ShaderMaterial({
    uniforms: { S: { value: sun.clone() } }, side: THREE.DoubleSide, transparent: true, forceSinglePass: true,
    vertexShader: `attribute vec4 bead,iA,iB;varying vec3 vP,vU,vV;varying vec2 q;varying vec4 vI;varying vec4 vB;
    const float L=${HERO.toFixed(2)};
    float ea(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
    vec3 shape(float u,float v,float pet){
      float T=iB.x-.09*fract(sin(pet*12.9+iB.w*40.)*437.5),o=ea(T/1.15),len=L*mix(.09,1.,ea(T/.95)),q=max(T-.95,0.),ring=exp(-3.2*q)*step(.0001,q);
      // Walk out along the petal: the root swings open first and the tip follows
      float r=.5,z=.42,ds=v*len/8.;for(int i=0;i<8;i++){float w=v*(float(i)+.5)/8.;float f=1.5708*ea(T/.85*1.35-.75*w)+.34*ring*sin(8.5*q)*w;r+=sin(f)*ds;z+=cos(f)*ds*.95;}
      float e=1.5708*ea(T/.85*1.35-.75*v);
      // Leaf outline, limited by the neighbouring petals
      float hw=min((.5+v*L)*.545,L*.5*sqrt(max(0.,1.-pow(max(0.,(v-.5)/.505),2.2))))+.02;hw*=mix(.3,1.,ea(T/.95));
      float wf=mix(.1,.988,ea(T/1.2-.12*v)),x=u*hw*wf;
      float pl=abs(fract(u*3.+.25)*2.-1.)*2.-1.,dep=hw*.2*sqrt(max(0.,1.-wf*wf))*pl;
      // Edges curl a little, and ripples run outward and die away once taut
      dep+=v*(.07*L*u*u*(.45+.55*(1.-o))+.05*sin(v*11.+u*3.-iB.x*7.+pet)*(.35+2.2*ring)+.035*sin(u*9.+v*5.+pet*2.));
      z+=dep*sin(e);r-=dep*cos(e);
      float sw=-(1.-o)*1.1*v-.16*ring*sin(7.*q)*v,an=pet*1.0471976+iA.w+sw;vec2 er=vec2(cos(an),sin(an)),et=vec2(-er.y,er.x);
      return vec3(er*r+et*x,z);}
    void main(){float u=position.x,v=position.y,p=position.z;vec3 a=shape(u,v,p);float s=u>0.?-1.:1.,d=v>.5?-1.:1.;
      vU=(shape(u+.03*s,v,p)-a)*s;vV=(shape(u,v+.02*d,p)-a)*d;a=a*iB.z+bead.xyz+iA.xyz;vP=(modelMatrix*vec4(a,1.)).xyz;q=vec2(u,v);vI=vec4(iB.y,iB.w,p,ea(iB.x/1.4));vB=bead/vec4(.075,.075,.075,1.);
      gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    fragmentShader: `uniform vec3 S;varying vec3 vP,vU,vV;varying vec2 q;varying vec4 vI;varying vec4 vB;
    vec2 h2(vec2 p){vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.xx+a.yz)*a.zy);}
    // Flat facets with creases between them, like foil that has been folded: xy tilt, z closeness to a crease
    vec3 foil(vec2 p){vec2 i=floor(p),f=fract(p),id=vec2(0.);float a=9.,b=9.;for(int x=-1;x<2;x++)for(int y=-1;y<2;y++){vec2 g=vec2(x,y),o=h2(i+g);vec2 r=g+o-f;float d=dot(r,r);if(d<a){b=a;a=d;id=i+g;}else b=min(b,d);}return vec3(h2(id+31.7)-.5,1.-smoothstep(0.,.09,sqrt(b)-sqrt(a)));}
    void main(){
      vec3 V=normalize(cameraPosition-vP),tu=normalize(vU),tv=normalize(vV),n=normalize(cross(tu,tv));tv=cross(n,tu);
      vec2 m=vec2(q.x*(.5+q.y*1.9),q.y*${HERO.toFixed(2)})+vec2(vI.z*17.3,vI.y*91.);float px=length(fwidth(m)),fine=1.-smoothstep(.05,.22,px),mid=1.-smoothstep(.2,.8,px);
      vec3 A=foil(m*.8+.3*sin(m.yx*1.9)),B=foil(m*vec2(2.6,1.9)+7.+.2*sin(m.yx*5.));float loose=mix(1.7,1.,vI.w);
      // Creases left by the packing: long ones down the petal, short ones across it
      float gu=q.x*3.+.25,su=abs(fract(gu)*2.-1.),gv=m.y*1.15,sv=fract(gv);
      float line=max((1.-smoothstep(.02,.07,min(su,1.-su))),(1.-smoothstep(.03,.07,min(sv,1.-sv))))*fine;
      vec2 t=vec2(sign(fract(gu)-.5)*.10+(su-.5)*.3,(sv-.5)*.2+sign(fract(gv*.5)-.5)*.05)*mid*mix(.6,1.,loose-.7);
      t+=(A.xy*.2*mid+B.xy*.13*fine)*loose+.15*vec2(sin(m.y*2.3+m.x*1.3+vI.y*9.),cos(m.x*2.1-m.y*1.4))+.05*vec2(sin(m.x*7.+m.y*3.),sin(m.y*8.-m.x*4.))*mid;
      n=normalize(n+tu*t.x+tv*t.y);if(vB.w>.5)n=normalize(vB.xyz);if(dot(n,V)<0.)n=-n;
      float d=dot(n,S);vec3 R=reflect(-V,n);float r=max(dot(R,S),0.);
      // A mirror of its surroundings: black sky, grey Moon below, and the Sun spread into a sheen
      vec3 sunc=vec3(1.,.965,.91),c=vec3(.02,.022,.027)+vec3(.8,.82,.85)*.16*max(d,0.)+vec3(.30,.29,.275)*smoothstep(.12,-.45,R.y)*(.55+.45*smoothstep(.4,-.9,R.x));
      c+=sunc*(.05*pow(r,2.)+.42*pow(r,14.)+1.7*pow(r,70.)+10.*pow(r,600.));
      c+=vec3(1.,.88,.74)*max(-d,0.)*.5;                                  // sunlight glowing through from behind
      float crease=max(A.z*.35*mid,max(B.z*.2*fine,line*.8));c*=1.-.4*crease;c+=sunc*crease*(.05+.35*pow(r,3.));
      float edge=smoothstep(.93,.985,abs(q.x))+smoothstep(.975,.99,q.y);c+=sunc*min(edge,1.)*.16;c*=mix(.45,1.,smoothstep(0.,.16,q.y));
      c*=1.+.08*vI.x;c+=vI.x*vec3(.84,1.,.94)*(.03+.27*pow(max(n.z*sign(n.z),0.),22.))*mix(1.,.45,q.y);
      float al=mix(.96,.86,abs(dot(n,V)));if(vB.w>.5){al=1.;c=vec3(.8)*(.1+max(d,0.))+pow(r,30.);}
      gl_FragColor=vec4(c,al);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const o = new THREE.Mesh(g, m); o.frustumCulled = false;
  o.userData.set = () => { packs.forEach((p, i) => { A.setXYZW(i, p.x, p.y, p.z, p.th); B.setXYZW(i, p.T, p.b, p.gone * p.out, p.seed); }); A.needsUpdate = B.needsUpdate = true; }; return o;
}

/** Thin steady lines of pale light, never thinner than about a pixel. userData.put(i, from, to, strength). */
function light2({ THREE }, n) {
  const g = new THREE.InstancedBufferGeometry(), a = ["a", "b"].map((s) => { const x = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); x.setUsage(THREE.DynamicDrawUsage); g.setAttribute(s, x); return x; }), p = [], ix = [], N = 24;
  for (let i = 0; i <= N; i++) { p.push((i / N) ** 4, -1, 0, (i / N) ** 4, 1, 0); if (i < N) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.instanceCount = n;
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 a,b;varying float vS,vK;void main(){vec3 A=(viewMatrix*vec4(a.xyz,1.)).xyz,B=(viewMatrix*vec4(b.xyz,1.)).xyz;vec3 d=A-B;float L=max(length(d),.001);d/=L;
      float e=L;if(d.z>0.)e=min(L,max(0.,(-.6-B.z)/d.z));vec3 q=B+d*e*position.x,n=normalize(cross(d,q)+1e-6);float w=max(.055,length(q)*.0016);vS=position.y;vK=a.w;gl_Position=projectionMatrix*vec4(q+n*w*position.y,1.);}`,
    fragmentShader: `varying float vS,vK;void main(){float e=1.-vS*vS;gl_FragColor=vec4(vec3(.8,1.,.93)*.8*vK*e*e,1.);}` }));
  o.frustumCulled = false; o.renderOrder = 4; o.userData = { put(i, from, to, k) { a[0].setXYZW(i, from.x, from.y, from.z, k); a[1].setXYZW(i, to.x, to.y, to.z, 0); }, done() { a[0].needsUpdate = a[1].needsUpdate = true; } }; return o;
}

/** Shipyard at L1. The catcher faces +z, centred on the stream; the yard spreads out behind it. */
function shipyard(k, inst) {
  const { THREE, PAL } = k, g = new THREE.Group(), V = (x, y, z) => new THREE.Vector3(x, y, z), Y = V(0, 1, 0), rods = [], fine = [], rod = (a, b, r, list = rods) => list.push((o) => { const d = b.clone().sub(a), l = d.length(); o.position.copy(a).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(Y, d.normalize()); o.scale.set(r, l, r); });
  const metal = k.std(PAL.metal, { metalness: 0.45, roughness: 0.35 }), dark = k.std(0x2b2f36), lamps = [];
  const truss = (a, b, w, n) => { const d = b.clone().sub(a).normalize(), s = V(0.3, 1, 0.2).cross(d).normalize(), u = d.clone().cross(s), c = [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([x, y]) => s.clone().multiplyScalar(x * w).addScaledVector(u, y * w)), L = a.distanceTo(b), at = (i, j) => a.clone().addScaledVector(d, L * i / n).add(c[j % 4]);
    for (let j = 0; j < 4; j++) { rod(at(0, j), at(n, j), 0.34); for (let i = 0; i <= n; i++) { rod(at(i, j), at(i, j + 1), 0.2); if (i < n) rod(at(i, j), at(i + 1, j + (i % 2)), 0.18); } } };
  const polar = (r, a, z) => V(r * Math.cos(a), r * Math.sin(a), z), T = (r, w, x, y, z, m = metal) => { const o = k.mesh(new THREE.TorusGeometry(r, w, 10, 72), m, x, y, z); o.castShadow = o.receiveShadow = false; g.add(o); return o; };
  // Catcher: a wide ring, a net drawn in to a throat, and a receiving drum
  T(41, 1.1, 0, 0, 6); T(38.6, 0.45, 0, 0, 2); T(41, 0.4, 0, 0, 8.4, k.lit(0xfff0d0, 0.9)); T(25, 0.35, 0, 0, -16); T(12, 0.8, 0, 0, -34);
  for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12; rod(polar(41, a, 6), polar(25, a, -16), i % 2 ? 0.12 : 0.34); rod(polar(25, a, -16), polar(12, a, -34), i % 2 ? 0.12 : 0.3); rod(polar(41, a, 6), polar(38.6, a + 0.13, 2), 0.16); for (const [r, z] of [[36, -1], [31, -8], [21, -21], [16.5, -27.5]]) rod(polar(r, a, z), polar(r, a + Math.PI / 12, z), 0.1); if (i % 3 === 0) lamps.push([...polar(42.4, a, 7).toArray(), 1]); }
  const drum = k.mesh(new THREE.CylinderGeometry(12, 9, 26, 32, 1, true).rotateX(Math.PI / 2), k.std(0x8d949d, { side: 2, metalness: 0.4 }), 0, 0, -47); g.add(drum);
  // Spine and building frames, running off to the left and down past the catcher
  truss(V(0, -14, -62), V(-150, -14, -62), 5, 20); truss(V(0, 0, -62), V(0, 72, -62), 3.2, 10); truss(V(4, -10, -62), V(66, -30, -70), 3.2, 9);
  // A ship half built: ribs along x, plated at one end
  const rib = new THREE.TorusGeometry(1, 0.035, 8, 40).rotateY(Math.PI / 2), ribs = [], hull = (x) => 17 * Math.sqrt(Math.max(0.04, 1 - ((x + 96) / 62) ** 2)) , hy = 14, hz = -58;
  for (let i = 0; i <= 14; i++) { const x = -154 + i * 8.2, r = hull(x); ribs.push((o) => { o.position.set(x, hy, hz); o.scale.set(9, r, r); }); }
  for (let j = 0; j < 14; j++) { const a = j * Math.PI / 7; for (let i = 0; i < 14; i++) { const x = -154 + i * 8.2; rod(V(x, hy + hull(x) * Math.cos(a), hz + hull(x) * Math.sin(a)), V(x + 8.2, hy + hull(x + 8.2) * Math.cos(a), hz + hull(x + 8.2) * Math.sin(a)), 0.2); } }
  inst(g, rib, metal, ribs, false);
  const pts = []; for (let i = 0; i <= 12; i++) { const x = -154 + i * 4.4; pts.push(new THREE.Vector2(hull(x) * 0.985, x)); } const skin = k.mesh(new THREE.LatheGeometry(pts, 14, 0, 4.6).rotateZ(-Math.PI / 2), k.std(0xb9c0c9, { side: 2, metalness: 0.4, roughness: 0.4, flatShading: true }), 0, hy, hz); skin.scale.x = 1; skin.castShadow = false; g.add(skin);
  for (const x of [-140, -100, -60]) for (const s of [-1, 1]) rod(V(x, -9, -62), V(x + s * 6, hy - hull(x) * 0.9, hz), 0.35);
  const hab = k.mesh(new THREE.CapsuleGeometry(6, 16, 8, 24).rotateZ(Math.PI / 2), k.std(PAL.white), 70, -31, -70); g.add(hab); T(6.2, 0.4, 62, -31, -70, dark).rotation.y = Math.PI / 2; T(6.2, 0.4, 78, -31, -70, dark).rotation.y = Math.PI / 2;
  inst(g, new THREE.CylinderGeometry(1, 1, 1, 6), metal, rods, false);
  // Solar wings on the mast
  const cells = []; for (const s of [-1, 1]) for (let i = 0; i < 6; i++) for (const y of [47, 63]) cells.push((o) => { o.position.set(s * (9 + i * 9.4), y, -62); o.rotation.x = -0.12; o.rotation.y = -0.35; o.scale.set(8.9, 15.5, 0.25); });
  inst(g, new THREE.BoxGeometry(1, 1, 1), k.std(0x122a5c, { metalness: 0.6, roughness: 0.22, emissive: 0x06112e }), cells, false); for (const y of [47, 63]) rod(V(-60, y, -63), V(60, y, -63), 0.4);
  for (let i = 0; i < 10; i++) lamps.push([-150 + i * 15, -20.5, -56, 1]); for (const x of [58, 66, 74, 82]) lamps.push([x, -27, -63.6, 1.3]); lamps.push([0, 74, -60, 1.6], [-154, 14, -56, 1.6], [-90, 34, -56, 1.4], [-120, 32, -55, 1.2], [-60, 31, -55, 1.2]);
  inst(g, new THREE.SphereGeometry(0.55, 10, 8), k.lit(PAL.power, 1.6), lamps.map(([x, y, z, s]) => (o) => { o.position.set(x, y, z); o.scale.setScalar(s); }), false);
  const work = [[-70, 18, -40], [-112, 6, -38], [-84, 30, -48]].map((p) => { const s = k.glow(0xfff4e0, 9, 0.9); s.position.set(...p); g.add(s); return s; });
  g.userData.turn = (t) => { drum.rotation.z = t * 0.3; work.forEach((s, i) => { s.material.opacity = 0.75 + 0.1 * Math.sin(t * 2 + i * 2); }); }; return g;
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

/** One curved surface: the kit's cratered ground in the middle, hills beyond, a sphere at large scale. Fine relief is in the shader. */
function ground({ THREE, moonGround, noise, fbm, smooth, realGround }) {
  const base = moonGround({ size: 900, seg: 1, seed: 3 }).heightAt, rings = 380, seg = 420, A = 2.7 * R, pos = [0, 0, 0], qs = [0, 0], ix = [];
  // Level along the track (z > 0). Past the muzzle (z < 0) the ground drops into a wide crater, then lies low under the flight path.
  const h = (x, z) => {
    const d = Math.hypot(x, z), side = smooth(14, 150, Math.abs(x)), clear = z > 0 ? side : Math.max(side * 0.8, smooth(0, 60, -z) * 0.3); let y = d < 520 ? base(x, z) * (1 - smooth(380, 520, d)) * clear : 0;
    if (d > 60) { const f = smooth(60, 900, d); y += f * 120 * (fbm(x / 700 + 40, z / 700 + 40, 31, 4) - 0.5) * clear + smooth(3000, 30000, d) * 900 * (noise(x / 14000 + 90, z / 14000 + 90, 8) - 0.7); }
    const b = Math.hypot(x * 0.8, z + 950) / 920; if (b < 1.25) y += b < 1 ? -210 * (1 - b * b) ** 1.3 : 0;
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
        for(int i=0;i<6;i++){float L=pow(2.6,k0+float(i));if(L>90000.)break;float w=i==0?1.-f:(i==5?f:1.);if(L<60.)w*=.4+.6*smoothstep(4.,18.+L,min(abs(p.x),200.)+max(-p.y,0.)+14.*(nn(p*.13)-.5));
          vec2 u=p/L+17.3*(k0+float(i)),c=floor(u);
          for(int x=-1;x<2;x++)for(int y=-1;y<2;y++){vec2 b=c+vec2(x,y);float r=hh(b+3.1);if(r<.45)continue;vec2 o=u-b-.5-.6*(vec2(hh(b),hh(b+7.7))-.5);r=.08+.36*pow((r-.45)/.55,2.5);float d=length(o)/r;if(d<1.7){float fr=.4+.6*hh(b+21.);g+=w*fr*o/(r*max(d,.01))*(d<1.?.62*d*smoothstep(1.03,.9,d):-.26*smoothstep(1.,1.16,d)*(1.-smoothstep(1.1,1.7,d)));al+=w*.05*fr*(1.-smoothstep(.8,1.7,d));}}
          al+=w*.085*(nn(u*1.7)-.5);}
        return vec3(g,al);}
      vec3 moonV;`)
      .replace("#include <color_fragment>", `vec2 fx=dFdx(vQ),fy=dFdy(vQ);moonV=lunar(vQ,sqrt(length(fx)*length(fy))+.15*max(length(fx),length(fy)));
        float mare=smoothstep(.42,.62,.6*nn(vQ/95000.+4.2)+.4*nn(vQ/31000.+1.7));
        float al=mix(.36,.2,mare*smoothstep(2000.,40000.,length(vQ)))+moonV.z;
        float on=smoothstep(-12.,10.,vQ.y)*(1.-smoothstep(500.,700.,vQ.y));al*=1.-.2*on*(1.-smoothstep(5.,24.,abs(vQ.x)+9.*nn(vQ*.22)));
        float tr=abs(vQ.x-9.5-1.2*sin(vQ.y*.05));al*=1.-.3*on*smoothstep(.34,.2,abs(tr-1.1))*(.7+.3*sin(vQ.y*9.));
        diffuseColor.rgb=vec3(1.,.98,.95)*max(al,.05);`)
      .replace("#include <normal_fragment_maps>", `normal=normalize(normal-(viewMatrix*vec4(moonV.x,0.,moonV.y,0.)).xyz);`);
  };
  realGround(m, R); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.frustumCulled = false; o.userData.heightAt = h; return o;
}
