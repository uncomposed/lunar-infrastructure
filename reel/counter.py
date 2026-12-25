"""Where the film's counter comes from: tonnes launched to low orbit per tonne landed over 15 years.

python reel/counter.py [--write]   (about a minute, from the repository root, with the project's environment)

Uses lunar_trade.bootstrap_sequence with one extra rule: a lander may lift no more oxygen than landers need
for their next descents, so the tether carries the first export. The rule is added here, not in the model."""
import json, math, pathlib, sys, types
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
RULE = '''        own = {}
        for i, (kind, p, q, dv, *_) in enumerate(legs):
            if kind == "rocket" and p == "MOON":
                own[at(t, "fly", i, "lox")] = 1.0
            if kind == "rocket" and q == "MOON":
                need = (math.exp(dv / (a.isp_s * config.STANDARD_GRAVITY_M_S2)) - 1.0) * a.oxygen_share
                own.update({at(t, "fly", i, g): -need for g in goods})
        ub.append((own, 0.0))
'''
STEPS = {"rockets and landers alone": dict(allow_plant=False, allow_aero=False, allow_tether=False),
         "+ landers refill for their own trips": dict(allow_aero=False, allow_tether=False),
         "+ tether": dict(allow_aero=False), "+ shuttle": {}, "+ argon tugs": "tug"}

def run(name):
    import lunar_trade  # noqa: F401
    source, mark = (ROOT / "lunar_trade/bootstrap_sequence.py").read_text(), '        for n in NODES:\n            add("tug", n, at(t, "scrap", "tug", n), 1.0)\n'
    assert source.count(mark) == 1, "the model changed: place the rule again"
    m = types.ModuleType("lunar_trade.sequence_with_rule"); m.__package__ = "lunar_trade"; sys.modules[m.__name__] = m
    exec(compile(source.replace(mark, RULE + mark), "bootstrap_sequence+rule", "exec"), m.__dict__)
    change = STEPS[name]; change = dict(_tug=True) if change == "tug" else dict(change)
    if change.pop("_tug", False): change["tug"] = m.TUG_PROPELLANTS["argon, tested"]
    p = m.best_sequence(replace(m.BootstrapAssumptions(), **change)); launched = sum(v.sum() for v in p.launched.values())
    return dict(step=name, launched_per_landed=round(launched / p.landed_cargo[-1], 1), exact=round(launched / p.landed_cargo[-1], 3), landed_t=round(p.landed_cargo[-1]), tether_year=None if math.isinf(p.tether_year) else p.tether_year)

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        steps = list(pool.map(run, STEPS))
    for s in steps: print(f"{s['exact']:.2f}  {s['landed_t']:8,} t landed  {s['step']}")
    out = json.dumps(dict(steps=steps, tether_year=steps[2]["tether_year"]), indent=1) + "\n"; path = ROOT / "reel/counter.json"
    if "--write" in sys.argv: path.write_text(out)
    elif path.read_text() != out: sys.exit("counter.json is out of date: run with --write")
