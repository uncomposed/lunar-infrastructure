"""Building-type growth plan for the near-side lunar compute loop.

Dirty work stays on the Moon; satellites are put together at an L1 yard. Goods
exist at one place or the other: the driver lifts lunar goods to L1, and Earth
ships to either. Chips are split into machine chips (electronics and precision
parts inside machinery) and compute chips. A linear program
chooses what to build, run and import in each half-year to deliver the most
compute-years at L1 over the whole horizon. It has perfect foresight, so results are upper
bounds for the inputs given. Tonnes, MW and years throughout.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from . import config

HOURS_PER_YEAR = 8_760.0
GOODS = ("regolith", "refined", "parts", "panels", "machine_chips", "compute_chips")
TRADED = GOODS[1:]
BUILDINGS = ("mine", "refinery", "parts_shop", "solar_works", "robot_yard", "machine_fab",
             "compute_fab")
FABS = ("machine_fab", "compute_fab")
SATELLITES = ("beam_sats", "compute")      # assembled at L1
LIFTED = ("l1_yard", "tugs")               # assembled on the Moon, used at L1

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
    chip_share: float            # machine chips, share of building mass


@dataclass(frozen=True)
class IndustryAssumptions:
    # The yearly Earth budget is EMLEO, so ships to the Moon and to L1 compete.
    earth_emleo_t_per_year: float = 9_480.0     # enough to land 5,000 t a year
    seed_t: float = 5_000.0
    emleo_per_surface_t: float = 1.896    # reusable lander, lunar oxygen at LEO
    emleo_per_l1_t: float = 1.50          # same lifecycle row, stopping before the lander
    transport_capital_emleo_t: float = 14_690.0
    slowdown: float = 2.5                 # Metzger's crudeness factor for early lunar-made plant
    robot_slowdown: float = 1.0           # further slowdown of assembly alone
    chip_multiplier: float = 1.0          # scales every building's machine-chip share
    refined_kwh_per_kg: float = 25.0
    parts_kwh_per_kg: float = 10.0
    panel_kwh_per_kg: float = 29.0
    building_life_years: float = 15.0
    sunlit_fraction: float = 0.50
    surface_solar_t_per_mw: float = 10.0
    panel_chip_share: float = 0.02
    # Fabs: authored, no anchor for plant mass
    machine_fab_year: float = math.inf
    machine_fab_output_t_per_t_year: float = 0.10
    machine_fab_kwh_per_kg: float = 500.0
    compute_fab_year: float = math.inf
    compute_fab_output_t_per_t_year: float = 0.03
    compute_fab_kwh_per_kg: float = 5_000.0
    fab_chip_share: float = 0.30
    fab_refined_per_t: float = 10.0
    # L1 satellites
    compute_t_per_mw: float = 40.0
    compute_chip_share: float = 0.05
    compute_panel_t_per_mw: float = 10.0
    compute_life_years: float = 7.0
    beam_t_per_mw: float = 20.0
    beam_panel_t_per_mw: float = 10.0
    beam_chip_share: float = 0.10
    laser_efficiency: float = 0.40
    beam_delivery_efficiency: float = 0.45    # capture 0.90 x receiver 0.50
    laser_cap_mw: float = 1_000.0             # treaty limit on light leaving L1
    # L1 yard: a robot yard plus shielding, tracking radar and debris laser
    yard_protection_multiple: float = 2.0
    # Mass driver, arrival and lost packets
    driver_mass_t: float = 5_000.0
    driver_chip_share: float = 0.10
    arrival_speed_m_s: float = 283.0
    trim_dv_m_s: float = 20.0
    packet_burn_margin_m_s: float = 27.0
    miss_rate: float = 1e-3
    chase_multiple: float = 10.0              # tug effort per missed packet, in normal catches
    # Solar-electric tugs burning lunar oxygen
    tugs_catch_packets: bool = True
    tug_exhaust_km_s: float = 15.0
    tug_efficiency: float = 0.50
    tug_t_per_mw: float = 20.0
    tug_mass_per_packet_mass: float = 1.0
    tug_chip_share: float = 0.10

    def __post_init__(self) -> None:
        may_be_zero = {"tugs_catch_packets", "transport_capital_emleo_t", "arrival_speed_m_s",
                       "trim_dv_m_s", "packet_burn_margin_m_s", "miss_rate", "laser_cap_mw"}
        for name, value in self.__dict__.items():
            if not (value >= 0.0 if name in may_be_zero else value > 0.0):
                raise ValueError(f"{name} is out of range")
        if self.sunlit_fraction >= 1.0 or self.miss_rate >= 1.0:
            raise ValueError("sunlit_fraction and miss_rate must be below 1")
        if max(b.chip_share for b in buildings(self).values()) >= 1.0:
            raise ValueError("a building cannot be more than all chips")
        if payload_fraction(self, caught=False) <= 0.0:
            raise ValueError("packet has no payload left")

    @property
    def beam_efficiency(self) -> float:
        return self.laser_efficiency * self.beam_delivery_efficiency


def payload_fraction(a: IndustryAssumptions, *, caught: bool) -> float:
    """Delivered share of launched mass, stopping by its own burn or by tug."""
    dv = a.trim_dv_m_s + (0.0 if caught else a.arrival_speed_m_s + a.packet_burn_margin_m_s)
    exhaust = config.PACKET_ISP_S * config.STANDARD_GRAVITY_M_S2
    return math.exp(-dv / exhaust) - config.PACKET_FIXED_HARDWARE_FRACTION


@dataclass(frozen=True)
class TugService:
    catches_t_per_t_year: float   # packet tonnes stopped by a tonne of tug in a year
    propellant_t_per_t: float     # oxygen per packet tonne
    cycle_days: float
    reach_km: float               # distance covered while matching speed


def tug_service(a: IndustryAssumptions) -> TugService:
    """A tug speeds up to the packet, holds it, then stops both at L1.

    Constant thrust, no gravity, no waiting between packets.
    """
    ratio, dv, exhaust = a.tug_mass_per_packet_mass, a.arrival_speed_m_s, a.tug_exhaust_km_s * 1e3
    thrust_per_tug_kg = 2.0 * a.tug_efficiency * 1e6 / (a.tug_t_per_mw * 1e3) / exhaust
    out = dv / thrust_per_tug_kg
    back = dv * (1.0 + 1.0 / ratio) / thrust_per_tug_kg
    return TugService(
        365.25 * 86_400.0 / (out + back) / ratio if dv else math.inf,
        (1.0 + 2.0 * ratio) * dv / exhaust, (out + back) / 86_400.0, 0.5 * dv * out / 1e3)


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
            sum(q * e for q, _, e, _ in rows) / mass * a.chip_multiplier,
        )
    out["machine_fab"] = Building("machine_fab", a.machine_fab_output_t_per_t_year,
                                  a.machine_fab_kwh_per_kg, a.fab_chip_share)
    out["compute_fab"] = Building("compute_fab", a.compute_fab_output_t_per_t_year,
                                  a.compute_fab_kwh_per_kg, a.fab_chip_share)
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
        "machine_fab": ("machine_chips", {"refined": a.fab_refined_per_t}),
        "compute_fab": ("compute_chips", {"refined": a.fab_refined_per_t}),
    }


def build_items(a: IndustryAssumptions) -> dict[str, tuple[float, dict[str, float], float]]:
    """Per unit built: assembled tonnes, bill of materials, service life."""
    def bill(mass: float, chips: float, panels: float = 0.0, kind: str = "machine_chips"):
        return {kind: mass * chips, "panels": panels, "parts": mass * (1.0 - chips) - panels}
    catalog = buildings(a)
    items = {n: (1.0, bill(1.0, b.chip_share), a.building_life_years) for n, b in catalog.items()}
    solar = a.surface_solar_t_per_mw
    items["solar_field"] = (
        solar, bill(solar, a.panel_chip_share, solar * (1.0 - a.panel_chip_share)),
        a.building_life_years)
    items["driver"] = (1.0, bill(1.0, a.driver_chip_share), math.inf)
    items["l1_yard"] = (1.0, bill(1.0, catalog["robot_yard"].chip_share), a.building_life_years)
    items["tugs"] = (1.0, bill(1.0, a.tug_chip_share), a.building_life_years)
    items["beam_sats"] = (a.beam_t_per_mw, bill(a.beam_t_per_mw, a.beam_chip_share,
                                              a.beam_panel_t_per_mw), a.building_life_years)
    items["compute"] = (a.compute_t_per_mw, bill(a.compute_t_per_mw, a.compute_chip_share,
                                               a.compute_panel_t_per_mw, "compute_chips"),
                        a.compute_life_years)
    return items


@dataclass(frozen=True)
class IndustryPlan:
    feasible: bool
    step_years: float
    driver_year: float
    stocks: dict[str, tuple[float, ...]]       # at each step boundary
    built: dict[str, tuple[float, ...]]        # per step
    surface_imports: dict[str, tuple[float, ...]]
    l1_imports: dict[str, tuple[float, ...]]
    self_stopped: dict[str, tuple[float, ...]]  # tonnes of goods launched, by arrival method
    tug_caught: dict[str, tuple[float, ...]]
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
               start_year: float = 0.0, keep_industry: bool = True,
               earth_supply: bool = True) -> IndustryPlan:
    """Most compute-years over the horizon if the driver is ready by ``driver_year``.

    ``start`` gives opening stocks; without it the program also chooses which
    buildings make up the seed. ``keep_industry`` forbids running down any
    building type, so the plan cannot win by eating its factories at the end.
    """
    dt, periods = step_years, round(horizon_years / step_years)
    catalog, recipe, items, tug = buildings(a), recipes(a), build_items(a), tug_service(a)
    stock_names = tuple(items)
    names = [("stock", n) for n in stock_names] + [("build", n) for n in stock_names]
    names += [("day", n) for n in BUILDINGS] + [("night", n) for n in BUILDINGS]
    names += [(kind, g) for kind in ("land", "ship", "burn", "catch") for g in TRADED]
    names += [("burn", "lifted"), ("catch", "lifted")]     # finished yard modules and tugs
    width = len(names)
    offset = {name: k for k, name in enumerate(names)}
    count = width * periods + len(stock_names)

    def at(kind: str, name: str, t: int) -> int:
        return t * width + offset[(kind, name)]  # stocks are first, so t == periods works

    low, high = np.zeros(count), np.full(count, np.inf)
    ub, eq = [], []   # each row: ({column: coefficient}, right side)
    arrive = 1.0 - a.miss_rate
    # Launched mass and lunar material per tonne of goods sent, by arrival method.
    gross = {"burn": 1.0 / payload_fraction(a, caught=False), "catch": 1.0 / payload_fraction(a, caught=True)}
    sent = (*TRADED, "lifted")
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
            surface: dict[int, float] = {}
            for n in BUILDINGS:
                product, inputs = recipe[n]
                net = inputs.get(good, 0.0) - (1.0 if product == good else 0.0)
                if net:
                    surface[at("day", n, t)] = surface[at("night", n, t)] = net
            for n, (_, bill, _) in items.items():
                if n not in SATELLITES and bill.get(good):
                    surface[at("build", n, t)] = bill[good]
            if good in TRADED:
                surface[at("land", good, t)] = -1.0
                orbit = {at("ship", good, t): -1.0}
                for way in ("burn", "catch"):
                    surface[at(way, good, t)] = surface.get(at(way, good, t), 0.0) + 1.0
                    orbit[at(way, good, t)] = -arrive
                for n in SATELLITES:
                    if items[n][1].get(good):
                        orbit[at("build", n, t)] = items[n][1][good]
                if good == "refined":
                    # Packet shells, propellant and tug oxygen are all lunar.
                    for way in ("burn", "catch"):
                        for g in sent:
                            surface[at(way, g, t)] = surface.get(at(way, g, t), 0.0) + gross[way] - 1.0
                    for g in sent:
                        orbit[at("catch", g, t)] = orbit.get(at("catch", g, t), 0.0) + (
                            gross["catch"] * tug.propellant_t_per_t * (arrive + a.miss_rate * a.chase_multiple))
                        k = at("burn", g, t)
                        orbit[k] = orbit.get(k, 0.0) + (
                            gross["burn"] * tug.propellant_t_per_t * a.miss_rate * a.chase_multiple)
                ub.append((orbit, 0.0))
            ub.append((surface, 0.0))
        # Assembly: machinery on the Moon, satellites at L1.
        row = {at("build", n, t): items[n][0] for n in items if n not in SATELLITES}
        row[at("day", "robot_yard", t)] = row[at("night", "robot_yard", t)] = -1.0
        ub.append((row, 0.0))
        yard = catalog["robot_yard"].output_t_per_t_year / a.yard_protection_multiple * dt
        row = {at("build", n, t): items[n][0] for n in SATELLITES}
        row[at("stock", "l1_yard", t)] = -yard
        ub.append((row, 0.0))
        row = {at("build", n, t): 1.0 for n in LIFTED}
        row[at("burn", "lifted", t)] = row[at("catch", "lifted", t)] = -arrive
        ub.append((row, 0.0))
        # Tugs stop packets that carry no arrival burn, and chase every miss.
        row = {at("stock", "tugs", t): -tug.catches_t_per_t_year * dt}
        for g in sent:
            row[at("catch", g, t)] = gross["catch"] * (arrive + a.miss_rate * a.chase_multiple)
            row[at("burn", g, t)] = gross["burn"] * a.miss_rate * a.chase_multiple
            if not a.tugs_catch_packets:
                high[at("catch", g, t)] = 0.0
        # The first tugs fly themselves in, so they may work in the step they arrive.
        row[at("build", "tugs", t)] = -tug.catches_t_per_t_year * dt
        ub.append((row, 0.0))
        row = {at("land", g, t): a.emleo_per_surface_t for g in TRADED}
        row.update({at("ship", g, t): a.emleo_per_l1_t for g in TRADED})
        ub.append((row, a.earth_emleo_t_per_year * dt if earth_supply else 0.0))
        high[at("stock", "beam_sats", t + 1)] = a.laser_cap_mw / a.laser_efficiency
        if now < driver_year - 1e-9:
            for g in sent:
                high[at("burn", g, t)] = high[at("catch", g, t)] = 0.0
        for n, year in zip(FABS, (a.machine_fab_year, a.compute_fab_year)):
            if now < year - 1e-9:
                high[at("build", n, t)] = 0.0
    if start is None:
        for n in (*SATELLITES, *LIFTED, *FABS, "driver"):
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
        return IndustryPlan(False, dt, driver_year, *({} for _ in range(8)))
    x = np.maximum(answer.x, 0.0)

    def group(kind: str, members, n: int = periods) -> dict[str, tuple[float, ...]]:
        return {m: tuple(float(x[at(kind, m, t)]) for t in range(n)) for m in members}

    return IndustryPlan(
        True, dt, driver_year, group("stock", stock_names, periods + 1), group("build", stock_names),
        group("land", TRADED), group("ship", TRADED), group("burn", sent), group("catch", sent),
        group("day", BUILDINGS), group("night", BUILDINGS),
    )


def packets(a: IndustryAssumptions, plan: IndustryPlan) -> tuple[float, ...]:
    """Tonnes leaving the driver each step, shells and propellant included."""
    burn, catch = payload_fraction(a, caught=False), payload_fraction(a, caught=True)
    steps = range(len(plan.built["compute"]))
    return tuple(sum(v[t] for v in plan.self_stopped.values()) / burn
                 + sum(v[t] for v in plan.tug_caught.values()) / catch for t in steps)


@lru_cache(maxsize=None)
def best_plan(a: IndustryAssumptions, *, horizon_years: float = 30.0,
              step_years: float = 0.5) -> IndustryPlan:
    """Best driver completion date: a coarse scan, then every half-year nearby."""
    def run(year: float) -> IndustryPlan:
        return solve_plan(a, driver_year=year, horizon_years=horizon_years, step_years=step_years)

    coarse = [run(float(y)) for y in (1, 2, 4, 8, 16)]
    top = max(coarse, key=lambda p: p.compute_mw_years)
    near = [run(top.driver_year + d) for d in (-0.5, 0.5)
            if 0.5 <= top.driver_year + d < horizon_years]
    return max((top, *near), key=lambda p: p.compute_mw_years)


def earth_built_rival_mw(a: IndustryAssumptions, horizon_years: float = 30.0,
                         step_years: float = 0.5) -> tuple[float, ...]:
    """Earth-made satellites in LEO bought with the same EMLEO on the same dates."""
    stock = (a.transport_capital_emleo_t + a.seed_t * a.emleo_per_surface_t) / a.compute_t_per_mw
    yearly = a.earth_emleo_t_per_year / a.compute_t_per_mw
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
    return solve_plan(a, earth_supply=False, driver_year=cut_year,
                      horizon_years=later_years, step_years=plan.step_years,
                      start=stocks, start_year=cut_year)
