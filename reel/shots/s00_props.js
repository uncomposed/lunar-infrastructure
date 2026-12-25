// Line-up of every shared prop, for checking the look. Not in the reel.
export function create(k) {
  const { THREE } = k, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 16 / 9, 0.1, 20000); scene.add(k.stars());
  k.sun(scene, undefined, { reach: 16, fill: 0.07 }).light.shadow.mapSize.set(4096, 4096); const g = k.moonGround(); scene.add(g);
  const side = k.digger(); side.rotation.y = Math.PI / 2;
  const all = [[k.lander(), 0, 17, 3.6], [k.lander(), 0, 9, 4.6], [k.tetherHub(), 8, 32, 8], [k.digger(), 0, 6, 0.8], [side, 0, 6, 0.8], [k.plant(), 0, 24, 3]].map(([o, y, d, at]) => { o.position.y = y; scene.add(o); return { o, d, at }; });
  all[0].o.userData.engine(0); 
  return { scene, camera, bloom: 0.36, update(t, p) { const n = Math.min(all.length - 1, Math.floor(p * all.length + 0.001)), c = all[n]; all.forEach((a, i) => { a.o.visible = i === n; }); camera.position.set(-0.45 * c.d, c.at + 0.28 * c.d, 0.85 * c.d); camera.lookAt(0, c.at, 0); } };
}
