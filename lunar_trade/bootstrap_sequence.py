"""What to build first on the Moon, starting from nothing.

Cargo, oxygen plants, aerobraking shuttles and a lunar tether compete for one
yearly launch budget from Earth. A linear program moves tonnes between six
places in half-year steps. Oxygen has no value of its own: it counts only when
an engine burns it in place of oxygen launched from Earth. The plan maximizes
cargo-years, meaning infrastructure landed times the years it has to work.

With ``allow_factories`` the Moon can also smelt bulk metal and shape it into
simple parts. Everything built there is a hybrid: lunar metal plus an Earth-made
share of electronics and precision parts (``chips``). ``infra`` is such hybrid
infrastructure, worth the same as landed cargo once in place.

Start dates of the tether and driver are scanned rather than optimized inside
the program, which keeps every solve linear.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from . import config

# HEO is a loose ellipse from low orbit out to L1's distance.
NODES = ("LEO", "GTO", "HEO", "L1", "LLO", "MOON")
VEHICLES = ("stage", "lander", "reusable_lander")
WEARS = (*VEHICLES, "shield", "tug")
FACTORIES = ("smelter", "solar_works", "workshop")
# Hybrid products and the share of each that comes from Earth. Authored: the Moon
# supplies structure, conductors and other bulk metal, Earth the rest.
MADE = {"plant": 0.50, "panel": 0.30, "smelter": 0.40, "solar_works": 0.50, "workshop": 0.50,
        "driver": 0.40, "infra": 0.30}
FROM_MOON = ("lox", "soil", "parts", "stage", "reusable_lander", "shield", "lh2", "tether")
BASIC = ("cargo", "plant", "lox", "lh2", "tether", "soil", "panel", "argon", *WEARS)
GOODS = (*BASIC, "chips", "metal", "parts", "driver", "infra", *FACTORIES)
THROWN = ("lox", "soil", "parts")
# Output per tonne a year at the study's own pace, and kWh per kg (Metzger et al.
# Table 2). The smelter includes its mine; the workshop includes assembly.
PACE = {"smelter": (8.93, 25.4), "solar_works": (10.3, 29.0), "workshop": (10.5, 10.3)}

# m/s and days away, one way. LEO legs come from vis-viva at 400 km; L1-LLO and
# LLO-surface are standard budget values. LEO-L1 and LEO-LLO include arrival.
_ROCKET = {
    ("LEO", "GTO"): (2_400, 3), ("GTO", "HEO"): (690, 7), ("LEO", "HEO"): (3_090, 7),
    ("HEO", "L1"): (680, 7), ("LEO", "L1"): (3_770, 7), ("HEO", "LLO"): (950, 7),
    ("LEO", "LLO"): (4_040, 7), ("L1", "LLO"): (640, 4), ("LLO", "MOON"): (1_870, 2),
}
ROCKET = {**_ROCKET, **{(b, a): v for (a, b), v in _ROCKET.items()}}
# Braking in Earth's air leaves only targeting and clean-up burns.
AERO = {("L1", "LEO"): (770, 12), ("LLO", "LEO"): (1_000, 12), ("HEO", "LEO"): (100, 8),
        ("HEO", "GTO"): (50, 5), ("GTO", "LEO"): (70, 5)}
# Tether: extra burn beyond the surface hop, days, momentum per tonne (LLO = 1).
SWING = {("LLO", "MOON"): (0, 2, 1.0), ("L1", "MOON"): (150, 5, 1.4)}
SWING.update({(b, a): v for (a, b), v in list(SWING.items())})
# Solar-electric tugs spiral, so they need more speed change than rockets: m/s, and
# the steps a trip may take. Zero means a short hop that repeats within a step.
SPIRAL = {("LEO", "L1"): (7_000, (1, 2, 4)), ("L1", "LEO"): (7_000, (1, 2, 4)),
          ("L1", "LLO"): (1_200, (0,)), ("LLO", "L1"): (1_200, (0,))}


@dataclass(frozen=True)
class TugPropellant:
    good: str              # what it burns: "argon" from Earth, "lox" or "metal" from the Moon
    isp_s: float
    efficiency: float      # electricity to jet
    metal_share: float = 1.0   # usable part of smelter output
    earth_gas: float = 0.0     # share of the flow that is gas from Earth, for the cathode


TUG_PROPELLANTS = {
    "argon, tested": TugPropellant("argon", 2_500.0, 0.50),
    "oxygen, tested": TugPropellant("lox", 2_874.0, 0.17),
    "oxygen, 2003 test": TugPropellant("lox", 1_000.0, 0.09),
    "oxygen, hoped": TugPropellant("lox", 2_874.0, 0.40),
    "magnesium, tested": TugPropellant("metal", 2_420.0, 0.21, 0.10),
    "magnesium, hoped": TugPropellant("metal", 2_420.0, 0.45, 0.10),
    "aluminum arc, tested small": TugPropellant("metal", 2_360.0, 0.10, 0.25),
}


@dataclass(frozen=True)
class BootstrapAssumptions:
    budget_start_t: float = 500.0          # to LEO per year
    budget_end_t: float = 3_000.0
    ramp_years: float = 6.0
    years: float = 15.0
    step_years: float = 0.5
    isp_s: float = 450.0                   # hydrogen and oxygen; hydrogen is always from Earth
    oxygen_share: float = 6.0 / 7.0
    stage_dry_per_propellant: float = 0.10
    lander_dry_per_propellant: float = 0.28        # used once
    reusable_lander_dry_per_propellant: float = 0.40
    lander_dry_per_landed: float = 0.10            # floor for small burns
    shield_fraction: float = 0.17                  # of mass entering the air
    wear_per_leg: float = 0.005
    # Published design: 10 t/y from 4.27 t of plant and 79.5 kW, 200 days a year.
    plant_yield: float = 4.68              # t oxygen per t of plant a year, in full sun
    oxygen_kwh_per_kg: float = 38.0
    panel_t_per_mw: float = 10.0
    panel_wear_per_year: float = 1.0 / 15.0
    moon_sun: float = 0.5                  # an equatorial plant stops at night
    plant_wear_per_year: float = 0.05
    soil_per_oxygen: float = 4.0           # only charged when soil is shipped off the Moon
    tether_hardware: float = 12.0          # Earth-made, per tonne of daily payload
    tether_total: float = 30.0             # with ballast, per tonne of daily payload
    tether_minimum_t: float = 60.0
    tether_days_per_year: float = 350.0
    tether_setup_steps: int = 1            # idle steps after the hardware arrives
    hop_m_s: float = 466.0
    plant_from: float = 0.0                # earliest year each may be used
    aero_from: float = 0.0
    allow_plant: bool = True
    allow_aero: bool = True
    allow_tether: bool = True
    allow_tether_l1: bool = True
    allow_l1_refining: bool = False
    # Electric tugs, off unless given a propellant
    tug: TugPropellant | None = None
    tug_t_per_mw: float = 20.0             # whole tug, empty
    tug_sun: float = 0.80                  # share of the time thrusting
    tug_tank_per_propellant: float = 0.10
    tug_wear_per_year: float = 0.10
    tug_wear_per_leg: float = 0.03         # includes panel damage in the radiation belts
    # Lunar factories and mass driver
    allow_factories: bool = False
    earth_share: float = 1.0               # scales every Earth-made share
    slowdown: float = 10.0                 # lunar machines against the study's design pace
    factory_wear_per_year: float = 1.0 / 15.0
    driver_t: float = 5_000.0
    driver_flow: float = 25.0              # t delivered a year per t of driver
    driver_kwh_per_kg: float = 1.35        # per kg delivered
    driver_metal: float = 0.12             # packet shell and fuel, per t delivered
    driver_oxygen: float = 0.11
    allow_panel_making: bool = True
    l1_demand_t_per_year: float = 0.0      # lunar metal parts that must leave the Moon
    l1_demand_from: float = 10.0
    l1_worth: float = 0.0                  # value of lunar-made infrastructure at L1; Moon = 1

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if isinstance(value, bool) or name == "tug" or name in ("plant_from", "aero_from", "tether_setup_steps", "l1_worth",
                                                   "l1_demand_t_per_year"):
                continue
            if not value > 0.0:
                raise ValueError(f"{name} must be positive")
        if self.shield_fraction >= 1.0 or self.moon_sun > 1.0:
            raise ValueError("shield_fraction and moon_sun are shares")

    def budget(self, year: float) -> float:
        grown = min(1.0, year / self.ramp_years)
        return self.budget_start_t + (self.budget_end_t - self.budget_start_t) * grown


@dataclass(frozen=True)
class BootstrapPlan:
    tether_year: float                        # inf without one
    cargo_years: float
    launched: dict[str, np.ndarray]           # tonnes to LEO per step
    landed_cargo: np.ndarray                  # tonnes on the Moon at the end of each step
    plant: np.ndarray                         # on the Moon
    plant_l1: np.ndarray
    oxygen: np.ndarray                        # made on the Moon per step
    oxygen_l1: np.ndarray
    tether: np.ndarray
    ballast: np.ndarray
    flows: dict[tuple[str, str, str, str], np.ndarray]   # kind, from, to, good
    burned_oxygen: dict[str, float]           # tonnes drawn at each place
    oxygen_value: dict[str, np.ndarray]       # tonnes of Earth launch one tonne is worth
    stocks: dict[tuple[str, str], np.ndarray]
    built: dict[str, np.ndarray]              # lunar-made tonnes per step, L1 infrastructure as infra_l1
    thrown: dict[str, np.ndarray]             # by mass driver


def _legs(a: BootstrapAssumptions, tether: bool):
    legs = [("rocket", p, q, dv, days, 0.0) for (p, q), (dv, days) in ROCKET.items()]
    if a.allow_aero:
        legs += [("aero", p, q, dv, days, 0.0) for (p, q), (dv, days) in AERO.items()]
    if tether:
        legs += [("tether", p, q, a.hop_m_s + extra, days, weight)
                 for (p, q), (extra, days, weight) in SWING.items()
                 if a.allow_tether_l1 or "L1" not in (p, q)]
    if a.tug:
        legs += [("tug", p, q, dv, late, 0.0) for (p, q), (dv, trips) in SPIRAL.items() for late in trips]
    return legs


def solve_sequence(a: BootstrapAssumptions, tether_step: int | None,
                   driver_step: int | None = None) -> BootstrapPlan | None:
    """Best plan if the tether first works in ``tether_step``; None if impossible."""
    dt, steps, legs = a.step_years, round(a.years / a.step_years), _legs(a, tether_step is not None)
    goods = GOODS if a.allow_factories else BASIC
    names = [("fly", i, g) for i in range(len(legs)) for g in goods]
    names += [("stock", g, n) for g in goods for n in NODES]
    names += [("launch", g, "LEO") for g in goods] + [("scrap", g, n) for g in WEARS for n in NODES]
    names += [("make", "MOON", ""), ("make", "L1", ""), ("dig", "", "")]
    if a.allow_factories:
        names += [("run", f, "") for f in FACTORIES]
        names += [("build", m, "MOON") for m in MADE] + [("build", "infra", "L1")]
        names += [("throw", g, "") for g in THROWN]
    offset, width = {n: k for k, n in enumerate(names)}, len(names)

    def at(t: int, *name) -> int:
        return t * width + offset[name]

    high = np.full(width * steps, np.inf)
    cost = np.zeros(width * steps)
    ub, eq = [], []
    dry = {"stage": a.stage_dry_per_propellant, "lander": a.lander_dry_per_propellant,
           "reusable_lander": a.reusable_lander_dry_per_propellant}
    wear = {"tug": a.tug_wear_per_year, "plant": a.plant_wear_per_year, "panel": a.panel_wear_per_year,
            **dict.fromkeys(FACTORIES, a.factory_wear_per_year)}
    made = {item: min(0.95, share * a.earth_share) for item, share in MADE.items()}
    if a.tug and a.tug.good == "metal" and not a.allow_factories:
        raise ValueError("metal propellant needs a smelter")
    budget_rows, oxygen_rows, arriving = [], {}, []
    for t in range(steps):
        year = t * dt
        cost[at(t, "stock", "cargo", "MOON")] = -dt
        high[at(t, "launch", "soil", "LEO")] = 0.0
        if a.allow_factories:
            cost[at(t, "stock", "infra", "MOON")] = -dt
            cost[at(t, "stock", "infra", "L1")] = -dt * a.l1_worth
            for g in ("metal", "parts", "infra"):
                high[at(t, "launch", g, "LEO")] = 0.0
        budget_rows.append(len(ub))
        ub.append(({at(t, "launch", g, "LEO"): 1.0 for g in goods}, a.budget(year) * dt))
        # Mass balance: end stock + sent - received - start stock = 0.
        balance = {(g, n): {at(t, "stock", g, n): 1.0} for g in goods for n in NODES}

        def add(good: str, node: str, column: int, value: float) -> None:
            balance[good, node][column] = balance[good, node].get(column, 0.0) + value

        for g in goods:
            add(g, "LEO", at(t, "launch", g, "LEO"), -1.0)
            for n in NODES if t else ():
                add(g, n, at(t - 1, "stock", g, n),
                    -(1.0 - wear.get(g, 0.0) * dt) if g == "tug" or n in ("MOON", "L1") else -1.0)
        for due, g, n, k, value in arriving:     # slow freight sent earlier
            if due == t:
                add(g, n, k, value)
        busy: dict[str, dict[int, float]] = {v: {} for v in WEARS if v != "tug"}
        thrust: dict[tuple[str, str], dict[int, float]] = {}
        hops: dict[int, float] = {}
        work = 8_766.0 * dt * a.tug_sun / a.tug_t_per_mw     # MWh a tonne of tug makes in a step
        momentum, down, lift = {}, {}, {}
        for i, (kind, p, q, dv, days, weight) in enumerate(legs):
            exhaust = (a.tug.isp_s if kind == "tug" else a.isp_s) * config.STANDARD_GRAVITY_M_S2
            burn = math.exp(dv / exhaust) - 1.0
            if kind == "tug":
                # MWh of sunlight-made power per tonne arriving.
                power = burn * exhaust ** 2 / 2.0 / a.tug.efficiency / 3.6e6
                hold = {}
                for g in goods:
                    k = at(t, "fly", i, g)
                    add(g, p, k, 1.0)
                    worn = a.tug_wear_per_leg if g == "tug" else a.wear_per_leg if g in WEARS else 0.0
                    if days:
                        arriving.append((t + days, g, q, k, (worn + (a.tug_wear_per_year * dt * days if g == "tug" else 0.0)) - 1.0))
                    else:
                        add(g, q, k, worn - 1.0)
                    add(a.tug.good, p, k, burn * (1.0 - a.tug.earth_gas))
                    if a.tug.earth_gas:
                        add("argon", p, k, burn * a.tug.earth_gas)
                    if days:
                        thrust.setdefault((p, q), {})[k] = power - (days * work if g == "tug" else 0.0)
                    else:
                        hops[k] = power
                    hold[k] = burn * a.tug_tank_per_propellant
                    if g in ("soil", "infra") or t + days >= steps:
                        high[k] = 0.0
                hold[at(t, "fly", i, "tug")] -= 1.0
                ub.append((hold, 0.0))
                continue
            surface = "MOON" in (p, q)
            tank, floor, cover = {}, {}, {}
            for g in goods:
                k = at(t, "fly", i, g)
                add(g, p, k, 1.0)
                if not (g == "lander" and q == "MOON"):          # that one is spent
                    add(g, q, k, -(1.0 - a.wear_per_leg) if g in WEARS else -1.0)
                add("lox", p, k, burn * a.oxygen_share)
                add("lh2", p, k, burn * (1.0 - a.oxygen_share))
                tank[k], floor[k], cover[k] = burn, a.lander_dry_per_landed, a.shield_fraction
                if g in busy:
                    busy[g][k] = days
                if kind == "tether":
                    momentum[k] = weight if q == "MOON" else -weight
                    (down if q == "MOON" else lift)[k] = 1.0
                off_moon = p == "MOON" and (q == "LLO" or (q == "L1" and a.allow_l1_refining))
                if ((g == "soil" and not off_moon) or (p == "MOON" and g not in FROM_MOON and not (g == "metal" and a.tug and a.tug.good == "metal"))
                        or g == "infra" or (g in ("tug", "argon") and a.tug is None) or (g == "tug" and surface)
                        or (p == "LLO" and g == "tether")      # once built it stays
                        or (kind == "aero" and year < a.aero_from - 1e-9)
                        or (kind == "tether" and t < tether_step)):
                    high[k] = 0.0
            for v in VEHICLES:
                k = at(t, "fly", i, v)
                if surface == (v != "stage"):
                    tank[k] -= 1.0 / dry[v]
                    floor[k] -= 1.0
                elif surface:
                    high[k] = 0.0
            ub.append((tank, 0.0))
            if surface:
                ub.append((floor, 0.0))
            if kind == "aero":
                cover[at(t, "fly", i, "shield")] -= 1.0
                ub.append((cover, 0.0))
        for v, row in busy.items():         # a vehicle can only fly so often
            for n in NODES:
                add(v, n, at(t, "scrap", v, n), 1.0)
                if t:
                    row[at(t - 1, "stock", v, n)] = -365.25 * dt
            row[at(t, "launch", v, "LEO")] = -365.25 * dt
            ub.append((row, 0.0))
        for n in NODES:
            add("tug", n, at(t, "scrap", "tug", n), 1.0)
        if a.tug:
            # Each long trip is powered only by the tugs making it, for as long as it
            # takes. Short hops use the tugs still near the Moon at the end of the step.
            ub.extend((row, 0.0) for row in thrust.values())
            for n in ("L1", "LLO"):
                hops[at(t, "stock", "tug", n)] = -work
            ub.append((hops, 0.0))
            if a.tug.good == "metal":
                leaving = {at(t, "fly", i, "metal"): 1.0 for i, leg in enumerate(legs) if leg[1] == "MOON"}
                ub.append(({**leaving, at(t, "run", "smelter", ""): -a.tug.metal_share}, 0.0))
        else:
            high[at(t, "launch", "tug", "LEO")] = high[at(t, "launch", "argon", "LEO")] = 0.0
        add("soil", "MOON", at(t, "dig", "", ""), -1.0)
        load = {"MOON": {}, "L1": {}}
        for n, sun in (("MOON", a.moon_sun), ("L1", 1.0)):
            k = at(t, "make", n, "")
            add("lox", n, k, -1.0)
            load[n][k] = a.oxygen_kwh_per_kg
            if n == "L1":
                add("soil", n, k, a.soil_per_oxygen)
            if not t or (n == "L1" and not a.allow_l1_refining):
                high[k] = 0.0
            else:                           # plants work from the step after they arrive
                ub.append(({k: 1.0, at(t - 1, "stock", "plant", n): -a.plant_yield * sun * dt}, 0.0))
        if a.allow_factories:
            for f in FACTORIES:
                k = at(t, "run", f, "")
                load["MOON"][k] = PACE[f][1]
                if t:
                    ub.append(({k: 1.0, at(t - 1, "stock", f, "MOON"): -PACE[f][0] / a.slowdown * dt}, 0.0))
                else:
                    high[k] = 0.0
            add("metal", "MOON", at(t, "run", "smelter", ""), -1.0)
            add("metal", "MOON", at(t, "run", "workshop", ""), 1.0)
            add("parts", "MOON", at(t, "run", "workshop", ""), -1.0)
            add("metal", "MOON", at(t, "run", "solar_works", ""), 1.0)
            for item, share in made.items():
                for n in ("MOON", "L1") if item == "infra" else ("MOON",):
                    k = at(t, "build", item, n)
                    add(item, n, k, -1.0)
                    add("chips", n, k, share)
                    if item != "panel":
                        add("parts", n, k, 1.0 - share)
            cells = {at(t, "build", "panel", "MOON"): 1.0 - made["panel"], at(t, "run", "solar_works", ""): -1.0}
            ub.append((cells, 0.0))
            if not a.allow_panel_making:
                high[at(t, "build", "panel", "MOON")] = 0.0
            for g in THROWN:
                k = at(t, "throw", g, "")
                add(g, "MOON", k, 1.0)
                add(g, "L1", k, -1.0)
                add("metal", "MOON", k, a.driver_metal)
                add("lox", "MOON", k, a.driver_oxygen)
                load["MOON"][k] = a.driver_kwh_per_kg
                if driver_step is None or t < driver_step:
                    high[k] = 0.0
            if driver_step is not None and t >= driver_step:
                if not t:
                    return None
                ready = at(t - 1, "stock", "driver", "MOON")
                ub.append(({ready: -1.0}, -a.driver_t))
                ub.append(({**{at(t, "throw", g, ""): 1.0 for g in THROWN}, ready: -a.driver_flow * dt}, 0.0))
            if a.l1_demand_t_per_year and year >= a.l1_demand_from - 1e-9:
                sent = {at(t, "fly", i, "parts"): -1.0 for i, leg in enumerate(legs) if leg[1] == "MOON"}
                ub.append(({at(t, "throw", "parts", ""): -1.0, **sent}, -a.l1_demand_t_per_year * dt))
        for n, sun in (("MOON", a.moon_sun), ("L1", 1.0)):
            if t:                           # MWh from a tonne of panels over the step
                load[n][at(t - 1, "stock", "panel", n)] = -8_766.0 * sun * dt / a.panel_t_per_mw
            ub.append((load[n], 0.0))
        if not a.allow_plant or year < a.plant_from - 1e-9:
            high[at(t, "launch", "plant", "LEO")] = 0.0
        if tether_step is None:
            high[at(t, "launch", "tether", "LEO")] = 0.0
        elif t >= tether_step:
            eq.append((momentum, 0.0))      # soil or oxygen must go up as cargo comes down
            before = t - 1 - a.tether_setup_steps
            if before < 0:
                return None
            hardware, days_open = at(before, "stock", "tether", "LLO"), a.tether_days_per_year * dt
            ub.append(({hardware: -1.0}, -a.tether_minimum_t))
            for way in (down, lift):
                ub.append(({**way, hardware: -days_open / a.tether_hardware}, 0.0))
                ub.append(({**way, hardware: -days_open / a.tether_total,
                            at(t - 1, "stock", "soil", "LLO"): -days_open / a.tether_total}, 0.0))
        for (g, n), row in balance.items():
            if g == "lox":
                oxygen_rows[t, n] = len(eq)
            eq.append((row, 0.0))

    def sparse(rows):
        value, i, k = zip(*((v, i, k) for i, (row, _) in enumerate(rows) for k, v in row.items() if v))
        return coo_matrix((value, (i, k)), shape=(len(rows), width * steps)).tocsr(), [b for _, b in rows]

    a_ub, b_ub = sparse(ub)
    a_eq, b_eq = sparse(eq)
    answer = linprog(cost, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq,
                     bounds=np.column_stack((np.zeros_like(high), high)), method="highs")
    if answer.status not in (0, 2):         # the simplex sometimes stalls
        answer = linprog(cost, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq,
                         bounds=np.column_stack((np.zeros_like(high), high)), method="highs-ipm")
    if answer.status == 2:
        return None
    if answer.status:
        raise RuntimeError(f"bootstrap plan did not solve: {answer.message}")
    x = np.maximum(answer.x, 0.0)

    def series(*name) -> np.ndarray:
        return np.array([x[at(t, *name)] for t in range(steps)]) if name in offset else np.zeros(steps)

    flows = {}
    for i, leg in enumerate(legs):          # trips of different lengths share a key
        for g in GOODS:
            flows[(*leg[:3], g)] = flows.get((*leg[:3], g), 0.0) + series("fly", i, g)
    burned = dict.fromkeys(NODES, 0.0)
    for kind, p, q, dv in dict.fromkeys(leg[:4] for leg in legs):
        if kind == "tug":
            if a.tug.good == "lox":
                burned[p] += (1.0 - a.tug.earth_gas) * (math.exp(dv / (a.tug.isp_s * config.STANDARD_GRAVITY_M_S2)) - 1.0) * sum(
                    flows[kind, p, q, g].sum() for g in GOODS)
            continue
        burn = math.exp(dv / (a.isp_s * config.STANDARD_GRAVITY_M_S2)) - 1.0
        burned[p] += burn * a.oxygen_share * sum(flows[kind, p, q, g].sum() for g in GOODS)
    price = np.array([-answer.ineqlin.marginals[r] for r in budget_rows])
    value = {n: np.array([-answer.eqlin.marginals[oxygen_rows[t, n]] for t in range(steps)])
             / np.maximum(price, 1e-12) for n in NODES}
    return BootstrapPlan(
        math.inf if tether_step is None else tether_step * dt, -float(answer.fun),
        {g: series("launch", g, "LEO") for g in GOODS}, series("stock", "cargo", "MOON"),
        series("stock", "plant", "MOON"), series("stock", "plant", "L1"), series("make", "MOON", ""),
        series("make", "L1", ""), series("stock", "tether", "LLO"), series("stock", "soil", "LLO"),
        flows, burned, value, {(g, n): series("stock", g, n) for g in GOODS for n in NODES},
        {**{m: series("build", m, "MOON") for m in MADE}, "infra_l1": series("build", "infra", "L1")},
        {g: series("throw", g, "") for g in THROWN})


def best_sequence(a: BootstrapAssumptions, *, tether_from: float = 0.0) -> BootstrapPlan:
    """Best over tether start dates: a coarse scan, then walk to the best half-year."""
    plans = {None: solve_sequence(a, None)}
    if a.allow_tether:
        steps = round(a.years / a.step_years)
        first = max(a.tether_setup_steps + 1, round(tether_from / a.step_years))
        def attempt(t):
            if t not in plans and first <= t < steps:
                plans[t] = solve_sequence(a, t)
        for t in (first, first + 2, first + 5, first + 9, first + 16):
            attempt(t)
        best = max((t for t in plans if plans[t]), key=lambda t: plans[t].cargo_years, default=None)
        for move in (-1, 1) if best is not None else ():
            t = best + move
            attempt(t)
            while plans.get(t) and plans[t].cargo_years > plans[t - move].cargo_years:
                t += move
                attempt(t)
    return max((p for p in plans.values() if p), key=lambda p: p.cargo_years)
