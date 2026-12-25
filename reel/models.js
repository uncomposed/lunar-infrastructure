// Real spacecraft parts, cut from NASA's own 3D models (models/make_models.mjs says how). hardware.js builds the film's machines from them.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import shapes from "./models/parts.glb.gz";
import ALM_aux_color from "./models/ALM_aux.color.webp";
import ALM_aux_normal from "./models/ALM_aux.normal.webp";
import ALM_aux_orm from "./models/ALM_aux.orm.webp";
import ALM_main_color from "./models/ALM_main.color.webp";
import ALM_main_normal from "./models/ALM_main.normal.webp";
import ALM_main_orm from "./models/ALM_main.orm.webp";
import DSXR_color from "./models/DSXR.color.webp";
import DSXR_normal from "./models/DSXR.normal.webp";
import DSXR_orm from "./models/DSXR.orm.webp";
import ERMXL_aux_color from "./models/ERMXL_aux.color.webp";
import ERMXL_aux_normal from "./models/ERMXL_aux.normal.webp";
import ERMXL_aux_orm from "./models/ERMXL_aux.orm.webp";
import ERMXL_main_color from "./models/ERMXL_main.color.webp";
import ERMXL_main_normal from "./models/ERMXL_main.normal.webp";
import ERMXL_main_orm from "./models/ERMXL_main.orm.webp";
import HALO_aux_color from "./models/HALO_aux.color.webp";
import HALO_aux_normal from "./models/HALO_aux.normal.webp";
import HALO_aux_orm from "./models/HALO_aux.orm.webp";
import HALO_main_color from "./models/HALO_main.color.webp";
import HALO_main_normal from "./models/HALO_main.normal.webp";
import HALO_main_orm from "./models/HALO_main.orm.webp";
import MMSEV_color from "./models/MMSEV.color.webp";
import MMSEV_normal from "./models/MMSEV.normal.webp";
import NDS_ports_color from "./models/NDS_ports.color.webp";
import NDS_ports_normal from "./models/NDS_ports.normal.webp";
import NDS_ports_orm from "./models/NDS_ports.orm.webp";
import PPE_aux_color from "./models/PPE_aux.color.webp";
import PPE_aux_normal from "./models/PPE_aux.normal.webp";
import PPE_aux_orm from "./models/PPE_aux.orm.webp";
import PPE_main_color from "./models/PPE_main.color.webp";
import PPE_main_normal from "./models/PPE_main.normal.webp";
import PPE_main_orm from "./models/PPE_main.orm.webp";
const PICTURES = {
  ALM_aux: { color: ALM_aux_color, normal: ALM_aux_normal, orm: ALM_aux_orm },
  ALM_main: { color: ALM_main_color, normal: ALM_main_normal, orm: ALM_main_orm },
  DSXR: { color: DSXR_color, normal: DSXR_normal, orm: DSXR_orm },
  ERMXL_aux: { color: ERMXL_aux_color, normal: ERMXL_aux_normal, orm: ERMXL_aux_orm },
  ERMXL_main: { color: ERMXL_main_color, normal: ERMXL_main_normal, orm: ERMXL_main_orm },
  HALO_aux: { color: HALO_aux_color, normal: HALO_aux_normal, orm: HALO_aux_orm },
  HALO_main: { color: HALO_main_color, normal: HALO_main_normal, orm: HALO_main_orm },
  MMSEV: { color: MMSEV_color, normal: MMSEV_normal },
  NDS_ports: { color: NDS_ports_color, normal: NDS_ports_normal, orm: NDS_ports_orm },
  PPE_aux: { color: PPE_aux_color, normal: PPE_aux_normal, orm: PPE_aux_orm },
  PPE_main: { color: PPE_main_color, normal: PPE_main_normal, orm: PPE_main_orm },
};
/** Stops metal from sparkling. Bumps too fine to draw become roughness, so a glint spreads out instead of jumping between pixels,
 *  and no glint is bright enough to set off the glow by itself. */
