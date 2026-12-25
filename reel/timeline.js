// The one place that holds shot times, words and the counter.
// `plays` is how many seconds of the shot's own clock are shown; without it the clock runs at normal speed.
export const SHOTS = [
  { id: "s01", start: 0, end: 5, year: [0, 0], say: "Getting to the Moon is mostly hauling propellant." },
  { id: "s02", start: 5, end: 9.6, plays: 5, year: [0, 0], say: "So the first thing we send makes propellant." },
  { id: "s03", start: 9.6, end: 14.1, plays: 5, year: [1, 1], say: "Oxygen, from Moon dust." },
  { id: "s03b", start: 14.1, end: 18.7, plays: 5, year: [1, 1], say: [[0.3, 1.9, "The first landers come to stay."], [2.0, 4.6, "Refilled with lunar oxygen, they fly again and again."]] },
  { id: "s04", start: 18.7, end: 28.7, plays: 11.5, year: [1, 1], say: [[3.1, 5.5, "What comes down lifts what goes up."], [6.3, 10, "A momentum exchange tether rolls around the Moon like a wheel."]] },
  { id: "s05", start: 28.7, end: 31.9, plays: 4, year: [2, 2], say: "" },
  { id: "s06", start: 31.9, end: 37.8, plays: 6.4, year: [2, 2], say: "Earth's air is a free brake.", sayAt: 3.8 },
  { id: "s07", start: 37.8, end: 42.8, plays: 6, year: [3, 3], say: "And around again.", sayAt: 2.85 },
  { id: "s08", start: 42.8, end: 49.1, plays: 7, year: [3, 15], say: "Every lap makes the next one cheaper." },
  { id: "s09", start: 49.1, end: 54.6, plays: 6, year: null, say: "Then the Moon starts building in space." },
  { id: "s10", start: 54.6, end: 60, plays: 6, year: null, say: "Night falls. The lights stay on.", sayAt: 1.45 },
];
export const LENGTH = 60;
// Tonnes launched from Earth per tonne landed, each step a model result: landers alone, then with the oxygen plant, tether, shuttle and argon tugs.
export const COUNTER = [[0, 4.9], [16.1, 4.9], [18.7, 2.9], [20.5, 2.9], [28.7, 2.1], [31.9, 2.1], [37.8, 1.7], [42.8, 1.7], [49.1, 1.5], [60, 1.5]];
export function counterAt(t) {
  for (let i = 1; i < COUNTER.length; i++) {
    const [a, x] = COUNTER[i - 1], [b, y] = COUNTER[i];
    if (t <= b) return x + (y - x) * ((t - a) / (b - a));
  }
  return COUNTER.at(-1)[1];
}
export const shotAt = (t) => SHOTS.find((s) => t < s.end) ?? SHOTS.at(-1);
