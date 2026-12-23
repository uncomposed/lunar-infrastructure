"""Building-type growth plan for the near-side lunar compute loop.

Replaces the average "tonne of industry" in ``l1_loop`` with separate
buildings, each with its own inputs, power and imported parts. A linear program
chooses what to build, run and import in each half-year to deliver the most
compute-years at L1 over the whole horizon. It has perfect foresight, so results are upper
bounds for the inputs given. Tonnes, MW and years throughout.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from . import config

HOURS_PER_YEAR = 8_760.0
GOODS = ("regolith", "refined", "parts", "panels", "vitamins")
BUILDINGS = ("mine", "refinery", "parts_shop", "solar_works", "robot_yard", "chip_fab")

# Metzger et al. (2013) Table 2, Generation 1.0, per set:
# quantity, kg without electronics, kg electronics, kW each, set output kg/h.
METZGER_SET = {
    "mine": ((5, 70.0, 19.0, 0.30),),
    "refinery": ((1, 733.0, 30.0, 5.58), (1, 733.0, 30.0, 5.58), (1, 1019.0, 19.0, 10.0)),
    "parts_shop": ((4, 169.0, 19.0, 5.0), (4, 300.0, 19.0, 5.0)),
    "solar_works": ((1, 169.0, 19.0, 0.50),),
    "robot_yard": ((3, 135.0, 15.0, 0.40),),
}
METZGER_OUTPUT_KG_H = {
    "mine": 20.0, "refinery": 3.15 + 1.0, "parts_shop": 4.0, "solar_works": 0.3,
    "robot_yard": 4.0,
}
METZGER_POWER_DISTRIBUTION_KG = 2_000.0


@dataclass(frozen=True)
class Building:
    name: str
    output_t_per_t_year: float   # product per tonne of building, running all year
    kwh_per_kg: float            # electricity per kg of product
    vitamin_share: float         # electronics and precision parts, share of mass


@dataclass(frozen=True)
class IndustryAssumptions:
    earth_imports_t_per_year: float = 5_000.0
    seed_t: float = 5_000.0
    emleo_per_import_t: float = 2.49      # chemical delivery to the lunar interface
    transport_capital_emleo_t: float = 14_690.0
    slowdown: float = 2.5                 # Metzger's crudeness factor for early lunar-made plant
    robot_slowdown: float = 1.0           # further slowdown of assembly alone
    vitamin_multiplier: float = 1.0       # scales every building's imported share
    refined_kwh_per_kg: float = 25.0
    parts_kwh_per_kg: float = 10.0
    panel_kwh_per_kg: float = 29.0
    building_life_years: float = 15.0
    sunlit_fraction: float = 0.50
    surface_solar_t_per_mw: float = 10.0
    panel_vitamin_share: float = 0.02
    # Chip fab: authored, no anchor for plant mass
    fab_available_year: float = math.inf
    fab_output_t_per_t_year: float = 0.10
    fab_kwh_per_kg: float = 2_000.0
    fab_vitamin_share: float = 0.30
    fab_refined_per_t: float = 10.0
    # L1 satellites
    compute_t_per_mw: float = 40.0
    compute_vitamin_share: float = 0.05
    compute_panel_t_per_mw: float = 10.0
    compute_life_years: float = 7.0
    beam_available: bool = True
    beam_t_per_mw: float = 20.0
    beam_panel_t_per_mw: float = 10.0
    beam_vitamin_share: float = 0.10
    beam_efficiency: float = 0.18
    # Mass driver
    driver_mass_t: float = 5_000.0
    driver_vitamin_share: float = 0.10
    l1_insertion_and_correction_dv_m_s: float = 330.0

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if name in ("beam_available", "transport_capital_emleo_t",
                        "l1_insertion_and_correction_dv_m_s"):
                continue
            if not value > 0.0:
                raise ValueError(f"{name} must be positive")
        if self.sunlit_fraction >= 1.0:
            raise ValueError("sunlit_fraction must be below 1")
        if max(b.vitamin_share for b in buildings(self).values()) >= 1.0:
            raise ValueError("a building cannot be more than all vitamins")
        if payload_fraction(self) <= 0.0:
            raise ValueError("packet has no payload left")


def payload_fraction(a: IndustryAssumptions) -> float:
    exhaust = config.PACKET_ISP_S * config.STANDARD_GRAVITY_M_S2
    return math.exp(-a.l1_insertion_and_correction_dv_m_s / exhaust) - config.PACKET_FIXED_HARDWARE_FRACTION


def buildings(a: IndustryAssumptions) -> dict[str, Building]:
    """Metzger's assets, sharing the set's power-distribution mass pro rata."""
    machine_kg = {n: sum(q * (m + e) for q, m, e, _ in rows) for n, rows in METZGER_SET.items()}
    overhead = 1.0 + METZGER_POWER_DISTRIBUTION_KG / sum(machine_kg.values())
    energy = {"refinery": a.refined_kwh_per_kg, "parts_shop": a.parts_kwh_per_kg,
              "solar_works": a.panel_kwh_per_kg}
    out = {}
    for name, rows in METZGER_SET.items():
        rate = METZGER_OUTPUT_KG_H[name]
        mass = machine_kg[name] * overhead
        slow = a.slowdown * (a.robot_slowdown if name == "robot_yard" else 1.0)
        out[name] = Building(
            name,
            rate * HOURS_PER_YEAR / mass / slow,
            energy.get(name, sum(q * p for q, _, _, p in rows) / rate),
            sum(q * e for q, _, e, _ in rows) / mass * a.vitamin_multiplier,
        )
    out["chip_fab"] = Building("chip_fab", a.fab_output_t_per_t_year, a.fab_kwh_per_kg,
                               a.fab_vitamin_share)
    return out


# Inputs per tonne of each building's product. The robot yard's product is
# assembled mass; its materials are charged to the thing being assembled.
def recipes(a: IndustryAssumptions) -> dict[str, tuple[str | None, dict[str, float]]]:
    ore = METZGER_OUTPUT_KG_H["mine"] / METZGER_OUTPUT_KG_H["refinery"]
    return {
        "mine": ("regolith", {}),
        "refinery": ("refined", {"regolith": ore}),
        "parts_shop": ("parts", {"refined": 1.0}),
        "solar_works": ("panels", {"refined": 1.0}),
        "robot_yard": (None, {}),
        "chip_fab": ("vitamins", {"refined": a.fab_refined_per_t}),
    }


def build_items(a: IndustryAssumptions) -> dict[str, tuple[float, dict[str, float], float]]:
    """Per unit built: assembled tonnes, bill of materials, service life."""
    def bill(mass: float, vitamins: float, panels: float = 0.0):
        return {"vitamins": mass * vitamins, "panels": panels,
                "parts": mass * (1.0 - vitamins) - panels}
    items = {n: (1.0, bill(1.0, b.vitamin_share), a.building_life_years)
             for n, b in buildings(a).items()}
    solar = a.surface_solar_t_per_mw
    items["solar_field"] = (
        solar, bill(solar, a.panel_vitamin_share, solar * (1.0 - a.panel_vitamin_share)),
        a.building_life_years)
    items["beam_sats"] = (a.beam_t_per_mw, bill(a.beam_t_per_mw, a.beam_vitamin_share,
                                              a.beam_panel_t_per_mw), a.building_life_years)
    items["compute"] = (a.compute_t_per_mw, bill(a.compute_t_per_mw, a.compute_vitamin_share,
                                               a.compute_panel_t_per_mw), a.compute_life_years)
    items["driver"] = (1.0, bill(1.0, a.driver_vitamin_share), math.inf)
    return items


@dataclass(frozen=True)
class IndustryPlan:
    feasible: bool
    step_years: float
    driver_year: float
    stocks: dict[str, tuple[float, ...]]       # at each step boundary
    built: dict[str, tuple[float, ...]]        # per step
    imports: dict[str, tuple[float, ...]]      # per step, tonnes
    day_output: dict[str, tuple[float, ...]]
    night_output: dict[str, tuple[float, ...]]

    @property
    def compute_mw(self) -> float:
        """Compute alive at the horizon."""
        return self.stocks["compute"][-1] if self.feasible else 0.0

    @property
    def compute_mw_years(self) -> float:
        """Compute delivered over the horizon; this is what the plan maximizes."""
        return sum(self.stocks["compute"][1:]) * self.step_years if self.feasible else 0.0


def solve_plan(a: IndustryAssumptions, *, driver_year: float, horizon_years: float = 30.0,
               step_years: float = 0.5, start: dict[str, float] | None = None,
               start_year: float = 0.0, keep_industry: bool = True) -> IndustryPlan:
    """Most compute-years over the horizon if the driver is ready by ``driver_year``.

    ``start`` gives opening stocks; without it the program also chooses which
    buildings make up the seed. ``keep_industry`` forbids running down any
    building type, so the plan cannot win by eating its factories at the end.
    """
    dt, periods = step_years, round(horizon_years / step_years)
    catalog, recipe, items = buildings(a), recipes(a), build_items(a)
    stock_names = tuple(items)
    names = [("stock", n) for n in stock_names] + [("build", n) for n in stock_names]
    names += [("day", n) for n in BUILDINGS] + [("night", n) for n in BUILDINGS]
    names += [("import", g) for g in GOODS[1:]]
    width = len(names)
    offset = {name: k for k, name in enumerate(names)}
    count = width * periods + len(stock_names)

    def at(kind: str, name: str, t: int) -> int:
        return t * width + offset[(kind, name)]  # stocks are first, so t == periods works

    low, high = np.zeros(count), np.full(count, np.inf)
    ub, eq = [], []   # each row: ({column: coefficient}, right side)
    for t in range(periods):
        now = start_year + t * dt
        for n, (_, _, life) in items.items():
            keep = 1.0 - (dt / life if math.isfinite(life) else 0.0)
            eq.append(({at("stock", n, t + 1): 1.0, at("stock", n, t): -keep,
                        at("build", n, t): -1.0}, 0.0))
            if keep_industry and n in (*BUILDINGS, "solar_field"):
                ub.append(({at("stock", n, t): 1.0, at("stock", n, t + 1): -1.0}, 0.0))
        for n in BUILDINGS:
            rate = catalog[n].output_t_per_t_year * dt
            ub.append(({at("day", n, t): 1.0, at("stock", n, t): -rate * a.sunlit_fraction}, 0.0))
            ub.append(({at("night", n, t): 1.0,
                        at("stock", n, t): -rate * (1.0 - a.sunlit_fraction)}, 0.0))
        for kind, supply, value in (
            ("day", "solar_field", a.sunlit_fraction),
            ("night", "beam_sats", (1.0 - a.sunlit_fraction) * a.beam_efficiency),
        ):
            row = {at(kind, n, t): catalog[n].kwh_per_kg / HOURS_PER_YEAR for n in BUILDINGS}
            row[at("stock", supply, t)] = -value * dt
            ub.append((row, 0.0))
        for good in GOODS:
            row: dict[int, float] = {}
            for n in BUILDINGS:
                product, inputs = recipe[n]
                net = inputs.get(good, 0.0) - (1.0 if product == good else 0.0)
                if net:
                    row[at("day", n, t)] = row[at("night", n, t)] = net
            for n, (_, bill, _) in items.items():
                if bill.get(good):
                    row[at("build", n, t)] = bill[good]
            if good != "regolith":
                row[at("import", good, t)] = -1.0
            ub.append((row, 0.0))
        row = {at("build", n, t): mass for n, (mass, _, _) in items.items()}
        row[at("day", "robot_yard", t)] = row[at("night", "robot_yard", t)] = -1.0
        ub.append((row, 0.0))
        ub.append(({at("import", g, t): 1.0 for g in GOODS[1:]}, a.earth_imports_t_per_year * dt))
        if now < driver_year - 1e-9:
            high[at("build", "compute", t)] = high[at("build", "beam_sats", t)] = 0.0
        if not a.beam_available:
            high[at("build", "beam_sats", t)] = 0.0
        if now < a.fab_available_year - 1e-9:
            high[at("build", "chip_fab", t)] = 0.0
    if start is None:
        for n in ("beam_sats", "compute", "driver", "chip_fab"):
            high[at("stock", n, 0)] = 0.0
        ub.append(({at("stock", n, 0): items[n][0] for n in (*BUILDINGS, "solar_field")}, a.seed_t))
    else:
        for n in stock_names:
            low[at("stock", n, 0)] = high[at("stock", n, 0)] = start[n]
    ready = min(periods, max(0, round((driver_year - start_year) / dt)))
    low[at("stock", "driver", ready)] = a.driver_mass_t * (1.0 - 1e-9)

    def sparse(rows):
        data = [(v, i, k) for i, (row, _) in enumerate(rows) for k, v in row.items()]
        values, r, c = zip(*data)
        return coo_matrix((values, (r, c)), shape=(len(rows), count)).tocsr(), [b for _, b in rows]

    cost = np.zeros(count)
    for t in range(1, periods + 1):
        cost[at("stock", "compute", t)] = -dt
    a_ub, b_ub = sparse(ub)
    a_eq, b_eq = sparse(eq)
    answer = linprog(cost, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq,
                     bounds=np.column_stack((low, high)), method="highs")
    if answer.status not in (0, 2):
        raise RuntimeError(f"growth plan did not solve: {answer.message}")
    if answer.status == 2:
        return IndustryPlan(False, dt, driver_year, {}, {}, {}, {}, {})
    x = np.maximum(answer.x, 0.0)

    def series(kind: str, name: str, n: int = periods) -> tuple[float, ...]:
        return tuple(float(x[at(kind, name, t)]) for t in range(n))

    return IndustryPlan(
        True, dt, driver_year,
        {n: series("stock", n, periods + 1) for n in stock_names},
        {n: series("build", n) for n in stock_names},
        {g: series("import", g) for g in GOODS[1:]},
        {n: series("day", n) for n in BUILDINGS},
        {n: series("night", n) for n in BUILDINGS},
    )


@lru_cache(maxsize=None)
def best_plan(a: IndustryAssumptions, *, horizon_years: float = 30.0,
              step_years: float = 0.5) -> IndustryPlan:
    """Best driver completion date: a coarse scan, then every half-year nearby."""
    def run(year: float) -> IndustryPlan:
        return solve_plan(a, driver_year=year, horizon_years=horizon_years, step_years=step_years)

    coarse = [run(float(y)) for y in (1, 2, 4, 7, 12, 20)]
    top = max(coarse, key=lambda p: p.compute_mw_years)
    near = [run(top.driver_year + d) for d in (-1.0, -0.5, 0.5, 1.0)
            if 0.5 <= top.driver_year + d < horizon_years]
    return max((top, *near), key=lambda p: p.compute_mw_years)


def earth_built_rival_mw(a: IndustryAssumptions, horizon_years: float = 30.0,
                         step_years: float = 0.5) -> tuple[float, ...]:
    """Earth-made satellites in LEO bought with the same EMLEO on the same dates."""
    stock = (a.transport_capital_emleo_t + a.seed_t * a.emleo_per_import_t) / a.compute_t_per_mw
    yearly = a.earth_imports_t_per_year * a.emleo_per_import_t / a.compute_t_per_mw
    rows = [stock]
    for _ in range(round(horizon_years / step_years)):
        stock += step_years * (yearly - stock / a.compute_life_years)
        rows.append(stock)
    return tuple(rows)


def blockade(a: IndustryAssumptions, plan: IndustryPlan, *, cut_year: float,
             later_years: float = 10.0) -> IndustryPlan:
    """Stop every Earth import at ``cut_year`` and replan from the stocks held then.

    Infeasible means the industry cannot even maintain itself without Earth.
    """
    index = round(cut_year / plan.step_years)
    stocks = {n: values[index] for n, values in plan.stocks.items()}
    return solve_plan(replace(a, earth_imports_t_per_year=1e-9), driver_year=cut_year,
                      horizon_years=later_years, step_years=plan.step_years,
                      start=stocks, start_year=cut_year)
