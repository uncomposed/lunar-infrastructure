// The film's one record of who is where and who carries what, in film seconds. Shots draw from it, and
// `node ledger.mjs` compares it with what each shot really puts on screen. Change the story here first.

/** Landing pads, [x, z]. The first three landers stay for good. The last two pads are for landers that refill and fly again. */
export const STAY = [[44, -48], [30, -62], [62, -36]], REFILL = [[4, -34], [23, -37]], PADS = [...STAY, ...REFILL];
const STAYS = 999;
/** One list per pad. fill is when lunar oxygen runs into the lander, for its own next trip. */
export const VISITS = [
  [{ down: 7.99, up: STAYS }],
  [{ down: 10.4, up: STAYS }],
  [{ down: 11.3, up: STAYS }],
  [{ down: 12.4, fill: [14.1, 15.2], up: 15.7 }, { down: 18.1, fill: [19.5, 20.6], up: 21.0 }, { down: 24.2, fill: [40, 41], up: 42 }],
  [{ down: 13.4, fill: [15.0, 16.2], up: 16.8 }, { down: 21.7, fill: [23.2, 24.2], up: 42 }],
];
export const landerId = (pad, visit) => `lander-${pad}-${visit}`, podId = (pad, visit) => `pod-${pad}-${visit}`;
export const UNLOAD = [0.1, 1.3]; // seconds after touchdown when the crane lifts the pod and has set it down

/** Every load that can be told apart: what it is and, in order, who has it from when. */
export const LOADS = {
  "tank-1": { kind: "oxygen", stops: [[9.6, "base"], [21.6, "tether"], [27.04, "free"], [30.2, "shuttle"], [38.9, "depot"]] },
  "pod-t1": { kind: "cargo", stops: [[18.7, "tether"], [20.5, "base"]] },
  "pod-t2": { kind: "cargo", stops: [[25.0, "free"], [27.25, "tether"]] },
  "pod-tug": { kind: "cargo", stops: [[38.9, "tug"]] },
  "pod-ship-2": { kind: "cargo", stops: [[38.9, "ship-2"]] },
};
VISITS.forEach((list, p) => list.forEach((v, i) => { LOADS[podId(p, i)] = { kind: "cargo", stops: [...(p + i ? [] : [[0, "ship-1"]]), [p + i ? v.down - 2 : 5, landerId(p, i)], [v.down + UNLOAD[1], "base"]] }; }));
// The first pod is still on its lander when shot 2 ends. By the next year it stands, empty, beside the plant it carried.
LOADS[podId(0, 0)].stops[2][0] = 9.6;

export const holder = (id, t) => { let h = null; for (const [at, who] of LOADS[id].stops) if (t >= at) h = who; return h; };
/** Pads with a lander standing on them at film time t. */
export const standing = (t) => PADS.filter((_, p) => VISITS[p].some((v) => t >= v.down && t < v.up));

/** What the world allows. Returns a list of broken rules. */
const NEXT = { "ship": ["lander", "free"], "lander": ["base"], "base": ["tether"], "tether": ["base", "free"], "free": ["tether", "shuttle"], "shuttle": ["depot"], "tug": ["free"] };
export function broken() {
  const out = [], type = (h) => h.replace(/-\d.*/, "");
  for (const [id, { kind, stops }] of Object.entries(LOADS)) stops.forEach(([at, who], i) => {
    if (kind === "oxygen" && type(who) === "lander") out.push(`${id}: a lander carries oxygen as cargo; the tether is the first export`);
    if (!i) { if (kind === "oxygen" && who !== "base") out.push(`${id}: lunar oxygen must start at the base`); if (kind === "cargo" && who === "base") out.push(`${id}: cargo from Earth appears at the base from nowhere`); return; }
    if (at <= stops[i - 1][0]) out.push(`${id}: out of order at ${at}`);
    if (!NEXT[type(stops[i - 1][1])]?.includes(type(who))) out.push(`${id}: cannot go from ${stops[i - 1][1]} to ${who}`);
  });
  VISITS.forEach((list, p) => list.forEach((v, i) => {
    const id = landerId(p, i), leaves = v.up !== STAYS;
    if (leaves !== p >= STAY.length) out.push(`${id}: ${leaves ? "leaves a pad where landers stay" : "never leaves a refill pad"}`);
    if (leaves && !(v.fill && v.fill[0] > v.down + UNLOAD[1] - 0.2 && v.fill[1] < v.up)) out.push(`${id}: must unload, then refill, then leave`);
    if (i && list[i - 1].up + 1 > v.down) out.push(`${id}: lands before the last one has gone`);
  }));
  return out;
}

/** The base itself: every shot of it must show each of these. Fixed things have a place; null is for the ones that drive about. */
export const SITE = { plant: [-9, -15], belt: [-9, -15], "panel-1": [9, -17], "panel-2": [18, -20], shelter: [32, -12], rover: null, "digger-1": null, "digger-2": null };
