// The one place that holds shot times, words and the counter.
export const SHOTS = [
  { id: "s01", start: 0, end: 5, year: [0, 0], say: "Getting to the Moon is mostly hauling propellant." },
  { id: "s02", start: 5, end: 10, year: [0, 0], say: "So the first thing we send makes propellant." },
  { id: "s03", start: 10, end: 15, year: [1, 1], say: "Oxygen, from Moon dust." },
  { id: "s04", start: 15, end: 24, year: [1, 1], say: "What comes down lifts what goes up.", sayAt: 5.6 },
  { id: "s05", start: 24, end: 28, year: [2, 2], say: "" },
  { id: "s06", start: 28, end: 35, year: [2, 2], say: "Earth's air is a free brake.", sayAt: 4.4 },
  { id: "s07", start: 35, end: 41, year: [3, 3], say: "And around again.", sayAt: 3.4 },
  { id: "s08", start: 41, end: 48, year: [3, 15], say: "Every lap makes the next one cheaper." },
  { id: "s09", start: 48, end: 54, year: null, say: "Then the Moon starts building in space." },
  { id: "s10", start: 54, end: 60, year: null, say: "Night falls. The lights stay on.", sayAt: 1.6 },
];
export const LENGTH = 60;
// Tonnes launched from Earth per tonne landed: rockets only, then the full loop.
export const COUNTER = [[0, 4.9], [15, 4.9], [24, 3.6], [41, 2.6], [48, 1.5], [60, 1.5]];
export function counterAt(t) {
  for (let i = 1; i < COUNTER.length; i++) {
    const [a, x] = COUNTER[i - 1], [b, y] = COUNTER[i];
    if (t <= b) return x + (y - x) * ((t - a) / (b - a));
  }
  return COUNTER.at(-1)[1];
}
export const shotAt = (t) => SHOTS.find((s) => t < s.end) ?? SHOTS.at(-1);
