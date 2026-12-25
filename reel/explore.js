// The film as something to explore. Pause anywhere: the things in view get labels, a click explains one,
// "Follow" plays its story, and "Take it away" shows what the plan loses without it. Words are in cards.js.
import WHATIF from "./whatif.json" with { type: "json" };
import { STOPS, CARDS, HELD } from "./cards.js";
import { SHOTS, LENGTH, shotAt } from "./timeline.js";
import { LOADS, STAY, holder } from "./ledger.js";

const PIECES = [["p", "Oxygen plant"], ["t", "Tether"], ["s", "Shuttle"], ["g", "Electric tugs"]];
const BLUE = "#4db8ff", ORANGE = "#ff9a3d", GOLD = "#ffd27a", GREY = "#d5dae0";
const HUE = { tank: BLUE, hose: BLUE, refill: BLUE, wayback: BLUE, pod: ORANGE, wayout: ORANGE, panel: GOLD, light: GOLD, field: GOLD, driver: GOLD, town: GOLD };
// Where to point on each model, in its own space, and how big it is there.
const SPOT = { lander: [0, 4, 0, 4], plant: [0, 3, 0, 6], belt: [-7.3, 3.4, 0, 3.5], panel: [0, 2.6, 0, 3.4], tank: [0, 0, 0, 1.6], pod: [0, 0, 0, 1.4], claw: [0, 1, 0, 1.7], tug: [0, 1, 0, 3], shuttle: [2.6, 0.8, 2.6, 5.5], hub: [0, 0, 0, 5], rover: [0, 1.6, 0, 2.4], digger: [0, 0.8, 0, 1.6], shelter: [0, 2, 0, 3.5] };
const MAX = 6;

