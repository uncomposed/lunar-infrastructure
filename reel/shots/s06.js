// s06: the shuttle skims Earth's upper air to slow down. It falls, burns, then floats out into low orbit.
// The shuttle stays at the origin. Earth, its air and the horizon are drawn analytically on a dome around the
// camera, so the fall from high up to the skim is one continuous move with no edges or depth trouble.
// The plasma lives in the shuttle's own frame: the shield leads (-y), so everything streams toward +y.

const NOISE = `float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;
// Fire colour by heat, and a gap that keeps plasma from ever veiling the blue tank.
const FIRE = `uniform vec3 T;
vec3 fire(float i){vec3 c=mix(vec3(.85,.08,.3),vec3(1.,.3,.07),smoothstep(.1,.5,i));return mix(c,vec3(1.,.74,.42),smoothstep(.5,1.15,i));}
float gap(vec3 v){float k=dot(T,v)/dot(v,v);float g=smoothstep(1.1,3.2,length(v*k-T));return mix(k<1.?.4:.06,1.,g);}`;

export function create(k) {
  const { THREE, lerp, smooth } = k, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(45, 16 / 9, 0.3, 9000);
  const { light, fill, dir } = k.sun(scene, undefined, { reach: 11, fill: 0.1 });
  const stars = k.stars(5000); stars.renderOrder = -20; scene.add(stars);
  const planet = sky(k, dir); scene.add(planet);

  const shine = new THREE.DirectionalLight(0x9cc4ff, 0); shine.position.set(60, -80, 40); scene.add(shine); // sunlight off the sea below

  // Shuttle with its load, turned so the tank rides uppermost.
  const rig = new THREE.Group(), ship = new THREE.Group(), body = k.shuttle(); scene.add(rig); rig.add(ship); ship.add(body);
  load(k, ship); const tank = ship.userData.tank;
  const hot = heatSkin(k); ship.add(hot);

  // The camera stops down for the fire, so the tank must too or it would wash out to white.
  const [glass, core] = tank.children, blue = core.material.color.clone(), deep = new THREE.Color(0x1c86ff).multiplyScalar(0.95);

  // Plasma
  const u = { t: { value: 0 }, F: { value: 0 }, On: { value: 0 }, Off: { value: 0 }, T: { value: V() } };
  const shells = [0.2, 0.5, 0.95, 1.6].map((o, i) => shell(k, u, o, i)), ribbons = streamers(k, u, 170), sparks = streaks(k, u, 300);
  rig.add(...shells, ribbons, sparks);
  const bow = k.glow(0xff7a35, 15, 0.55); bow.position.set(0, -1.6, 0); rig.add(bow);
  const embers = [[0, 0.6, 6.4], [6.4, 0.6, 0]].map(([x, y, z]) => { const l = new THREE.PointLight(0xff6a2a, 0, 16, 1.6); l.position.set(x, y, z); rig.add(l); return l; });

  // Camera, measured from the shuttle: [time, degrees ahead(+) or behind(-) of abeam, degrees up, distance, aim along the path, aim up, roll, field of view]
  const cam = track([
    [0.0, -58, 16, 21, 2.0, 0.0, -0.06, 46],
    [0.9, -54, 15, 17, 0.8, 0.0, -0.08, 46],
    [1.9, -27, 13, 14, -2.6, 0.1, -0.10, 46],
    [3.0, -21, 11, 12.6, -2.7, 0.1, -0.13, 45],
    [4.1, -8, 9, 13.2, -2.0, 0.1, -0.09, 44],
    [5.0, 3, 8, 17, -0.8, -0.9, -0.03, 42],
    [7.0, 2, 7.5, 24, -0.6, -1.7, 0.0, 40],
  ]), c = new Float64Array(7);
  const at = V(), rad = Math.PI / 180, up = V(), side = V(0, 0, 1), fwd = V();

  const shot = {
    marks(t) {
      const out = [["shield", body.localToWorld(V(0, -0.5, 3)), 2.5], ["earth", camera.localToWorld(V(68, -42, -130)), 30]];
      if (t > 1.5 && t < 4.3) out.push(["fire", rig.localToWorld(V(0, -2.4, 0)), 5]); return out;
    },
    scene, camera, bloom: 0.5,
    update(t) {
      const F = smooth(1.0, 1.75, t) * (1 - 0.75 * smooth(3.85, 4.5, t)), air = smooth(1.0, 1.6, t) * (1 - smooth(3.9, 4.6, t));
      const flick = 1 + 0.05 * Math.sin(t * 7) + 0.03 * Math.sin(t * 12 + 1);

      // Path: a steep fall that levels off into the skim, then nearly level flight.
      const dive = lerp(52, 7, smooth(0, 1.9, t)) - 7 * smooth(3.9, 6, t), shake = air * 0.05;
      rig.rotation.set(0, 0, Math.PI / 2 - dive * rad);
      ship.rotation.set(0.012 * air * Math.sin(t * 5.8), Math.PI + 0.02 * Math.sin(t * 1.3), 0.014 * air * Math.sin(t * 4.6 + 2));
      ship.position.set(shake * Math.sin(t * 7.4), shake * Math.sin(t * 8.6 + 1), shake * Math.sin(t * 6.2 + 2));

      // Camera. Shake and flame speed are kept slow on purpose: faster, the bright fire breaks the three-flashes-a-second limit (flash.mjs).
      cam(t, c); const az = c[0] * rad, el = c[1] * rad;
      fwd.set(Math.cos(dive * rad), -Math.sin(dive * rad), 0); up.set(-fwd.y, fwd.x, 0);
      at.set(0, 0, 0).addScaledVector(fwd, c[3]).addScaledVector(up, c[4]);
      camera.position.copy(at).addScaledVector(fwd, c[2] * Math.sin(az) * Math.cos(el)).addScaledVector(side, c[2] * Math.cos(az) * Math.cos(el)).addScaledVector(up, c[2] * Math.sin(el));
      camera.lookAt(at); camera.rotateZ(c[5] + air * 0.008 * Math.sin(t * 5.4));
      camera.rotateX(air * (0.006 * Math.sin(t * 6.6) + 0.004 * Math.sin(t * 10.6 + 1))); camera.rotateY(air * (0.006 * Math.sin(t * 7.8 + 2) + 0.004 * Math.sin(t * 11.8)));
      camera.fov = c[6]; camera.updateMatrixWorld();
      stars.position.copy(camera.position); planet.position.copy(camera.position);

      // Earth: height above it and distance flown over it, in Earth radii. The ground slows once the fire lets go.
      const s = Math.max(0, t - 4), h = 0.013 + 0.42 * (1 - k.clamp(t / 1.75)) ** 2.4 + 0.017 * smooth(4, 7, t);
      planet.userData.set(h, 0.03 * t - 0.0215 * (s - 0.35 * (1 - Math.exp(-s / 0.35))));

      // Heat: a faint rim first, then all of it, then a slow fade to dark
      const cool = 1 - smooth(4.1, 7.3, t);
      hot.userData.set(smooth(0.25, 1.3, t) * cool, smooth(0.9, 1.7, t) * cool);
      body.userData.heat(0.07 * smooth(0.9, 1.8, t) * cool ** 1.5);

      // Fire: it grows back from the shield, and at the end the last of it is swept away behind
      u.t.value = t * 0.3; u.F.value = F * flick; u.On.value = -6 + 60 * smooth(0.75, 2.1, t); u.Off.value = -8 + 4 * smooth(3.95, 4.3, t) + 56 * k.easeIn((t - 3.95) / 0.85);
      const on = t > 0.75 && t < 4.85; for (const m of shells) m.visible = on; ribbons.visible = sparks.visible = on;
      tank.updateWorldMatrix(true, false); u.T.value.setFromMatrixPosition(tank.matrixWorld).applyMatrix4(camera.matrixWorldInverse);
      core.material.color.lerpColors(blue, deep, air); glass.material.opacity = lerp(0.22, 0.07, air);
      bow.material.opacity = 0.07 * air * flick; bow.visible = air > 0.01;
      for (const l of embers) l.intensity = 9 * air * flick;
      light.intensity = 5 - 3.9 * air; fill.intensity = 0.4 + 0.35 * smooth(4.3, 5.5, t); fill.groundColor.setRGB(0.16, 0.26, 0.42);
      shine.intensity = 0.9 * smooth(4.2, 5.4, t); planet.userData.expose(1 - 0.8 * air); shot.bloom = lerp(0.45, 0.24, air);
    },
  };
  return shot;
}

/** Tank and folded tug, seated exactly as s05 leaves them. */
function load(k, ship) {
  const { THREE, PAL } = k, tank = k.tank("tank-1"), tug = k.tug();
  tank.position.set(-1.1, 2.38, 0); tank.children.find((c) => c.isSprite).scale.setScalar(4.2);
  tug.position.set(0.95, 2.47, 0.5); tug.scale.setScalar(0.85); tug.userData.fold(1); ship.add(tank, tug); ship.userData.tank = tank; ship.userData.is = "shuttle";
  const c = document.createElement("canvas"); c.width = 128; c.height = 256; const g = c.getContext("2d"), grad = g.createLinearGradient(0, 0, 128, 256);
  grad.addColorStop(0, "#5f8fe0"); grad.addColorStop(0.55, "#284b98"); grad.addColorStop(1, "#1b3470"); g.fillStyle = grad; g.fillRect(0, 0, 128, 256); g.strokeStyle = "#0a1230"; g.lineWidth = 3;
  for (let x = 0; x <= 128; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 256); g.stroke(); }
  for (let y = 0; y <= 256; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(128, y); g.stroke(); }
  g.strokeStyle = "#aab8d0"; g.lineWidth = 7; g.strokeRect(0, 0, 128, 256);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace;
  const cell = new THREE.MeshStandardMaterial({ map, emissiveMap: map, emissive: 0xffffff, emissiveIntensity: 0.22, metalness: 0.3, roughness: 0.35, side: 2 });
  const metal = k.std(PAL.metal, { metalness: 0.75, roughness: 0.4 }), dark = k.std(0x2a2d33);
  for (const [x, r, high] of [[-1.1, 0.98, 0.62], [0.95, 0.82, 0.3]]) {
    const q = new THREE.Group(); q.position.set(x, 0.9, 0); ship.add(q); q.add(k.mesh(new THREE.TorusGeometry(r, 0.07, 8, 40).rotateX(Math.PI / 2), dark, 0, 0.07));
    for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + Math.PI / 4, p = new THREE.Group(); p.position.set(r * Math.cos(a), 0, r * Math.sin(a)); p.rotation.y = -a; q.add(p); p.add(k.mesh(new THREE.BoxGeometry(0.1, high, 0.18), metal, 0, high / 2), k.mesh(new THREE.BoxGeometry(0.2, 0.1, 0.18), metal, -0.07, high)); }
  }
}

/** Earth, its air and its horizon, found by ray per pixel. set(height, run) in Earth radii. */
function sky({ THREE, MAPS, GEO, place }, sun) {
  // The skim starts over Egypt and runs east across Arabia.
  const c = place(25, 27);
  const u = { S: { value: sun.clone() }, H: { value: 0.1 }, E: { value: 1 }, M: { value: new THREE.Matrix3() }, mE: MAPS.earth }, m = new THREE.Matrix4(), roll = new THREE.Matrix4(), base = new THREE.Matrix4().makeBasis(c.east, c.up, c.north.clone().negate());
  const o = new THREE.Mesh(new THREE.SphereGeometry(100, 24, 16), new THREE.ShaderMaterial({
    uniforms: u, side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    vertexShader: `varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);p.z=p.w*.99999;gl_Position=p;}`,
    fragmentShader: NOISE + GEO + `
    uniform sampler2D mE;uniform vec3 S;uniform float H,E;uniform mat3 M;varying vec3 vD;
    // Octaves stop when they become smaller than a pixel (px is the pixel's width on the ground).
    float f(vec3 p,float px){float r=0.,a=.5;for(int i=0;i<11;i++){float w=1.-smoothstep(.25,.7,px);r+=a*mix(.5,n3(p),w);if(w<=0.){r+=a*.5;break;}p=p.yzx*2.03+7.1;px*=2.03;a*=.5;}return r;}
    void main(){
      vec3 d=normalize(vD);float r0=1.+H,b=r0*d.y,q=b*b-(2.*H+H*H);
      if(b<0.&&q>0.){
        float l=-b-sqrt(q);vec3 N=normalize(vec3(0.,r0,0.)+d*l),P=M*N;float mu=max(dot(N,-d),.0),px=l*.0011/sqrt(max(mu,.02));
        float day=smoothstep(-.12,.35,dot(N,S));
        vec3 m=geo(mE,P).rgb;float g=1.-smoothstep(.004,.03,m.b-m.r)+.5*(f(P*190.,px*190.)-.5),land=smoothstep(.44,.56,g);
        vec3 sea=m*.7+vec3(.004,.022,.05),soil=m*1.05*(.7+.6*f(P*160.+4.,px*160.));
        vec3 c=mix(sea,soil,land);c+=(1.-land)*pow(max(dot(reflect(-S,N),-d),0.),40.)*vec3(.7,.6,.45);
        float warp=n3(P*9.)+.5*n3(P*21.);float cl=f(P*6.+warp*.9,px*6.),wide=n3(P*4.+9.);float cover=smoothstep(.5,.66,cl+.22*(wide-.45));
        float shade=clamp(.5+4.*(cl-f(P*6.+warp*.9+(M*S)*.03,px*6.)),0.,1.);
        c*=.8+.5*f(P*40.,px*40.);
        float near=(1.-smoothstep(.05,.2,H)),c2=f(P*70.+warp*3.,px*70.),small=smoothstep(.5,.7,c2+.35*(n3(P*17.+3.)-.55))*near;float lump=clamp(.5+5.*(c2-f(P*70.+warp*3.+(M*S)*.25,px*70.)),0.,1.);
        c=mix(c,vec3(.93,.95,1.)*(.55+.45*shade),cover*.92);c=mix(c,vec3(.9,.94,1.)*(.6+.4*lump),small*.85);
        c*=day*1.2;
        float haze=1.-exp(-.028/(mu+.035));c=mix(c,vec3(.24,.5,1.)*day*.95,haze);
        gl_FragColor=vec4(c*E,1.);
      }else{
        float a=b<0.?r0*sqrt(max(1.-d.y*d.y,0.))-1.:H+max(d.y,0.)*.1;vec3 N=normalize(vec3(0.,r0,0.)+d*max(-b,0.));
        float day=smoothstep(-.12,.35,dot(N,S)),x=max(a,0.);
        vec3 c=vec3(.42,.68,1.)*exp(-x/.0022)*1.0+vec3(.1,.3,1.)*exp(-x/.0065)*.55;c*=day;
        gl_FragColor=vec4(c*E,clamp(c.b*1.2,0.,1.));
      }
    }` }));
  o.frustumCulled = false; o.renderOrder = -10;
  o.userData.expose = (x) => { u.E.value = x; };
  // Fly toward +x: the ground turns back under us.
  o.userData.set = (h, run) => { u.H.value = h; roll.makeRotationZ(-run); u.M.value.setFromMatrix4(m.copy(base).multiply(roll)); };
  return o;
}

/** Glowing face of the shield. set(rim, face). */
function heatSkin({ THREE }) {
  const p = []; for (let i = 0; i <= 30; i++) { const a = i / 30; p.push(new THREE.Vector2(4.62 * a, 0.95 * a * a - 0.975)); } p.push(new THREE.Vector2(4.74, 0.1), new THREE.Vector2(4.75, 0.24), new THREE.Vector2(4.6, 0.34));
  const u = { R: { value: 0 }, K: { value: 0 } };
  const o = new THREE.Mesh(new THREE.LatheGeometry(p, 96), new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: `varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: NOISE + `uniform float R,K;varying vec3 vP;void main(){float r=length(vP.xz)/4.7;float n=.6*n3(vP*1.4)+.4*n3(vP*5.);
      float tile=.72+.28*smoothstep(0.,.08,min(abs(fract(vP.x*1.1)-.5),abs(fract(vP.z*1.1)-.5)));
      float rim=smoothstep(.8,1.,r)*R,face=K*(.55+.45*(1.-smoothstep(.1,1.,r)));float h=max(rim,face);h=clamp(h*1.35-(1.-h)*n*.9,0.,1.);
      vec3 c=mix(vec3(.5,.03,.01),vec3(1.,.3,.05),smoothstep(.1,.6,h));c=mix(c,vec3(1.,.42,.12),smoothstep(.6,1.,h));gl_FragColor=vec4(c*h*h*1.15*tile,1.);}` }));
  o.userData.set = (rim, face) => { u.R.value = rim; u.K.value = face; o.visible = rim + face > 0.001; }; return o;
}

