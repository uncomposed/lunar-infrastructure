import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import * as kit from "./kit.js";
import { SHOTS, LENGTH, counterAt, shotAt } from "./timeline.js";
import { schedule } from "./sound.js";
import { MODULES } from "virtual:shots";

const q = new URLSearchParams(location.search), $ = (id) => document.getElementById(id), stage = $("stage");
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: q.has("still") });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; stage.prepend(renderer.domElement);
const target = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, samples: 4 }), composer = new EffectComposer(renderer, target), pass = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera()), bloom = new UnrealBloomPass(new THREE.Vector2(2, 2), 0.55, 0.5, 0.9);
composer.addPass(pass); composer.addPass(bloom); composer.addPass(new OutputPass());
// ?use=s04_x swaps in another version of a shot.
const swap = q.get("use"), made = new Map();
function shot(id) {
  if (!made.has(id)) {
    const m = MODULES[swap?.startsWith(id) ? swap.split("=").at(-1) : id]; let s;
    if (m) s = m.create(kit); else { const scene = new THREE.Scene(); scene.add(kit.stars()); s = { scene, camera: new THREE.PerspectiveCamera(50, 16 / 9, 0.1, 9000), update() {} }; }
    s.scene.background ??= new THREE.Color(kit.PAL.space); made.set(id, s);
  }
  return made.get(id);
}
let quality = 1, slow = 0;
function size() {
  const w = innerWidth, h = innerHeight, k = Math.min(w, h * 16 / 9); stage.style.width = k + "px"; stage.style.height = k * 9 / 16 + "px"; stage.style.setProperty("--u", k / 100 + "px");
  const r = Math.min(devicePixelRatio, k < 700 ? 2 : 1.5) * quality; renderer.setPixelRatio(r); renderer.setSize(k, k * 9 / 16); composer.setPixelRatio(r); composer.setSize(k, k * 9 / 16);
}
export function frame(t) {
  t = Math.min(Math.max(t, 0), LENGTH - 1e-4); const d = shotAt(t), s = shot(d.id), local = t - d.start, len = d.end - d.start;
  s.camera.aspect = 16 / 9; s.update(local * (d.plays ?? len) / len, local / len); s.camera.updateProjectionMatrix();
  pass.scene = s.scene; pass.camera = s.camera; bloom.strength = s.bloom ?? 0.55; renderer.info.reset(); composer.render();
  const lines = Array.isArray(d.say) ? d.say : [[d.sayAt ?? 0.5, len, d.say]], [at, until, words] = lines.find((x) => local < x[1]) ?? lines.at(-1);
  $("say").textContent = words; $("say").style.opacity = words ? Math.min(kit.smooth(at, at + 0.4, local), 1 - kit.smooth(until - 0.35, until, local)) : 0;
  $("year").textContent = d.year ? "Year " + Math.floor(Math.min(d.year[1], kit.lerp(d.year[0], d.year[1] + (d.year[1] > d.year[0]), local / len)) + 1e-6) : "Later"; $("ratio").textContent = counterAt(t).toFixed(1); $("r").style.opacity = d.year ? 1 : Math.max(0, 1 - (t - SHOTS.find((x) => !x.year).start) / 0.4); $("bar").value = t;
  $("fade").style.opacity = Math.max(1 - kit.smooth(0, 0.6, t), kit.smooth(LENGTH - 0.7, LENGTH, t));
}
addEventListener("resize", () => { size(); frame(document.body.classList.contains("poster") ? 59.2 : now); if (document.body.classList.contains("poster")) $("fade").style.opacity = 0; }); size();
let now = +(q.get("t") ?? 0), playing = false, last = 0;
renderer.info.autoReset = false;
window.reel = { seek(t) { now = t; frame(t); }, info: () => ({ ...renderer.info.render }) };
let audio, hush, muted = false;
function sound(on) {
  hush?.(); hush = null; if (!on || muted) return;
  if (!audio) { const c = new AudioContext(), g = c.createGain(), k = c.createDynamicsCompressor(); g.gain.value = 0.8; g.connect(k).connect(c.destination); audio = { c, g }; }
  audio.c.resume(); hush = schedule(audio.c, audio.g, now);
}
$("mute").onclick = () => { muted = !muted; $("mute").textContent = muted ? "Sound off" : "Sound on"; $("mute").setAttribute("aria-pressed", String(!muted)); sound(playing); };
const play = (on) => { document.body.classList.remove("poster"); if (on && now >= LENGTH) now = 0; sound(on); playing = on; $("play").textContent = on ? "Pause" : now >= LENGTH ? "Replay" : "Play"; document.body.classList.toggle("playing", on); if (on) { last = performance.now(); requestAnimationFrame(tick); } };
function tick(ms) { if (!playing) return; const gap = ms - last; now += Math.min(1, Math.max(0, gap / 1000)); last = ms; /* real time, to keep step with the sound */
  slow = slow * 0.92 + gap * 0.08; if (slow > 30 && quality > 0.5) { quality *= 0.8; slow = 0; size(); } /* drop resolution, not frames */ if (now >= LENGTH) { now = LENGTH; frame(now); play(false); return; } frame(now); requestAnimationFrame(tick); }
$("play").onclick = $("go").onclick = () => play(!playing); $("bar").oninput = (e) => { play(false); now = +e.target.value; frame(now); play(false); };
addEventListener("keydown", (e) => { if (e.code === "Space" && e.target.tagName !== "BUTTON" && !$("facts").open && document.body.classList.contains("loaded")) { e.preventDefault(); play(!playing); } });
$("why").onclick = () => { play(false); $("facts").showModal(); };
async function load() {
  // Draw every shot a few times first, behind the cover, so nothing has to be built mid-film.
  const go = $("go"), jobs = SHOTS.flatMap((s) => [0.1, 0.45, 0.85].map((k) => s.start + k * (s.end - s.start)));
  for (const [i, t] of jobs.entries()) { go.textContent = `Loading ${Math.round(i / jobs.length * 100)}%`; await new Promise((r) => setTimeout(r)); frame(t); }
  frame(59.2); $("fade").style.opacity = 0; $("bar").value = 0; document.body.classList.add("loaded"); go.disabled = false; go.textContent = "Play, 60 seconds";
}
if (q.has("still")) { document.body.classList.add("still"); document.body.classList.remove("poster"); frame(now); document.body.dataset.ready = "1"; }
else load().then(() => { document.body.dataset.ready = "1"; }, (e) => { $("go").textContent = "This device can't draw the film"; console.error(e); });
