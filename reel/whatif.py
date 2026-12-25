"""What happens to the plan if a piece is never built. Runs the counter's model for all 16 mixes of plant, tether, shuttle and tugs.

python reel/whatif.py [--write]   (two to three minutes, from the repository root). Without --write it fails if whatif.json is out of date.
Keys are the pieces present: p plant, t tether, s shuttle, g tugs. counter.json must agree with the five mixes it shares."""
import itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
import counter
SHARED = {"": 0, "p": 1, "pt": 2, "pts": 3, "ptsg": 4}
def name(k): return "mix " + k
def run(k):
    counter.STEPS[name(k)] = "tug" if k == "ptsg" else {**({} if "p" in k else dict(allow_plant=False)), **({} if "t" in k else dict(allow_tether=False)), **({} if "s" in k else dict(allow_aero=False)), **({"_tug": True} if "g" in k else {})}
    r = counter.run(name(k)); return k, dict(ratio=r["exact"], landed=r["landed_t"], tether_year=r["tether_year"])
if __name__ == "__main__":
    keys = ["".join(c for c, on in zip("ptsg", m) if on) for m in itertools.product([0, 1], repeat=4)]
    with ProcessPoolExecutor(4) as pool: out = dict(pool.map(run, keys))
    steps = json.loads((counter.ROOT / "reel/counter.json").read_text())["steps"]
    for k, i in SHARED.items(): assert out[k]["ratio"] == steps[i]["exact"], f"{k}: {out[k]} but counter.json has {steps[i]}"
    for k, v in out.items(): print(f"{k or '-':5}{v['ratio']:6.2f}{v['landed']:9,} t  tether year {v['tether_year']}")
    text = json.dumps(out, indent=1) + "\n"; path = counter.ROOT / "reel/whatif.json"
    if "--write" in sys.argv: path.write_text(text)
    elif path.read_text() != text: sys.exit("whatif.json is out of date: run with --write")