/** One layer of shocked air: a cap standing just off the shield that wraps the rim and runs back as an open sleeve. */
function shell({ THREE }, u, off, i) {
  const p = []; for (let j = 0; j <= 26; j++) { const a = j / 26; p.push(new THREE.Vector2((4.75 + off * 0.75) * a + 0.001, 0.95 * a * a - 1.0 - off * (1 - 0.55 * a * a))); }
  const r = p.at(-1).x, y = p.at(-1).y; for (let j = 1; j <= 44; j++) { const s = 34 * (j / 44) ** 1.5; p.push(new THREE.Vector2(r + (0.35 + off * 0.3) * (1 - Math.exp(-s * 0.9)) + s * (0.035 + 0.04 * off), y + s)); }
  const o = new THREE.Mesh(new THREE.LatheGeometry(p, 96), new THREE.ShaderMaterial({ uniforms: { ...u, I: { value: i } }, side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: NOISE + `uniform float t,I;varying vec3 vP,vN,vV;void main(){vP=position;vec3 q=position;float b=smoothstep(1.,14.,q.y);vec2 a=normalize(q.xz+1e-5);
      q.xz+=a*b*(1.7*n3(vec3(a*1.8,q.y*.22-t*7.+I*9.))-.85);vV=(modelViewMatrix*vec4(q,1.)).xyz;vN=normalMatrix*normal;gl_Position=projectionMatrix*vec4(vV,1.);}`,
    fragmentShader: NOISE + FIRE + `uniform float t,F,On,Off,I;varying vec3 vP,vN,vV;void main(){
      float y=vP.y,r=length(vP.xz);vec2 a=vP.xz/max(r,.01);float back=max(y,0.);
      float edge=clamp(1.-abs(dot(normalize(vN),normalize(vV))),0.,1.);
      // Long streaks: fine round the body, stretched along the flow, sliding back.
      float w=n3(vec3(a*2.5,y*.2-t*6.+I*5.));float s1=n3(vec3(a*(9.+3.*I)+w*1.3,y*.16-t*5.+I*13.)),s2=n3(vec3(a*(24.+7.*I)+w*2.,y*.3-t*10.+I*3.));
      float s=.62*s1+.38*s2;float cap=1.-smoothstep(-.4,1.2,y);
      float d=mix(smoothstep(.36,.82,s)*1.25,mix(.5+.5*s,smoothstep(.2,.8,s1),I/3.),cap);
      float body=mix(.10+.9*pow(edge,2.6),mix(.3,.1,I/3.)+.68*pow(edge,1.6),cap);
      float fall=mix(1.,exp(-back*.075)*(1.-smoothstep(20.,33.,y)),1.-cap);
      float win=(1.-smoothstep(On-7.,On,y))*smoothstep(Off-1.,Off+6.,y);
      float soft=1.-smoothstep(mix(.7,.35,I/3.),.97,edge)*mix(.6,1.,min(I,1.));float i=d*body*fall*soft;float heat=i*1.5*mix(1.,.55,I/3.)+.35*cap*(1.-I/3.);
      float amp=mix(.62,.3,I/3.);gl_FragColor=vec4(fire(heat)*i*amp*F*win*gap(vV),1.);}` }));
  o.frustumCulled = false; o.renderOrder = 5 + i; return o;
}