const CSS = `
#pins{position:absolute;inset:0;pointer-events:none;overflow:hidden}#pins svg{position:absolute;inset:0;width:100%;height:100%}#pins line{stroke:#fff;stroke-opacity:.55;stroke-width:1.2}
.pin{position:absolute;pointer-events:auto;white-space:nowrap;min-width:0;padding:5px 12px 5px 9px;font-size:max(13px,min(16px,calc(var(--u)*1.45)));line-height:1.25;color:#f2f4f7;background:#0d1015d9;border:1px solid #ffffff3d;border-radius:99px;display:flex;align-items:center;gap:7px}.pin:hover,.pin[aria-pressed=true]{background:#f2f4f7;color:#000}
.pin i,#things i{flex:none;width:9px;height:9px;border-radius:9px;background:var(--c)}.dot{position:absolute;width:11px;height:11px;margin:-5.5px;border-radius:11px;background:var(--c);border:2px solid #000;box-shadow:0 0 0 1px #fff9}
.box{background:#0d1015eb;border:1px solid #ffffff24;border-radius:14px;padding:14px 16px;font-size:15px;font-weight:450;line-height:1.45}.box h2{margin:0 0 4px;font-size:19px;line-height:1.2;font-weight:650}.box p{margin:0 0 8px}.box p:last-child{margin-bottom:0}
#scene{position:absolute;left:calc(var(--u)*2);bottom:calc(var(--u)*2 + 52px);width:min(380px,36%)}#scene.right{left:auto;right:calc(var(--u)*2)}#card{position:absolute;right:calc(var(--u)*2);top:calc(var(--u)*6 + 88px);width:min(350px,40%);max-height:calc(100% - var(--u)*7 - 148px);overflow:auto}#card.left{right:auto;left:calc(var(--u)*2)}
#card header{display:flex;justify-content:space-between;gap:12px;align-items:start}#shut{min-width:0;padding:2px 10px;background:#2b3037;color:#f2f4f7;font-size:14px}#card .now{color:var(--c);font-weight:600}
dl{margin:10px 0;display:grid;gap:7px;font-size:14px;line-height:1.4}dt{float:left;margin-right:7px;font-weight:650;color:#aeb6c0}dd{margin:0}
#story{list-style:none;margin:10px 0 4px;padding:0}#story button{all:unset;cursor:pointer;display:block;width:100%;box-sizing:border-box;padding:5px 8px 5px 22px;position:relative;font-size:14px;border-radius:7px}#story button:hover{background:#ffffff17}#story button:focus-visible{outline:3px solid #4db8ff}#story button::before{content:"";position:absolute;left:7px;top:11px;width:7px;height:7px;border-radius:9px;background:#59616b}#story li:not(:last-child) button::after{content:"";position:absolute;left:10px;top:20px;bottom:-9px;width:1px;background:#59616b}#story .here{font-weight:650}#story .here::before{background:var(--c)!important}
.acts{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.acts button{padding:7px 14px;min-width:0;font-size:14px}.dim{background:#2b3037!important;color:#f2f4f7!important}
#things{display:none}#line{position:relative;flex:1;display:flex;align-items:center;min-width:80px}#line input{width:100%;margin:0}#line span{position:absolute;top:50%;width:3px;height:8px;margin:-4px 0 0 -1.5px;background:#fff;opacity:.6;pointer-events:none;border-radius:2px}
.paused #say,.poster #pins,.poster #panel,.playing #scene,.playing #card,.still #panel{display:none}.paused canvas{cursor:grab;touch-action:none}.playing canvas{cursor:pointer}.poster #pins{display:none}
#ctl{gap:10px}#ctl #prev,#ctl #next{min-width:0;padding:8px 14px}#ctl #prev,#ctl #whatif{background:#2b3037;color:#f2f4f7}
#lose fieldset{border:0;padding:0;margin:14px 0;display:grid;grid-template-columns:1fr 1fr;gap:8px}#lose legend{padding:0;margin-bottom:6px;font-weight:650}#lose label{display:flex;gap:10px;align-items:center;background:#22272e;border-radius:10px;padding:11px 12px;cursor:pointer}#lose input{flex:none;width:20px;height:20px;margin:0}#lose label:has(:focus-visible){outline:3px solid #4db8ff}
#lose{width:min(560px,94vw)}#big{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}#big b{font-size:46px;line-height:1;font-variant-numeric:tabular-nums}#mass{display:flex;gap:4px;margin:12px 0 4px;height:34px}#mass i{flex:none;width:calc(20% - 4px);border-radius:4px;background:#59616b;overflow:hidden;position:relative}#mass i::after{content:"";position:absolute;inset:0;width:calc(var(--f)*100%);background:var(--k)}#mass i{background:#1d2127}.note{color:#aeb6c0;font-size:14px}
#step{background:none;color:#f2f4f7;border:1px solid #fff8;min-height:44px;margin:0;min-width:190px}#coverbtn{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin-bottom:calc(var(--u)*6)}#coverbtn #go{margin:0}
body:not(.loaded) #step{display:none}.narrow #coverbtn{flex-wrap:nowrap;gap:8px}.narrow #coverbtn button{min-width:0;padding:8px 16px;white-space:nowrap;font-size:15px}
.narrow.paused{overflow:auto;display:block;height:auto;min-height:100dvh;padding-bottom:190px}.narrow.paused #stage{margin:0 auto;position:sticky;top:0;z-index:2}.narrow #panel{padding:12px}.narrow #scene,.narrow #card{position:static;width:auto;max-height:none}.narrow #card{margin-bottom:12px}.narrow #things{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.narrow #things button{display:flex;gap:8px;align-items:center;min-height:44px;min-width:0;background:#22272e;color:#f2f4f7;padding:8px 14px}
.narrow .pin{padding:0;width:26px;height:26px;justify-content:center;font-size:13px}.narrow .pin i{display:none}.narrow.paused #ctl{background:#000;padding:10px 12px max(12px,env(safe-area-inset-bottom));left:0;right:0;bottom:0;z-index:3}
@media(max-width:600px){#line{order:-1;flex:1 0 100%}#ctl button,#ctl #prev,#ctl #next{flex:1 1 28%;padding:8px 6px}}
@media(max-height:480px){.box{font-size:13px;padding:10px 12px}.box h2{font-size:15px}#ctl button{padding:5px 10px;font-size:13px}#scene{bottom:46px}#card{top:12px;max-height:calc(100% - 64px)}}`;