export function calm(m) {
  m.onBeforeCompile = (s) => {
    const soft = (chunk, map, uv) => THREE.ShaderChunk[chunk].replace(new RegExp(`texture2D\\( ${map}, ${uv} \\)`), `texture2D( ${map}, ${uv}, 1.6 )`);
    s.fragmentShader = s.fragmentShader.replace("#include <roughnessmap_fragment>", soft("roughnessmap_fragment", "roughnessMap", "vRoughnessMapUv")).replace("#include <metalnessmap_fragment>", soft("metalnessmap_fragment", "metalnessMap", "vMetalnessMapUv"))
      .replace("#include <normal_fragment_maps>", `${soft("normal_fragment_maps", "normalMap", "vNormalMapUv")}
      {float cv=0.;
      #ifdef USE_NORMALMAP_TANGENTSPACE
      float cl=clamp(length(texture2D(normalMap,vNormalMapUv,1.6).xyz*2.-1.),.5,1.);cv=2.*(1.-cl)/cl;
      #endif
      float cr=max(roughnessFactor,.42);cr*=cr;roughnessFactor=sqrt(sqrt(clamp(cr*cr+min(cv,.5),0.,1.)));}`)
      .replace("#include <opaque_fragment>", "outgoingLight*=min(1.,1.6/max(1e-4,max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b))));\n#include <opaque_fragment>");
  };
  return m;
}
const PARTS = {}, SKINS = {};
/** The file packs numbers as small integers, which would clip when scaled up. Back to plain floats. */
function plain(geo) {
  const g = new THREE.BufferGeometry(); g.setIndex(geo.index);
  for (const [name, a] of Object.entries(geo.attributes)) { const n = a.itemSize, d = new Float32Array(a.count * n); for (let i = 0; i < a.count; i++) for (let k = 0; k < n; k++) d[i * n + k] = a.getComponent(i, k); g.setAttribute(name, new THREE.BufferAttribute(d, n)); }
  return g;
}
export async function loadModels(sky) {
  const load = new THREE.TextureLoader(), bytes = await new Response(new Blob([shapes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), made = {};
  await Promise.all(Object.entries(PICTURES).flatMap(([id, set]) => Object.entries(set).map(async ([kind, url]) => { const t = await load.loadAsync(url); t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (kind === "color") t.colorSpace = THREE.SRGBColorSpace; (made[id] ??= {})[kind] = t; })));
  for (const [id, { color, normal, orm }] of Object.entries(made)) SKINS[id] = { color: 0xc2c2c2, map: color, normalMap: normal, normalScale: new THREE.Vector2(0.55, 0.55), roughnessMap: orm, metalnessMap: orm, aoMap: orm, roughness: orm ? 1 : 0.5, metalness: orm ? 1 : 0.1, alphaTest: 0.5, envMap: sky(), envMapIntensity: 0.8 };
  SKINS.paint = { vertexColors: true, roughness: 0.42, metalness: 0.45, envMap: sky(), envMapIntensity: 0.8 }; SKINS.Default = { color: 0xb8bcc2, roughness: 0.5, metalness: 0.7, envMap: sky(), envMapIntensity: 0.8 };
  const { scene } = await new Promise((ok, no) => new GLTFLoader().parse(bytes, "", ok, no));
  for (const node of scene.children) { const list = []; node.updateMatrix(); node.traverse((o) => { if (!o.isMesh) return; o.updateWorldMatrix(true, false); list.push({ geo: plain(o.geometry).applyMatrix4(o.matrixWorld), id: o.material.name.replace(/\W/g, "_") }); }); PARTS[node.name] = list; }
}
/** A real part as a group of meshes, in its own axes and metres. look changes the material, e.g. { color }. */
export function part(name, look = {}) {
  const g = new THREE.Group();
  for (const { geo, id } of PARTS[name]) { const m = new THREE.Mesh(geo, calm(new THREE.MeshStandardMaterial({ ...SKINS[id], ...look }))); m.castShadow = m.receiveShadow = true; g.add(m); }
  return g;
}
/** The same, turned and placed: m is the part's x, y and z axes in the machine's frame, then the scale and the point that lands on (0, 0, 0). */
export function fit(name, [x, y, z], scale, centre = [0, 0, 0], look) {
  const g = part(name, look), s = [scale].flat(), B = new THREE.Matrix4().makeBasis(new THREE.Vector3(...x), new THREE.Vector3(...y), new THREE.Vector3(...z)).scale(new THREE.Vector3(s[0], s[1] ?? s[0], s[2] ?? s[0])).multiply(new THREE.Matrix4().makeTranslation(...centre.map((v) => -v)));
  const o = new THREE.Group(); B.decompose(g.position, g.quaternion, g.scale); o.add(g); return o;
}
