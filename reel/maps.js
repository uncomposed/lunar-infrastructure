// Real Moon and Earth, from NASA maps (maps/make_maps.py says how they were made). Latitude and longitude in degrees.
import * as THREE from "three";
import moonUrl from "./maps/moon.webp";
import slopesUrl from "./maps/moon_slopes.webp";
import earthUrl from "./maps/earth.webp";
import cloudsUrl from "./maps/clouds.webp";
import nightUrl from "./maps/night.webp";

export const MAPS = {};
export async function loadMaps() {
  const load = new THREE.TextureLoader(), get = async (name, url, colour) => { const t = await load.loadAsync(url); t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; MAPS[name] = { value: t }; };
  await Promise.all([get("moon", moonUrl, true), get("slopes", slopesUrl), get("earth", earthUrl, true), get("clouds", cloudsUrl), get("night", nightUrl)]);
}
/** East, up and north at a place, in the globe's own axes (y is the north pole, longitude 0 is +x). */
export function place(lat, lon) {
  const a = lat * Math.PI / 180, o = lon * Math.PI / 180, up = new THREE.Vector3(Math.cos(a) * Math.cos(o), Math.sin(a), -Math.cos(a) * Math.sin(o)), east = new THREE.Vector3(-Math.sin(o), 0, -Math.cos(o));
  return { up, east, north: new THREE.Vector3().crossVectors(up, east) };
}
/** Shader helpers. geo(d) reads a map in direction d. The gradients are mended where longitude wraps, so no seam shows. */
export const GEO = `
vec2 geoUV(vec3 d){return vec2(atan(-d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5);}
vec4 geo(sampler2D m,vec3 d){vec2 u=geoUV(d),a=dFdx(u),b=dFdy(u);a.x-=floor(a.x+.5);b.x-=floor(b.x+.5);return textureGrad(m,u,a,b);}
// Slope toward east and north. Both live in one image, east in the upper half.
float unslope(float v){v=v*2.-1.;return sign(v)*v*v*.5;}
vec2 geoSlope(sampler2D m,vec3 d){vec2 u=geoUV(d),a=dFdx(u),b=dFdy(u);a.x-=floor(a.x+.5);b.x-=floor(b.x+.5);a.y*=.5;b.y*=.5;u.y=clamp(u.y,.002,.998)*.5;
  return vec2(unslope(textureGrad(m,u+vec2(0.,.5),a,b).r),unslope(textureGrad(m,u,a,b).r));}
`;
const V = `varying vec3 vN,vP,vW,vA;void main(){vN=normalize(mat3(modelMatrix)*normal);vA=normalize(mat3(modelMatrix)*vec3(0.,1.,0.));vP=normalize(position);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
const OUT = `
#include <tonemapping_fragment>
#include <colorspace_fragment>
`;
/** Turns a globe so that a place faces the given direction with north up on screen. */
const facing = (o) => (toViewer, lat, lon, north = new THREE.Vector3(0, 1, 0)) => {
  const p = place(lat, lon), z = toViewer.clone().normalize(), x = new THREE.Vector3().crossVectors(north, z).normalize(), y = new THREE.Vector3().crossVectors(z, x);
  const to = new THREE.Matrix4().makeBasis(x, y, z), from = new THREE.Matrix4().makeBasis(p.east, p.north, p.up); o.quaternion.setFromRotationMatrix(to.multiply(from.transpose())); return o;
};
/** Earth: NASA's Blue Marble, clouds and city lights, with an air rim. userData.expose sets daylight, userData.drift moves the clouds. */
export function earth(radius = 100, sunDir = new THREE.Vector3(-0.8, 0.35, 0.45)) {
  const u = { S: { value: sunDir.clone().normalize() }, D: { value: 0 }, EXPO: { value: 1 }, FLOOR: { value: 0 }, mE: MAPS.earth, mC: MAPS.clouds, mN: MAPS.night };
  const ball = new THREE.Mesh(new THREE.SphereGeometry(radius, 128, 96), new THREE.ShaderMaterial({ uniforms: u, vertexShader: V, fragmentShader: GEO + `
    uniform vec3 S;uniform float D,EXPO,FLOOR;uniform sampler2D mE,mC,mN;varying vec3 vN,vP,vW,vA;
    vec3 turn(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x+s*p.z,p.y,c*p.z-s*p.x);}
    void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW),P=normalize(vP);float sun=dot(N,S),day=smoothstep(-.1,.3,sun)*(.35+.65*max(sun,0.)),mu=max(dot(N,V),0.);
      vec3 g=geo(mE,P).rgb;float sea=smoothstep(.004,.03,g.b-g.r);vec3 c=mix(g*1.7,g*.75+vec3(.002,.012,.03),sea);
      c+=sea*pow(max(dot(reflect(-S,N),V),0.),60.)*vec3(.5,.45,.36)*.5;
      vec3 q=turn(P,D*.35),e=normalize(cross(vA,N));float cl=max(geo(mC,q).r,.8*geo(mC,turn(vec3(q.x,-q.y,q.z),2.1)).r),sh=geo(mC,turn(normalize(P+.006*(S-N*sun)),D*.35)).r;c*=1.-.45*sh*(1.-cl);c=mix(c,vec3(.9,.93,.96),smoothstep(.02,.62,cl)*.95);c=mix(c,vec3(.2,.36,.6),.16);
      vec3 dusk=mix(vec3(1.,.55,.32),vec3(1.),smoothstep(.0,.35,sun));c*=day*dusk*2.1*EXPO;
      c+=vec3(1.,.66,.3)*pow(geo(mN,P).r,1.4)*2.2*(1.-.8*cl)*(1.-smoothstep(-.12,.06,sun))+vec3(.004,.008,.018)*FLOOR*(1.-day);
      float rim=pow(1.-mu,2.6);c=mix(c,vec3(.42,.66,1.)*day*EXPO*1.5,clamp(.04+rim*.8,0.,.85)*smoothstep(-.2,.1,sun));gl_FragColor=vec4(c,1.);${OUT}}` }));
  const air = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.012, 96, 64), new THREE.ShaderMaterial({ uniforms: u, vertexShader: V, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    fragmentShader: `uniform vec3 S;uniform float EXPO;varying vec3 vN,vP,vW,vA;void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW);float r=pow(clamp(-dot(N,V)*4.2,0.,1.),2.4),d=smoothstep(-.2,.45,dot(N,S));gl_FragColor=vec4(vec3(.25,.5,1.)*r*d*.5*EXPO,1.);${OUT}}` }));
  const o = new THREE.Group(); o.add(ball, air); o.userData = { uniforms: u, set drift(x) { u.D.value = x; }, set expose(x) { u.EXPO.value = x; }, face: facing(o) }; return o;
}
/** The Moon from space: NASA's LRO colour and relief. relief exaggerates the slopes a little so they read on screen. */
export function moon(radius = 100, sunDir = new THREE.Vector3(-0.8, 0.35, 0.45), { relief = 1.8, expose = 1 } = {}) {
  const o = new THREE.Mesh(new THREE.SphereGeometry(radius, 160, 120), new THREE.ShaderMaterial({ uniforms: { S: { value: sunDir.clone().normalize() }, K: { value: relief }, X: { value: expose }, mM: MAPS.moon, mS: MAPS.slopes }, vertexShader: V, fragmentShader: GEO + `
    uniform vec3 S;uniform float K,X;uniform sampler2D mM,mS;varying vec3 vN,vP,vW,vA;
    void main(){vec3 N=normalize(vN),P=normalize(vP),E=normalize(cross(vA,N)),U=cross(N,E);vec2 s=geoSlope(mS,P)*K;vec3 n=normalize(N-E*s.x-U*s.y),c=geo(mM,P).rgb;
      c=pow(c,vec3(1.8))*vec3(.50,.465,.44);gl_FragColor=vec4(c*(max(dot(n,S),0.)*smoothstep(-.06,.1,dot(N,S))*1.9+.0015)*X,1.);${OUT}}` }));
  o.userData.face = facing(o); return o;
}
/** Lays the real Moon over a shot's ground beyond the first kilometre or so, on a Moon of radius R. The base sits at lat, lon;
 * the shot's -z is west there and +x is north. Nearby craters stay invented, since no map here is that sharp. */
export function realGround(m, R, lat = 14, lon = 47, { relief = 1.7 } = {}) {
  const p = place(lat, lon), M = new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().makeBasis(p.north, p.up, p.east)), was = m.onBeforeCompile;
  m.customProgramCacheKey = () => was.toString() + R + relief; // without this, shots with different grounds would share one shader
  m.onBeforeCompile = (s, r) => {
    was.call(m, s, r); Object.assign(s.uniforms, { realM: { value: M }, mM: MAPS.moon, mS: MAPS.slopes });
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vReal;").replace("#include <begin_vertex>", `#include <begin_vertex>\nvReal=position+vec3(0.,${R.toFixed(1)},0.);`);
    let f = s.fragmentShader; const swap = (a, b) => { const n = f.replace(a, b); if (n === f) throw new Error("realGround: the ground shader has no " + a); f = n; };
    swap("#include <common>", "#include <common>\nvarying vec3 vReal;uniform mat3 realM;uniform sampler2D mM,mS;vec3 realG,realTint;" + GEO);
    swap("if(L>90000.)break;", "if(L>4200.)break;"); swap("float w=i==0?1.-f:(i==5?f:1.);", "float w=(i==0?1.-f:(i==5?f:1.))*(1.-smoothstep(900.,4000.,L));");
    swap("float mare=", `vec3 rd=normalize(vReal),mo=realM*rd,mc=pow(geo(mM,mo).rgb,vec3(1.7))*1.25;float rl=dot(mc,vec3(.33,.4,.27));realTint=mix(vec3(1.,.98,.95),mc/max(rl,.01),.8);
        float away=smoothstep(600.,7000.,length(vQ));vec2 rs=geoSlope(mS,mo)*${relief.toFixed(2)}*away;vec3 re=normalize(cross(vec3(0.,1.,0.),mo)),rn=cross(mo,re);realG=(re*rs.x+rn*rs.y)*realM;
        float mare=`);
    swap(/mix\(\.36,\.\d+,mare\*smoothstep\([^)]*\)\)\)/, "mix(.3,rl*1.15,.35+.65*away)"); swap("vec3(1.,.98,.95)*max(al", "vec3(.66,.615,.585)*mix(1.,.72,away)*realTint*max(al");
    swap("normal=normalize(normal-(viewMatrix*vec4(", "normal=normalize(normal-(viewMatrix*vec4(realG,0.)).xyz);normal=normalize(normal-(viewMatrix*vec4(");
    s.fragmentShader = f;
  };
  return m;
}