export function explore({ kit, $, stage, canvas, shot, frame, play, now, playing, seek }) {
  const { THREE } = kit, el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstChild; }, V = () => new THREE.Vector3();
  document.head.append(el(`<style>${CSS}</style>`));
  const pins = el(`<div id="pins"></div>`), panel = el(`<div id="panel"><div id="card" class="box" hidden></div><div id="scene" class="box"><h2 aria-live="polite"></h2><p></p><div id="things"></div></div></div>`);
  stage.insertBefore(pins, $("cover")); stage.insertBefore(panel, $("ctl"));
  const sceneBox = panel.querySelector("#scene"), cardBox = panel.querySelector("#card");
  // Controls: back and next stops, and marks for the stops on the time line.
  const prev = el(`<button id="prev" aria-label="Previous stop">‹</button>`), next = el(`<button id="next" aria-label="Play to the next stop">Next ›</button>`), wi = el(`<button id="whatif">What if?</button>`), line = el(`<div id="line"></div>`), bar = $("bar");
  $("play").before(prev); $("play").after(next); bar.before(line); line.append(bar); const ticks = el(`<div></div>`); line.append(ticks); $("why").before(wi);
  const cover = el(`<div id="coverbtn"></div>`), step = el(`<button id="step">Step by step</button>`); $("go").before(cover); cover.append($("go"), step);
  document.querySelector("#cover p").textContent = "Pause anywhere, then pick what you see";
  const lose = el(`<dialog id="lose"><h2>What if you never build one?</h2><p>Untick a piece. The model plans all 15 years again without it, with the same launches from Earth.</p><fieldset><legend>Build</legend>${PIECES.map(([k, n]) => `<label><input type="checkbox" value="${k}" checked>${n}</label>`).join("")}</fieldset><div id="big"><b></b><span>tonnes launched<br>for each tonne that lands</span></div><div id="mass" aria-hidden="true">${"<i></i>".repeat(5)}</div><p class="note">Orange is the tonne that lands. Grey is what it takes to get it there.</p><p id="said" aria-live="polite"></p><form method="dialog"><button>Close</button></form></dialog>`); document.body.append(lose);

  let on = false, open = null, follow = null, stopAt = null, shown = [], yaw = 0, pitch = 0, lookAt = 60, narrow = false;
  const stopNow = (t) => STOPS.findLast((s) => t >= s.from - 1e-6) ?? STOPS[0];
  const scene = () => shot(shotAt(Math.min(now(), LENGTH - 1e-3)).id), local = () => { const t = Math.min(now(), LENGTH - 1e-3), d = shotAt(t); return (d.from ?? 0) + (t - d.start) * (d.plays ?? d.end - d.start) / (d.end - d.start); };

  /** Which card a tagged model has right now. A lander's depends on what it is there to do. */
  const cardOf = (o) => { const c = o.userData.card; if (c !== "lander") return c; const m = /^lander-(\d)/.exec(o.userData.is ?? ""), id = shotAt(now()).id; return !m || id === "s02" ? "lander" : +m[1] >= STAY.length ? "refill" : "stay"; };
  /** Everything in view that has a card: { card, at, size, load, x, y (share of the picture), r (share of its height), far }. */
  function inView() {
    const S = scene(), cam = S.camera, out = [], v = V(), w = V(); S.scene.updateMatrixWorld(true); cam.updateMatrixWorld(true); const f = 1 / Math.tan(cam.fov * Math.PI / 360) / 2;
    const push = (card, at, size, load) => { v.copy(at).applyMatrix4(cam.matrixWorldInverse); if (v.z > -cam.near) return; const far = at.distanceTo(cam.position), depth = -v.z; v.applyMatrix4(cam.projectionMatrix); const x = v.x / 2 + 0.5, y = 0.5 - v.y / 2; if (x < 0 || x > 1 || y < 0 || y > 1) return; out.push({ card, at, size, load, x, y, r: size / depth * f, far }); };
    S.scene.traverseVisible((o) => {
      const c = o.userData.card; if (!c || !CARDS[c]) return; o.getWorldScale(w); const s = SPOT[c];
      if (s) push(cardOf(o), o.localToWorld(V().set(s[0], s[1], s[2])), s[3] * w.x, o.userData.load);
      else if (c === "hose") { const p = o.geometry.attributes.position, m = o.localToWorld(V().fromBufferAttribute(p, Math.floor(p.count * 0.45))); push(c, m, 1.2); }
      else { let g = null; o.traverse((q) => { if (!g && q.isMesh) g = q; }); if (!g) return; if (!g.geometry.boundingSphere) g.geometry.computeBoundingSphere(); g.getWorldScale(w); push(c, o.getWorldPosition(V()), g.geometry.boundingSphere.radius * w.x); }
    });
    for (const [c, at, size, load] of S.marks?.(local()) ?? []) push(c, at, size, load);
    return out;
  }
  /** The best few to label: one of each kind, the stop's own list first. */
  function choose(all, want) {
    const best = new Map(), score = (o) => Math.min(o.r, 0.12) * (1 - 0.9 * Math.max(Math.abs(o.x - 0.5), Math.abs(o.y - 0.45)));
    for (const o of all) if (o.x > 0.03 && o.x < 0.97 && o.y > 0.05 && o.y < 0.9 && o.r > 0.004) { const b = best.get(o.card); if (!b || score(o) > score(b)) best.set(o.card, o); }
    return want.map((c) => best.get(c)).filter(Boolean).slice(0, MAX);
  }
  const rect = (e) => { const a = e.getBoundingClientRect(), b = stage.getBoundingClientRect(); return e.hidden || !a.width ? null : [a.left - b.left - 6, a.top - b.top - 6, a.right - b.left + 6, a.bottom - b.top + 6]; };
  function label() {
    pins.replaceChildren(); if (!on && !follow) return; const all = inView(), W = stage.clientWidth, Hh = stage.clientHeight;
    let list; if (follow) list = all.filter((o) => follow.load ? o.load === follow.load : follow.cards.includes(o.card)).sort((a, b) => b.r - a.r).slice(0, 1);
    else { list = choose(all, stopNow(now()).pins); if (open && !list.some((o) => same(o, open))) { const o = all.filter((o) => same(o, open)).sort((a, b) => b.r - a.r)[0]; if (o) list.push(o); } }
    if (on && !narrow && !open) { const under = (right) => list.filter((o) => o.y > 0.55 && (right ? o.x > 0.57 : o.x < 0.43)).length; sceneBox.classList.toggle("right", under(false) > under(true)); }
    shown = list; if (!follow && list[0] && !yaw && !pitch) lookAt = list[0].far;
    const taken = [rect($("l")), rect($("r")), ...(narrow || !on ? [] : [rect(sceneBox), rect(cardBox), rect($("ctl"))])].filter(Boolean), hit = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1], svg = el(`<div><svg></svg></div>`).firstChild; pins.append(svg);
    const dots = list.map((o) => [o.x * W, o.y * Hh]);
    if (!narrow) for (const [x, y] of dots) taken.push([x - 7, y - 7, x + 7, y + 7]);
    list.forEach((o, i) => {
      const [x, y] = dots[i], c = HUE[o.card] ?? GREY, b = el(`<button class="pin" style="--c:${c}" aria-pressed="${!!open && same(o, open)}"><i></i></button>`); b.append(narrow && !follow ? String(i + 1) : CARDS[o.card].name); b.setAttribute("aria-label", CARDS[o.card].name); b.onclick = () => { if (playing()) play(false); show(o); }; pins.append(b);
      const w = b.offsetWidth, h = b.offsetHeight; let spot = null;
      const up = Math.max(26, Math.min(110, o.r * Hh * 0.85)); for (const lift of [up, up + 24, up + 50, 26, 60, 100, 140, 190]) { for (const [u, v] of [[-0.5, -1], [0.1, -1], [-1.1, -1], [-0.5, 1], [0.1, 1], [-1.1, 1]]) { const l = x + u * w, t = v < 0 ? y - lift - h / 2 : y + lift - h / 2, q = [l, t, l + w, t + h]; if (l > 6 && t > 6 && l + w < W - 6 && t + h < Hh - 6 && !taken.some((r) => hit(q, r))) { spot = q; break; } } if (spot) break; }
      if (narrow && !follow) spot ??= [x - w / 2, y - h / 2, x + w / 2, y + h / 2];
      if (!spot) { b.remove(); return; } taken.push([spot[0] - 3, spot[1] - 3, spot[2] + 3, spot[3] + 3]); b.style.left = spot[0] + "px"; b.style.top = spot[1] + "px";
      const ln = document.createElementNS("http://www.w3.org/2000/svg", "line"); for (const [k, v] of [["x1", x], ["y1", y], ["x2", (spot[0] + spot[2]) / 2], ["y2", spot[1] > y ? spot[1] : spot[3]]]) ln.setAttribute(k, v); svg.append(ln);
      const d = el(`<div class="dot" style="--c:${c}"></div>`); d.style.left = x + "px"; d.style.top = y + "px"; pins.append(d);
    });
    const things = sceneBox.querySelector("#things"); things.replaceChildren(...(narrow && on ? list.map((o, i) => { const b = el(`<button style="--c:${HUE[o.card] ?? GREY}"><i></i></button>`); b.append(`${i + 1}  ${CARDS[o.card].name}`); b.onclick = () => show(o); return b; }) : []));
  }
  const same = (o, p) => p.load ? o.load === p.load : o.card === p.card || o.card === p.via;

  /** Its story, as [when to look, words, when it begins, card it shows as]. For the main loads it comes from the record itself (ledger.js). */
  const storyOf = ({ card, load }) => load === "pod-0-0" || (LOADS[load] && !/^pod-\d/.test(load)) ? LOADS[load].stops.map(([t, who], i, a) => { const end = a[i + 1]?.[0] ?? shotAt(t + 0.01).end; return [+(who === "ship-1" ? 3.5 : who === "free" && !i ? end - 0.4 : t + Math.min(who === "free" ? 0.5 : 1, (end - t) * 0.6)).toFixed(2), HELD[who.replace(/-.*/, "")], t, card]; }) : load ? [] : (CARDS[card].story ?? []).map(([t, s, via]) => [t, s, t, via ?? card]);
  function show(o) {
    open = o && { card: o.card, load: o.load, via: o.via }; ticks.replaceChildren(); cardBox.hidden = !o; if (!o) { if (on) label(); marksFor(STOPS.map((s) => s.hold)); return; }
    const c = CARDS[o.card], story = storyOf(open), t = now(), here = story.findLastIndex((s) => t >= s[2] - 0.05); cardBox.style.setProperty("--c", HUE[o.card] ?? GREY); cardBox.replaceChildren();
    const head = el(`<header><h2></h2><button id="shut" aria-label="Close">Close</button></header>`); head.firstChild.textContent = c.name; head.lastChild.onclick = () => { show(null); $("play").focus(); }; cardBox.append(head);
    const para = (s, k = "") => { const p = el(`<p class="${k}"></p>`); p.textContent = s; cardBox.append(p); }; const held = open.load && LOADS[open.load] && holder(open.load, t); if (held) { const h = HELD[held.replace(/-.*/, "")]; para("Right now: " + h[0].toLowerCase() + h.slice(1) + ".", "now"); } para(c.text); if (c.without) para(c.without);
    const acts = el(`<div class="acts"></div>`); if (story.length > 1) { const b = el(`<button>Follow it</button>`); b.onclick = () => chase(story); acts.append(b); } if (c.piece) { const b = el(`<button class="dim">Take it away</button>`); b.onclick = () => without(c.piece); acts.append(b); } if (acts.children.length) cardBox.append(acts);
    if (story.length > 1) { const ul = el(`<ol id="story"></ol>`); story.forEach(([at, s, , via], i) => { const li = el(`<li><button></button></li>`), b = li.firstChild; b.textContent = s; if (i === here) { b.className = "here"; b.setAttribute("aria-current", "step"); } b.onclick = () => { reset(); const o = { ...open, via }; seek(at); show(inView().filter((q) => same(q, o)).sort((a, b) => b.r - a.r).map((q) => ({ ...o, x: q.x }))[0] ?? o); }; ul.append(li); }); cardBox.append(ul); marksFor(story.map((s) => s[0]), HUE[o.card] ?? GREY); } else marksFor(STOPS.map((s) => s.hold));
    const dl = el("<dl></dl>"); for (const [tag, s] of c.basis) { const d = el("<div><dt></dt><dd></dd></div>"); d.firstChild.textContent = tag; d.lastChild.textContent = s; dl.append(d); } cardBox.append(dl);
    cardBox.scrollTop = 0; cardBox.className = "box" + (!narrow && o.x > 0.62 ? " left" : ""); sceneBox.classList.toggle("right", o.x > 0.62); label(); if (narrow) scrollTo({ top: 0 });
  }
  const marksFor = (times, c = "#fff") => ticks.replaceChildren(...times.map((t) => { const s = el("<span></span>"); s.style.left = `calc(8px + (100% - 16px) * ${t / LENGTH})`; s.style.background = c; return s; }));
  function chase(story) { reset(); follow = { ...open, cards: [open.card, ...story.map((s) => s[3])] }; stopAt = Math.min(LENGTH - 1.2, story.at(-1)[0]); seek(Math.max(0, story[0][2])); play(true); }

  function without(k) { for (const i of lose.querySelectorAll("input")) i.checked = i.value !== k; lose.showModal(); tally(true); }
  let at = WHATIF.ptsg.ratio, run = 0;
  function tally(jump) {
    const key = [...lose.querySelectorAll("input:checked")].map((i) => i.value).join(""), r = WHATIF[key], full = WHATIF.ptsg, from = jump ? full.ratio : at, id = ++run, t0 = performance.now(), quick = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const draw = (x) => { at = x; lose.querySelector("#big b").textContent = x.toFixed(1); lose.querySelectorAll("#mass i").forEach((e, i) => { e.style.setProperty("--f", Math.min(1, Math.max(0, x - i))); e.style.setProperty("--k", i ? "#8b939d" : ORANGE); }); };
    const go = (t) => { if (id !== run) return; const u = quick ? 1 : Math.min(1, (t - t0) / 700); draw(from + (r.ratio - from) * (1 - (1 - Math.max(0, u)) ** 3)); if (u < 1) requestAnimationFrame(go); }; draw(from); requestAnimationFrame(go);
    const gone = PIECES.filter(([p]) => !key.includes(p)).map(([, n]) => n.toLowerCase()), n = (x) => (Math.round(x / 100) * 100).toLocaleString("en-US");
    lose.querySelector("#said").textContent = key === "ptsg" ? `With all four, the plan lands ${n(full.landed)} tonnes in 15 years.` : key ? `Without the ${gone.join(" or the ")}, it lands ${n(r.landed)} tonnes in 15 years. That is ${Math.round(100 * (1 - r.landed / full.landed))}% less than with all four.` : `With rockets and landers alone it lands ${n(r.landed)} tonnes in 15 years, under a third of what all four manage.`;
  }
  lose.oninput = () => tally(); wi.onclick = () => { play(false); for (const i of lose.querySelectorAll("input")) i.checked = true; lose.showModal(); tally(true); };

  /** A paused picture should have something to point at. If this one doesn't, move to the nearest moment that does. */
  function settle() {
    const t = now(), d = shotAt(Math.min(t, LENGTH - 1e-3)), ok = (x) => { seek(x); return x > d.start + 0.12 && x > 0.7 && x < LENGTH - 0.8 && choose(inView(), stopNow(x).pins).length >= 2; };
    if (ok(t)) return; for (let k = 0.15; k < 1.6; k += 0.15) for (const x of [t + k, t - k]) if (x > d.start && x < d.end && ok(x)) return; seek(Math.min(t, LENGTH - 0.8));
  }
  const reset = () => { yaw = pitch = 0; };
  const go = (dir) => { const t = now(); follow = null; if (dir > 0) { const s = STOPS.find((s) => s.hold > t + 0.05); if (!s) return; stopAt = s.hold; play(true); } else { play(false); reset(); seek((STOPS.findLast((s) => s.hold < t - 0.05) ?? STOPS[0]).hold); show(null); words(); } };
  next.onclick = () => go(1); prev.onclick = () => go(-1); step.onclick = () => { seek(0); go(1); };
  const words = () => { const s = stopNow(now()); sceneBox.querySelector("h2").textContent = s.title; sceneBox.querySelector("p").textContent = s.text; next.disabled = now() > STOPS.at(-1).hold - 0.05; };
  addEventListener("keydown", (e) => { if (document.querySelector("dialog[open]") || !document.body.classList.contains("loaded") || e.target === bar) return; if (e.code === "ArrowRight" || e.code === "ArrowLeft") { e.preventDefault(); go(e.code === "ArrowRight" ? 1 : -1); } if (e.code === "Escape" && open) show(null); });

  // Click to ask what something is. Drag to look round it.
  const ray = new THREE.Raycaster(), P = new THREE.Vector2(); let drag = null;
  function pick(x, y) {
    const S = scene(), W = stage.clientWidth / stage.clientHeight, roots = [], all = inView(); S.scene.traverseVisible((o) => { if (CARDS[o.userData.card]) roots.push(o); });
    P.set(x * 2 - 1, 1 - y * 2); ray.setFromCamera(P, S.camera); ray.far = Infinity; const seen = (o) => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
    const near = roots.filter((o) => SPOT[o.userData.card] || o.userData.card === "hose"), hit = ray.intersectObjects(near, true).find((h) => h.object.isMesh && !h.object.material.transparent && seen(h.object)), found = [];
    if (hit) { let o = hit.object; while (!CARDS[o.userData.card]) o = o.parent; found.push({ card: cardOf(o), load: o.userData.load, x, y, far: hit.distance }); }
    for (const o of all) if (!["earth", "moon"].includes(o.card) && Math.hypot((o.x - x) * W, o.y - y) < Math.max(o.r, 0.018)) found.push(o);
    if (!found.length) S.scene.traverseVisible((o) => { const c = o.userData.card; if (c !== "earth" && c !== "moon") return; let g = null; o.traverse((q) => { if (!g && q.isMesh) g = q; }); if (!g) return; const p = o.getWorldPosition(V()); g.geometry.boundingSphere ?? g.geometry.computeBoundingSphere(); if (ray.ray.intersectSphere(new THREE.Sphere(p, g.geometry.boundingSphere.radius * g.getWorldScale(V()).x), V())) found.push({ card: c, x, y, far: p.distanceTo(S.camera.position) }); });
    return found.sort((a, b) => a.far - b.far)[0] ?? null;
  }
  canvas.addEventListener("pointerdown", (e) => { if (document.body.classList.contains("poster") || e.button) return; drag = { x: e.clientX, y: e.clientY, yaw, pitch, moved: false }; if (on) canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => { if (!drag || !on) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (!drag.moved && Math.hypot(dx, dy) < 7) return; drag.moved = true; yaw = Math.max(-0.7, Math.min(0.7, drag.yaw - dx / stage.clientWidth * 2)); pitch = Math.max(-0.05, Math.min(0.5, drag.pitch + dy / stage.clientHeight * 1.2)); frame(); });
  canvas.addEventListener("pointercancel", () => { drag = null; });
  canvas.addEventListener("pointerup", (e) => { const d = drag; drag = null; if (!d || d.moved) return; const b = canvas.getBoundingClientRect(), was = playing(), o = pick((e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height); if (was) { stopAt = follow = null; play(false); } if (o || !was) show(o); });
  const pivot = V(), off = V(), ax = V(), turn = new THREE.Quaternion(), tilt = new THREE.Quaternion();
  const measure = () => { const was = narrow; narrow = stage.clientWidth < 640 && innerHeight > innerWidth; document.body.classList.toggle("narrow", narrow); if (was !== narrow || !panel.isConnected) (narrow ? document.body : stage).append(panel); if (!narrow) stage.insertBefore(panel, $("ctl")); };
  measure(); addEventListener("resize", () => { measure(); if (on) { frame(); } }); marksFor(STOPS.map((s) => s.hold));
  bar.addEventListener("input", () => { reset(); show(null); });

  return {
    /** Turns the camera round the thing it is looking at, by however much the viewer has dragged. */
    view(s) { if (!on || (!yaw && !pitch)) return; const c = s.camera; c.updateMatrixWorld(true); pivot.set(0, 0, -lookAt).applyMatrix4(c.matrixWorld); ax.set(0, 1, 0).applyQuaternion(c.quaternion); turn.setFromAxisAngle(ax, yaw); ax.set(1, 0, 0).applyQuaternion(c.quaternion); tilt.setFromAxisAngle(ax, -pitch); turn.multiply(tilt); off.subVectors(c.position, pivot).applyQuaternion(turn); c.position.copy(pivot).add(off); c.quaternion.premultiply(turn); c.updateMatrixWorld(true); },
    drawn() { if (on) { words(); label(); } else if (follow && playing()) label(); },
    state(p) {
      const was = on, chased = follow; on = !p; document.body.classList.toggle("paused", on); if (p) { reset(); if (follow == null) show(null); else cardBox.hidden = true; pins.replaceChildren(); sceneBox.hidden = false; if (!follow) stopAt ??= null; return; }
      const planned = stopAt != null && Math.abs(now() - stopAt) < 0.02; stopAt = null; follow = null; if (was) return; sceneBox.hidden = false; if (!planned && now() < LENGTH) settle(); else frame(); if (chased) show(shown.find((o) => same(o, chased)) ?? { ...chased, x: 0 });
    },
    stop: (t) => stopAt != null && t >= stopAt ? stopAt : 0,
    // For the check in explore.mjs
    test: { STOPS, CARDS, inView, choose, pick, show, storyOf, shown: () => shown, turn(a, b) { yaw = a; pitch = b; frame(); } },
  };
}
