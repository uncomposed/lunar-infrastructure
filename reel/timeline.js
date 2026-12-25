import MODEL from "./counter.json" with { type: "json" };
// The one place that holds shot times, words and the counter.
// `plays` is how many seconds of the shot's own clock are shown; without it the clock runs at normal speed.
export const SHOTS = [
  { id: "s01", start: 0, end: 5, year: [0, 0], say: "Getting to the Moon is mostly hauling propellant." },
  { id: "s02", start: 5, end: 9.6, plays: 5, year: [0, 0], say: "So the first thing we send makes propellant." },
  { id: "s03", start: 9.6, end: 18.7, plays: 10, year: [1, 1], say: [[0.3, 2.9, "More landers follow, and stay."], [3.1, 5.6, "Oxygen, from Moon dust."], [5.8, 9.1, "New landers refill with it and fly again."]] },
  { id: "s04", start: 18.7, end: 30.2, plays: 12.8, year: [1, 1], say: [[0.5, 2.5, "Cargo comes down."], [2.7, 5.2, "The Moon's first export goes up."], [5.5, 8, "A momentum exchange tether, rolling like a wheel."], [8.2, 11.5, "What comes down lifts what goes up."]] },
  { id: "s05", start: 30.2, end: 33.4, plays: 4, year: [2, 2], say: "A shuttle takes the oxygen to Earth orbit.", sayAt: 0.2 },
  { id: "s06", start: 33.4, end: 38.9, plays: 6.4, year: [2, 2], say: "Earth's air is a free brake.", sayAt: 1.2 },
  { id: "s07", start: 38.9, end: 43.9, plays: 6, year: [3, 3], say: [[0.1, 2.5, "Moon oxygen fuels the next load."], [2.8, 5, "And around again."]] },
  { id: "s08", start: 43.9, end: 49.6, plays: 7, year: [3, 15], say: "Every lap lands more to build with." },
  { id: "s09", start: 49.6, end: 54, from: 0.6, plays: 5.4, year: null, say: "Then the Moon starts building in space.", sayAt: 0.3 },
  { id: "s10", start: 54, end: 60, plays: 6, year: null, say: [[0.9, 3.3, "Night falls. The lights stay on."], [3.8, 6, "Down pays for up."]] },
];
export const LENGTH = 60;
/** Turns a shot's own clock into film seconds. */
export const clock = (id) => { const { start, end, plays = end - start, from = 0 } = SHOTS.find((s) => s.id === id); return (t) => start + (t - from) * (end - start) / plays; };
// Tonnes launched from Earth per tonne landed. The values are the model's, written by counter.py; only the times are set here,
// so that each step falls while the thing that causes it is on screen.
const [alone, refill, tether, shuttle, tugs] = MODEL.steps.map((s) => s.launched_per_landed);
export const COUNTER = [[0, alone], [14.8, alone], [18.7, refill], [20.5, refill], [30.2, tether], [33.4, tether], [38.9, shuttle], [39.6, shuttle], [43.9, tugs], [60, tugs]];
export function counterAt(t) {
  for (let i = 1; i < COUNTER.length; i++) {
    const [a, x] = COUNTER[i - 1], [b, y] = COUNTER[i];
    if (t <= b) return x + (y - x) * ((t - a) / (b - a));
  }
  return COUNTER.at(-1)[1];
}
export const shotAt = (t) => SHOTS.find((s) => t < s.end) ?? SHOTS.at(-1);
