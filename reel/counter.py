"""Where the film's counter comes from: tonnes launched to low orbit per tonne landed over 15 years.

python reel/counter.py   (about a minute, from the repository root, with the project's environment)

Uses lunar_trade.bootstrap_sequence with one extra rule: a lander may lift no more oxygen than landers need
for their next descents, so the tether carries the first export. The rule is added here, not in the model."""
import math, pathlib, sys, types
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
    change = STEPS[name]; change = dict(tug=m.TUG_PROPELLANTS["argon, tested"]) if change == "tug" else change
    p = m.best_sequence(replace(m.BootstrapAssumptions(), **change)); launched = sum(v.sum() for v in p.launched.values())
    return f"{launched / p.landed_cargo[-1]:.2f}  {p.landed_cargo[-1]:8,.0f} t landed  {name}"

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(run, STEPS): print(line, flush=True)
