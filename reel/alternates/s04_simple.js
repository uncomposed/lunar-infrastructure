// s04: what comes down lifts what goes up. The tether tip sets down cargo, takes
// the tank, and carries the camera away with it.
export function create(kit) {
  const { THREE, clamp, lerp, smooth } = kit;
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), RAD = Math.PI / 180;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 16 / 9, 0.3, 80000);
  const R = 6000; // Moon radius in this shot: small enough that the curve shows
  const { dir } = kit.sun(scene, [-0.65, 0.48, 0.55], { reach: 40 });
  const stars = kit.stars(30000, 2600); scene.add(stars);

  // Near ground, bent to the sphere and faded out with height over a full Moon below.
  const ground = kit.moonGround({ size: 1100 });
  const gp = ground.geometry.attributes.position;
  for (let i = 0; i < gp.count; i++) gp.setY(i, gp.getY(i) - (gp.getX(i) ** 2 + gp.getZ(i) ** 2) / (2 * R));
  ground.geometry.computeVertexNormals();
  const fade = { value: 1 };
  ground.material.transparent = true;
  ground.material.onBeforeCompile = (s) => {
    s.uniforms.uFade = fade;
    s.vertexShader = "varying float vR;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvR=length(position.xz);");
    s.fragmentShader = "uniform float uFade;varying float vR;\n" + s.fragmentShader.replace("#include <dithering_fragment>", "#include <dithering_fragment>\ngl_FragColor.a*=uFade*(1.-smoothstep(280.,540.,vR));");
  };
  ground.renderOrder = -1; scene.add(ground);
  const ball = kit.moon(R, dir); ball.geometry = new THREE.SphereGeometry(R, 256, 192);
  // Own surface for the ball: sparse, uneven craters that hold up at this height.
  ball.material.fragmentShader = `uniform vec3 S;varying vec3 vN,vP,vW;
    float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
    float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
    float cr(vec3 p){vec3 i=floor(p-.5);float o=0.;for(int x=0;x<2;x++)for(int y=0;y<2;y++)for(int z=0;z<2;z++){vec3 g=i+vec3(x,y,z);if(h3(g+19.)>.7)continue;vec3 c=g+.5+.3*(vec3(h3(g),h3(g+3.),h3(g+7.))-.5);
      float k=h3(g+11.),R=.1+.24*k*k,d=length(p-c)/R;if(d<1.6){float rim=.3*exp(-9.*(d-1.)*(d-1.));o+=R*(min(d*d-1.,0.)+rim*(1.-smoothstep(1.3,1.6,d)));}}return o;}
    float H(vec3 p){vec3 q=p+.02*(vec3(n3(p*31.),n3(p*31.+5.),n3(p*31.+9.))-.5);return .2*(cr(q*6.)/6.+cr(q*15.+4.)/15.+cr(q*38.+9.)/38.+cr(q*90.)/90.)+.006*n3(p*25.)+.0022*n3(p*70.);}
    void main(){vec3 N=normalize(vN);float e=.0015,h=H(vP);vec3 a=normalize(cross(vP,vec3(.3,1.,.2))),b=cross(vP,a);vec3 n=normalize(N-(a*(H(vP+a*e)-h)+b*(H(vP+b*e)-h))/e);
      float al=.23*(.55+.45*n3(vP*9.+2.)+.3*n3(vP*47.)+.2*n3(vP*190.));gl_FragColor=vec4(vec3(1.,.98,.95)*al*(max(dot(n,S),0.)*1.9+.03),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`;
  ball.position.y = -R - 14; ball.rotation.set(0.7, 0.4, 0.2); scene.add(ball);

  const put = (o, x, y, z) => { o.position.set(x, y + ground.heightAt(x, z), z); scene.add(o); return o; };
  const TY = 1.45 + ground.heightAt(0, 0), POD = V(4.3, 1.1 + ground.heightAt(4.3, 0.6), 0.6);
  const tank = put(kit.tank(), 0, 1.45, 0), halo = tank.children.find((c) => c.isSprite);
  const pod = kit.cargoPod(); scene.add(pod);
  const plant = put(kit.plant(), -15, 0, -16); plant.rotation.y = 0.35;
  put(kit.lander(), 24, 0, -34);
  put(kit.panel(), -24, 0, -6); put(kit.panel(), -28, 0, -18); put(kit.panel(), 9, 0, -30);
  const tip = kit.tetherTip(); scene.add(tip);
  const beacon = tip.userData.beacon;
  // Duller metal on the grapple: seen from above, the kit's finish flares white.
  tip.traverse((o) => { if (o.isMesh && o.material.metalness > 0.5) o.material.roughness = 0.55; });

  // The tether: a ribbon that never gets thinner than a pixel or so.
  const N = 220, L = 60000, sPos = [], side = [], idx = [];
  for (let i = 0; i <= N; i++) { const s = (i / N) ** 3; sPos.push(s * L, 0, 0, s * L, 0, 0); side.push(-1, 1); if (i < N) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const lg = new THREE.BufferGeometry(); lg.setAttribute("position", new THREE.Float32BufferAttribute(sPos, 3)); lg.setAttribute("side", new THREE.Float32BufferAttribute(side, 1)); lg.setIndex(idx);
  const lu = { A: { value: V() }, D: { value: V(0, 1, 0) }, K: { value: 0.001 } };
  const line = new THREE.Mesh(lg, new THREE.ShaderMaterial({ uniforms: lu, transparent: true, depthWrite: false, side: 2, blending: THREE.AdditiveBlending,
    vertexShader: `uniform vec3 A,D;uniform float K;attribute float side;varying float vD,vS,vF;void main(){float d=position.x;vec3 p=(viewMatrix*vec4(A+D*d,1.)).xyz;vec3 t=normalize(mat3(viewMatrix)*D);vec3 n=normalize(cross(p,t));
      float w=max(.05,K*length(p));vF=smoothstep(3.,14.,length(p));p+=n*side*w*2.;vD=d;vS=side;gl_Position=projectionMatrix*vec4(p,1.);}`,
    fragmentShader: `varying float vD,vS,vF;void main(){float a=exp(-vS*vS*5.);float f=fract(vD/45.);float node=smoothstep(.1,.02,abs(f-.5));
      vec3 c=vec3(.72,.8,.9)*.85+vec3(1.,.72,.25)*node*2.2;gl_FragColor=vec4(c*a*(.35+.65*exp(-vD/9000.))*(.15+.85*vF),1.);}` }));
  line.frustumCulled = false; scene.add(line);

  const spark = kit.glow(kit.PAL.power, 1, 1.6); scene.add(spark);
  const flash = kit.glow(kit.PAL.power, 1.6, 2); scene.add(flash);
  const home = kit.glow(kit.PAL.power, 1, 1.8); home.position.set(-3, 2, -5); scene.add(home);
  const dust = kit.particles(500, 0x8d8a86, 0.45, { opacity: 0.35 }); scene.add(dust);

  const earth = kit.earth(2300, dir); scene.add(earth);
  const eAz = 14 * RAD, eEl = -22.5 * RAD, eDir = V(Math.sin(eAz) * Math.cos(eEl), Math.sin(eEl), -Math.cos(eAz) * Math.cos(eEl));

  // Keyframes with smooth (Catmull-Rom) interpolation between them.
  const spline = (keys, t, out) => {
    let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
    const a = keys[i], b = keys[i + 1], h = b[0] - a[0], u = clamp((t - a[0]) / h), u2 = u * u, u3 = u2 * u;
    for (let k = 1; k < a.length; k++) {
      const p = keys[i - 1] ?? a, q = keys[i + 2] ?? b;
      const m0 = i ? (b[k] - p[k]) / (b[0] - p[0]) * h : 0, m1 = q === b ? 0 : (q[k] - a[k]) / (q[0] - a[0]) * h;
      out[k - 1] = (2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * b[k] + (u3 - u2) * m1;
    }
    return out;
  };

  // Camera riding rig: distance to the subject, heading, pitch, where the subject sits on screen, lens.
  const RIDE = [
    // t,   dist, yaw, pitch, sx,   sy,    fov
    [2.3,  11.5,  12,   6,  -0.12, -0.12, 48],
    [3.3,  12.0,  10,   4,  -0.08, -0.28, 47],
    [4.3,   8.0,  14,   5,  -0.06, -0.12, 43],
    [4.9,   8.4,  12,  -2,  -0.08,  0.0,  46],
    [5.8,  11,     6, -46,  -0.22,  0.20, 54],
    [6.7,  14,     2, -56,  -0.25,  0.22, 56],
    [7.9,  22,     0, -32,  -0.24,  0.10, 48],
    [9.0,  34,     0, -27,  -0.20,  0.12, 45],
  ];
  const rv = [0, 0, 0, 0, 0, 0], subject = V(), fwd = V(), rgt = V(), up = V(), ray = V();
  const ridePos = V(), rideQ = new THREE.Quaternion(), openPos = V(), openQ = new THREE.Quaternion(), mat = new THREE.Matrix4(), look = V(), Y = V(0, 1, 0), tipP = V(), ov = [0, 0, 0, 0, 0, 0, 0];
  const OPEN = [
    // t,  camera x, y, z,   look x, y, z
    [0.0,  -4.4, 0.8, 11.0,   1.4, 4.3, 0],
    [1.2,  -4.4, 0.8, 11.1,   1.6, 5.2, -1],
    [2.3,  -3.8, 1.2, 11.8,   1.8, 3.4, 0],
    [3.3,  -3.2, 1.6, 11.0,   1.4, 3.2, 0],
  ];

  // A little dust: the pod touching down, the tank leaving.
  let now = 0;
  const puff = (i, a, b, c, out) => {
    const first = i < 340, age = now - (first ? 2.3 : 4.5) - c * 0.15, ang = a * 6.2832, sp = 0.5 + 1.9 * b * b;
    const r = (first ? 0.9 : 0.75) + sp * Math.max(0, age) * 1.2, y = Math.max(0.03, 0.9 * c * sp * age - 0.8 * age * age);
    out.set((first ? POD.x : 0) + r * Math.cos(ang), y, (first ? POD.z : 0) + r * Math.sin(ang));
    return age < 0 ? 0 : 0.55 * Math.max(0, 1 - age / 1.6);
  };

  function update(t) {
    // Flight of the tip. Down: a cycloid cusp, so height falls as a square and drift as a cube.
    const down = 1 - clamp(t / 2.45), climb = clamp((t - 4.5) / 4.5);
    const h = 2300 * climb ** 2.6 + 9 * smooth(4.5, 5.4, t) * (1 - climb);
    const drift = 1900 * climb ** 2.8;
    const podTipY = POD.y + 2.02, tankTipY = TY + 2.2; // puts each ring between the claws
    if (t < 2.55) tipP.set(POD.x + 45 * down ** 3, podTipY + 250 * down ** 2.3, POD.z - 460 * down ** 3);
    else if (t < 4.5) {
      const rise = smooth(2.75, 3.15, t), over = smooth(2.95, 3.75, t), sink = smooth(3.7, 4.12, t);
      tipP.set(lerp(POD.x, 0, over), lerp(lerp(podTipY, tankTipY + 1.7, rise), tankTipY, sink), lerp(POD.z, 0, over));
    } else tipP.set(0, tankTipY + h, drift);
    tip.position.copy(tipP);
    const grip = t < 3 ? 1.15 * (1 - smooth(2.55, 2.85, t)) : 1.15 * smooth(4.14, 4.36, t);
    tip.userData.grip(grip);

    if (t < 2.55) pod.position.set(tipP.x, tipP.y - 2.02, tipP.z); else pod.position.copy(POD);
    if (t >= 4.4) tank.position.set(tipP.x, tipP.y - 2.2, tipP.z); else tank.position.set(0, TY, 0);
    subject.copy(tank.position); subject.y += 1.1;

    // Cameras.
    spline(OPEN, t, ov);
    openPos.set(ov[0], ov[1], ov[2]); look.set(ov[3], ov[4], ov[5]);
    openQ.setFromRotationMatrix(mat.lookAt(openPos, look, Y));
    spline(RIDE, Math.max(t, 2.3), rv);
    const [dist, yaw, pitch, sx, sy, fov] = rv, cy = Math.cos(yaw * RAD), syaw = Math.sin(yaw * RAD), cp = Math.cos(pitch * RAD), sp = Math.sin(pitch * RAD);
    fwd.set(syaw * cp, sp, -cy * cp); rgt.set(cy, 0, syaw); up.crossVectors(rgt, fwd);
    const th = Math.tan(fov * RAD / 2);
    ray.copy(fwd).addScaledVector(rgt, sx * th * 16 / 9).addScaledVector(up, sy * th).normalize();
    ridePos.copy(subject).addScaledVector(ray, -dist);
    rideQ.setFromRotationMatrix(mat.lookAt(ridePos, look.copy(ridePos).add(fwd), Y));
    const w = smooth(2.0, 3.4, t);
    camera.position.lerpVectors(openPos, ridePos, w); camera.quaternion.slerpQuaternions(openQ, rideQ, w);
    camera.fov = lerp(58, fov, w);
    // Engine-free shudder as the line takes the load.
    const shake = smooth(4.5, 4.9, t) * (1 - 0.7 * smooth(6, 8.5, t));
    camera.position.x += Math.sin(t * 47) * 0.025 * shake; camera.position.y += Math.sin(t * 61 + 1) * 0.02 * shake;
    camera.near = 0.3 + camera.position.y * 0.002; camera.updateProjectionMatrix();

    // Tether leans slowly over as it turns.
    const phi = lerp(-0.17, 0.2, t / 9);
    lu.D.value.set(Math.sin(phi), Math.cos(phi), 0); lu.A.value.copy(tipP); lu.A.value.y += 2.3;
    lu.K.value = Math.tan(camera.fov * RAD / 2) * 0.0024;

    const far = camera.position.distanceTo(tipP);
    spark.position.copy(tipP); spark.position.y += 1; spark.scale.setScalar(far * 0.075);
    spark.material.opacity = smooth(14, 90, far) * (t < 3 ? 1 : 0);
    beacon.scale.setScalar(clamp(far * 0.07, 1.1, 5)); beacon.material.opacity = 0.3 + 0.5 * smooth(8, 40, far);
    const grab = t > 4.3 ? Math.exp(-(t - 4.34) * 9) * smooth(4.3, 4.34, t) : 0;
    flash.position.set(0, TY + 1.85, 0.35); flash.material.opacity = grab; flash.scale.setScalar(0.8 + 2.2 * smooth(4.3, 4.6, t)); flash.visible = grab > 0.01;
    halo.material.opacity = lerp(0.8, 0.45, smooth(2.6, 3.6, t)) + 0.35 * smooth(6, 8, t);
    halo.scale.setScalar(Math.max(5.2, camera.position.distanceTo(tank.position) * 0.17));

    const alt = camera.position.y;
    fade.value = 1 - smooth(140, 750, alt); ground.visible = fade.value > 0.001; ball.visible = alt > 12;
    home.scale.setScalar(Math.max(1, camera.position.distanceTo(home.position) * 0.035)); home.material.opacity = smooth(25, 160, alt); home.visible = alt > 25;
    plant.userData.run(t); plant.userData.glow(0.8);

    now = t; dust.userData.update(puff);

    stars.position.copy(camera.position);
    earth.position.copy(camera.position).addScaledVector(eDir, 22000); earth.userData.drift = t * 0.004;
  }
  return { scene, camera, update, bloom: 0.55 };
}