/** Long ribbons that leave the shield's rim and whip back. Built in the vertex shader, always facing the camera. */
function streamers({ THREE, rng }, u, n) {
  const N = 48, p = [], ix = []; for (let i = 0; i <= N; i++) { p.push(i / N, -1, 0, i / N, 1, 0); if (i < N) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const g = new THREE.InstancedBufferGeometry(), r = rng(66), A = []; g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.instanceCount = n;
  for (let i = 0; i < n; i++) A.push((i + r()) / n * 6.2832, r(), r() * 100, 9 + 24 * r() ** 1.4);
  g.setAttribute("a", new THREE.InstancedBufferAttribute(new Float32Array(A), 4));
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float t;attribute vec4 a;varying float vS,vU,vY,vR;varying vec3 vV;varying vec2 vA;
      vec3 at(float x){float s=x*a.w,b=smoothstep(0.,9.,s),z=a.z;float th=a.x+b*(.10*sin(s*.33-t*13.+z)+.05*sin(s*.8-t*24.+z*2.));
        float r=4.72+.5*a.y+(.3+.5*a.y)*(1.-exp(-s))+s*(.02+.06*a.y)+b*(.45*sin(s*.5-t*17.+z*3.)+.2*sin(s*1.1-t*31.+z));
        if(s<.6)r-=.35*(1.-s/.6)*(1.-s/.6);return vec3(r*cos(th),s-.15,r*sin(th));}
      void main(){float x=position.x*position.x*.6+position.x*.4;vec3 q=at(x),q2=at(x+.012);vec4 v=modelViewMatrix*vec4(q,1.),v2=modelViewMatrix*vec4(q2,1.);
        vec3 d=normalize(v2.xyz-v.xyz),nn=normalize(cross(d,normalize(v.xyz)));float w=(.05+.2*a.y*a.y)*(1.+2.6*x)*(1.-smoothstep(.6,1.,x));w=max(w,-v.z*.0012);
        v.xyz+=nn*w*position.y;vS=position.y;vU=x;vY=q.y;vR=a.y;vA=a.zw;vV=v.xyz;gl_Position=projectionMatrix*v;}`,
    fragmentShader: NOISE + FIRE + `uniform float t,F,On,Off;varying float vS,vU,vY,vR;varying vec3 vV;varying vec2 vA;void main(){
      float e=max(1.-vS*vS,0.);float s=n3(vec3(vU*vA.y*.45-t*17.,vS*1.2+vA.x,vA.x));float life=smoothstep(.3,.75,n3(vec3(t*2.6+vA.x,vA.x*3.,1.)));
      float i=e*e*smoothstep(.22,.8,s)*(1.-smoothstep(.45,1.,vU))*life;float win=(1.-smoothstep(On-7.,On,vY))*smoothstep(Off-1.,Off+5.,vY);
      float heat=mix(.05,1.25,e*e)*(1.-vU*.95);gl_FragColor=vec4(fire(heat)*i*(1.05-.55*vR)*F*win*gap(vV),1.);}` }));
  o.frustumCulled = false; o.renderOrder = 12; return o;
}

/** Sparks: short bright dashes torn off the shield. */
function streaks({ THREE, rng }, u, n) {
  const g = new THREE.InstancedBufferGeometry(), r = rng(31), A = [], B = []; g.setAttribute("position", new THREE.Float32BufferAttribute([0, -1, 0, 0, 1, 0, 1, -1, 0, 1, 1, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]); g.instanceCount = n;
  for (let i = 0; i < n; i++) { A.push(r() * 6.2832, r(), r(), r()); B.push(r()); }
  g.setAttribute("a", new THREE.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute("b", new THREE.InstancedBufferAttribute(new Float32Array(B), 1));
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float t;attribute vec4 a;attribute float b;varying float vS,vU,vY,vB;varying vec3 vV;
      vec3 at(float s){float r=4.8+.4*a.y+s*(.02+.16*a.y*a.y)+.25*sin(s*.6+a.z*40.);float th=a.x+.012*s*(a.w-.5);return vec3(r*cos(th),s-.2,r*sin(th));}
      void main(){float f=fract(a.z+t*(.7+.9*b)),s=36.*f*(.65+.35*f);float L=.25+1.5*b*(.3+f);vec4 v=modelViewMatrix*vec4(at(s),1.),v2=modelViewMatrix*vec4(at(s+L),1.);
        vec3 d=normalize(v2.xyz-v.xyz);vec4 q=mix(v,v2,position.x);vec3 nn=normalize(cross(d,normalize(q.xyz)));q.xyz+=nn*position.y*max(.018+.03*a.w*a.w,-q.z*.0011);
        vS=position.y;vU=position.x;vY=s;vB=(.4+.6*a.w)*(1.-f)*smoothstep(0.,.03,f);vV=q.xyz;gl_Position=projectionMatrix*q;}`,
    fragmentShader: FIRE + `uniform float F,On,Off;varying float vS,vU,vY,vB;varying vec3 vV;void main(){float e=max(1.-vS*vS,0.)*max(vU,0.);float win=(1.-smoothstep(On-7.,On,vY))*smoothstep(Off-1.,Off+5.,vY);
      gl_FragColor=vec4(vec3(1.,.62,.28)*e*vB*2.6*F*win*gap(vV),1.);}` }));
  o.frustumCulled = false; o.renderOrder = 13; return o;
}

/** Smooth keyed track: rows of [time, ...values]. Tangents are limited so it never overshoots. */
function track(rows) {
  const n = rows.length, w = rows[0].length - 1, m = rows.map((r, i) => Array.from({ length: w }, (_, j) => {
    if (!i || i === n - 1) return 0; const a = (r[j + 1] - rows[i - 1][j + 1]) / (r[0] - rows[i - 1][0]), b = (rows[i + 1][j + 1] - r[j + 1]) / (rows[i + 1][0] - r[0]); return a * b <= 0 ? 0 : 2 * a * b / (a + b);
  }));
  return (t, out) => {
    let i = 0; while (i < n - 2 && t > rows[i + 1][0]) i++; const a = rows[i], b = rows[i + 1], d = b[0] - a[0], u = Math.min(1, Math.max(0, (t - a[0]) / d)), v = u * u, x = v * u;
    for (let j = 0; j < w; j++) out[j] = (2 * x - 3 * v + 1) * a[j + 1] + (x - 2 * v + u) * d * m[i][j] + (3 * v - 2 * x) * b[j + 1] + (x - v) * d * m[i + 1][j];
  };
}
