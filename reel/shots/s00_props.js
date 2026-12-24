// Line-up of every shared prop, for checking the look. Not in the reel.
export function create(k) {
  const { THREE } = k, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 20000); scene.add(k.stars());
  const { dir } = k.sun(scene), g = k.moonGround(); scene.add(g);
  const put = (o, x, y, z) => { o.position.set(x, y, z); scene.add(o); return o; };
  const T = put(k.tank(), -1.5, 1.6, 6), P = put(k.plant(), -13, 0, -4); put(k.cargoPod(), 1.2, 1.3, 6); put(k.lander(), 13, 0, -6).userData.engine(0.6);
  const pan = put(k.panel(), -4, 0, -9), tg = put(k.tug(), 0, 9, -10), tt = put(k.tetherTip(), -1.5, 4.1, 6), sh = put(k.shuttle(), 13, 9.5, -14); sh.userData.heat(0.7);
  const E = k.earth(160, dir); E.position.set(-420, 330, -1300); const N = k.moon(130, dir); N.position.set(480, 330, -1300); scene.add(E, N, k.flowLine([[-30, 6, -20], [0, 20, -30], [30, 6, -20]], k.PAL.oxygen, 0.12));
  return { scene, camera, update(t, p) { camera.position.set(k.lerp(-9, 9, p), 5, 24); camera.lookAt(0, 5.5, -4); T.userData.fill(p); P.userData.run(t); P.userData.glow(1); pan.userData.open(p); tg.userData.fold(p); tg.userData.thrust(1 - p); tt.userData.grip(p); } };
}
