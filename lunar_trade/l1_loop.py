"""Lunar-material -> L1 compute and power -> lunar industry growth screen.

Annual stock-and-flow screen, not a trajectory, factory, or cost model. Masses
are metric tonnes, power is MW, and rates are per year unless a name says
otherwise. Defaults are authored planning values unless SOURCES.md
names an anchor.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math

from . import config
from .network import mass_driver_metrics
from .network_models import NetworkScenario

HOURS_PER_YEAR = 8_760.0
EARTH_MOON_DISTANCE_KM = 384_400.0
EARTH_MOON_MASS_PARAMETER = 0.01215058
EARTH_MOON_MU_KM3_S2 = 403_503.2355
NIGHT_OPTIONS = ("idle", "beam", "fission", "battery")


@dataclass(frozen=True)
class L1LoopAssumptions:
    # Earth supply
    earth_imports_t_per_year: float = 5_000.0
    seed_industry_t: float = 5_000.0
    # Recurring and initial EMLEO follow the lifecycle row "reusable lander +
    # lunar LOX at LEO" (948/500 t/y; 1,469 t scaled linearly tenfold).
    emleo_per_surface_t: float = 1.896
    emleo_per_l1_t: float = 2.49
    transport_capital_emleo_t: float = 14_690.0
    earth_launch_payload_t: float = 100.0
    # Surface industry
    output_t_per_industry_t_year: float = 2.0
    manufacturing_kwh_per_kg: float = 50.0
    industry_import_fraction: float = 0.10
    industry_life_years: float = 15.0
    solar_t_per_mw: float = 10.0
    sunlit_fraction: float = 0.50
    night_duration_h: float = 354.0
    # Night power
    battery_wh_per_kg: float = 250.0
    battery_round_trip_efficiency: float = 0.90
    fission_t_per_mw: float = 250.0
    beam_orbital_t_per_mw_electric: float = 20.0
    laser_efficiency: float = 0.40
    beam_capture_efficiency: float = 0.90
    receiver_efficiency: float = 0.50
    night_hardware_import_fraction: float = 0.10
    laser_wavelength_m: float = 1.07e-6
    laser_aperture_m: float = 1.0
    # Mass driver and L1 transfer
    driver_mass_t: float = 5_000.0
    packet_mass_t: float = 1.0
    l1_insertion_and_correction_dv_m_s: float = 150.0
    # Compute satellites
    compute_t_per_mw: float = 40.0
    compute_import_fraction: float = 0.05
    compute_life_years: float = 7.0

    def __post_init__(self) -> None:
        for name in (
            "earth_imports_t_per_year", "seed_industry_t", "output_t_per_industry_t_year",
            "manufacturing_kwh_per_kg", "industry_life_years", "compute_life_years",
            "compute_t_per_mw", "beam_orbital_t_per_mw_electric", "battery_wh_per_kg",
            "earth_launch_payload_t", "packet_mass_t", "laser_aperture_m",
        ):
            if not getattr(self, name) > 0.0:
                raise ValueError(f"{name} must be positive")
        for name in (
            "industry_import_fraction", "night_hardware_import_fraction",
            "compute_import_fraction", "sunlit_fraction", "laser_efficiency",
            "beam_capture_efficiency", "receiver_efficiency",
            "battery_round_trip_efficiency",
        ):
            if not 0.0 < getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be in (0, 1]")
        if self.l1_insertion_and_correction_dv_m_s < 0.0:
            raise ValueError("L1 delta-v cannot be negative")
        if packet_payload_fraction(self) <= 0.0:
            raise ValueError("packet has no payload left after propellant and hardware")

    @property
    def beam_efficiency(self) -> float:
        return self.laser_efficiency * self.beam_capture_efficiency * self.receiver_efficiency

    @property
    def load_mw_per_industry_t(self) -> float:
        """Electrical load of one tonne of industry while it is running."""
        return self.output_t_per_industry_t_year * self.manufacturing_kwh_per_kg / HOURS_PER_YEAR


# --- L1 geometry -----------------------------------------------------------

def l1_distance_from_moon_km() -> float:
    """Solve the collinear equilibrium between Earth and Moon by bisection."""
    mu = EARTH_MOON_MASS_PARAMETER

    def force(g: float) -> float:
        x = 1.0 - mu - g
        return x - (1.0 - mu) / (1.0 - g) ** 2 + mu / g**2

    low, high = 0.05, 0.5
    for _ in range(80):
        mid = 0.5 * (low + high)
        if force(mid) > 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high) * EARTH_MOON_DISTANCE_KM


def minimum_l1_launch_speed_km_s() -> float:
    """Near-side surface speed whose Jacobi energy just opens the L1 gateway.

    An energy floor in the rotating frame. It does not show that a horizontal
    rail at a particular site has a trajectory that arrives there.
    """
    mu = EARTH_MOON_MASS_PARAMETER

    def omega(x: float) -> float:
        return 0.5 * x * x + (1.0 - mu) / abs(x + mu) + mu / abs(x - 1.0 + mu)

    gamma = l1_distance_from_moon_km() / EARTH_MOON_DISTANCE_KM
    surface = config.MOON_RADIUS_KM / EARTH_MOON_DISTANCE_KM
    speed_squared = 2.0 * (omega(1.0 - mu - surface) - omega(1.0 - mu - gamma))
    return math.sqrt(speed_squared * EARTH_MOON_MU_KM3_S2 / EARTH_MOON_DISTANCE_KM)


def diffraction_spot_m(wavelength_m: float, range_m: float, aperture_m: float) -> float:
    """First-null (Airy) diameter, ignoring pointing jitter and beam quality."""
    return 2.44 * wavelength_m * range_m / aperture_m


def packet_payload_fraction(a: L1LoopAssumptions) -> float:
    final = math.exp(
        -a.l1_insertion_and_correction_dv_m_s
        / (config.PACKET_ISP_S * config.STANDARD_GRAVITY_M_S2)
    )
    return final - config.PACKET_FIXED_HARDWARE_FRACTION


# --- Night power -----------------------------------------------------------

@dataclass(frozen=True)
class NightPowerOption:
    name: str
    hardware_t_per_mw: float
    note: str


def night_power_options(a: L1LoopAssumptions) -> tuple[NightPowerOption, ...]:
    """Mass needed to recover the output lost at night by one MW of industry.

    ``idle`` recovers it by building extra daytime industry and solar instead.
    """
    dark_to_sunlit = (1.0 - a.sunlit_fraction) / a.sunlit_fraction
    idle = dark_to_sunlit * (1.0 / a.load_mw_per_industry_t + a.solar_t_per_mw)
    battery = (
        a.night_duration_h * 1_000.0 / a.battery_wh_per_kg
        + dark_to_sunlit / a.battery_round_trip_efficiency * a.solar_t_per_mw
    )
    beam = a.beam_orbital_t_per_mw_electric / a.beam_efficiency
    return (
        NightPowerOption("idle", idle, "extra daytime industry and solar"),
        NightPowerOption("beam", beam, "L1 satellites; existing solar panels receive"),
        NightPowerOption("fission", a.fission_t_per_mw, "surface reactors"),
        NightPowerOption("battery", battery, "storage plus charging solar"),
    )


def beam_break_even_orbital_t_per_mw(a: L1LoopAssumptions) -> float:
    """Beam-satellite mass per orbital MW at which beaming ties with idling."""
    idle = night_power_options(a)[0].hardware_t_per_mw
    return idle * a.beam_efficiency


# --- Growth simulation -----------------------------------------------------

@dataclass(frozen=True)
class LoopYear:
    year: float
    industry_t: float
    night_covered_industry_t: float
    compute_mw: float
    cumulative_imports_t: float
    cumulative_emleo_t: float
    cumulative_surplus_goods_t: float
    phase: str
    limit: str


@dataclass(frozen=True)
class LoopResult:
    night_option: str
    grow_years: float
    history: tuple[LoopYear, ...]
    peak_l1_launch_t_per_year: float
    max_import_balance_error_t: float

    @property
    def final(self) -> LoopYear:
        return self.history[-1]


def _build(goods: float, imports: float, goods_per: float, imports_per: float):
    """Units of lunar-made product possible, and which input ran out."""
    by_goods = goods / goods_per if goods_per > 0.0 else math.inf
    by_imports = imports / imports_per if imports_per > 0.0 else math.inf
    return (by_goods, "lunar output") if by_goods <= by_imports else (by_imports, "Earth imports")


def simulate_loop(
    a: L1LoopAssumptions,
    *,
    night_option: str = "idle",
    grow_years: float = 10.0,
    horizon_years: float = 30.0,
    step_years: float = 0.1,
) -> LoopResult:
    """Seed -> mass driver -> grow industry -> export compute to L1.

    Imports are a fixed annual tonnage from year 0. The seed is charged as
    additional imports. Imports left after lunar goods run out buy complete
    Earth-made hardware; lunar goods left after imports run out are reported
    as surplus and receive no credit.
    """
    if night_option not in NIGHT_OPTIONS:
        raise ValueError(f"unknown night option: {night_option}")
    if step_years <= 0.0 or horizon_years <= 0.0 or grow_years < 0.0:
        raise ValueError("times must be positive")

    options = {o.name: o.hardware_t_per_mw for o in night_power_options(a)}
    base_t = 1.0 + a.load_mw_per_industry_t * a.solar_t_per_mw
    night_t = 0.0 if night_option == "idle" else a.load_mw_per_industry_t * options[night_option]
    payload = packet_payload_fraction(a)
    launched = night_option == "beam"
    night_goods = night_t * (1.0 - a.night_hardware_import_fraction) / (payload if launched else 1.0)
    bundle_goods = base_t * (1.0 - a.industry_import_fraction) + night_goods
    bundle_imports = base_t * a.industry_import_fraction + night_t * a.night_hardware_import_fraction
    # Imported beam hardware and compute parts fly directly to L1.
    bundle_l1_imports = night_t * a.night_hardware_import_fraction if launched else 0.0
    compute_goods = a.compute_t_per_mw * (1.0 - a.compute_import_fraction) / payload
    compute_imports = a.compute_t_per_mw * a.compute_import_fraction

    steps = round(horizon_years / step_years)
    industry, covered, compute, driver = a.seed_industry_t, 0.0, 0.0, 0.0
    seed_mass = a.seed_industry_t * base_t
    used, surplus = seed_mass, 0.0
    emleo = a.transport_capital_emleo_t + seed_mass * a.emleo_per_surface_t
    peak_launch, worst_balance = 0.0, 0.0
    history = [LoopYear(0.0, industry, covered, compute, used, emleo, surplus, "seed", "none")]

    for index in range(steps):
        now = index * step_years
        goods = step_years * a.output_t_per_industry_t_year * (
            industry * a.sunlit_fraction + covered * (1.0 - a.sunlit_fraction)
        )
        imports = step_years * a.earth_imports_t_per_year
        surface_used = l1_used = launch = 0.0
        lost = industry * step_years / a.industry_life_years
        lost_covered = covered * step_years / a.industry_life_years
        industry -= lost
        covered -= lost_covered
        compute -= compute * step_years / a.compute_life_years
        limit = "none"

        def add_industry(maximum: float) -> None:
            nonlocal goods, imports, industry, covered, surface_used, l1_used, launch, limit
            units, why = _build(goods, imports, bundle_goods, bundle_imports)
            if units < maximum:
                limit = why
            units = min(units, maximum)
            goods -= units * bundle_goods
            imports -= units * bundle_imports
            l1_used += units * bundle_l1_imports
            surface_used += units * (bundle_imports - bundle_l1_imports)
            launch += units * night_goods if launched else 0.0
            industry += units
            covered += units if night_option != "idle" else 0.0
            # Whole Earth-made industry with any imports that remain.
            whole = min(imports / base_t, maximum - units)
            imports -= whole * base_t
            surface_used += whole * base_t
            industry += whole

        if driver < a.driver_mass_t:
            phase = "driver"
            share = a.industry_import_fraction
            units, limit = _build(goods, imports, 1.0 - share, share)
            units = min(units, a.driver_mass_t - driver)
            goods -= units * (1.0 - share)
            imports -= units * share
            whole = min(imports, a.driver_mass_t - driver - units)
            imports -= whole
            surface_used += units * share + whole
            driver += units + whole
            if imports > 1e-9:  # the driver finished part-way through this step
                add_industry(math.inf)
        elif now < grow_years - 1e-9:
            phase = "grow"
            add_industry(math.inf)
        else:
            phase = "export"
            add_industry(lost)
            units, limit = _build(goods, imports, compute_goods, compute_imports)
            goods -= units * compute_goods
            imports -= units * compute_imports
            launch += units * compute_goods
            l1_used += units * compute_imports
            whole = imports / a.compute_t_per_mw
            l1_used += imports
            imports = 0.0
            compute += units + whole

        spent = surface_used + l1_used
        worst_balance = max(
            worst_balance, abs(spent + imports - step_years * a.earth_imports_t_per_year)
        )
        used += spent
        emleo += surface_used * a.emleo_per_surface_t + l1_used * a.emleo_per_l1_t
        surplus += goods
        peak_launch = max(peak_launch, launch / step_years)
        history.append(
            LoopYear((index + 1) * step_years, industry, covered, compute, used, emleo,
                     surplus, phase, limit)
        )
    return LoopResult(night_option, grow_years, tuple(history), peak_launch, worst_balance)


def best_loop(a: L1LoopAssumptions, *, night_option: str, horizon_years: float = 30.0,
              step_years: float = 0.1) -> LoopResult:
    """Choose the growth period with most compute at the horizon.

    Whole years first, then every simulation step within a year either side.
    """
    def run(years: float) -> LoopResult:
        return simulate_loop(a, night_option=night_option, grow_years=years,
                             horizon_years=horizon_years, step_years=step_years)

    def score(result: LoopResult) -> float:
        return result.final.compute_mw

    coarse = max((run(float(y)) for y in range(int(horizon_years))), key=score)
    offsets = range(-round(1.0 / step_years), round(1.0 / step_years) + 1)
    fine = (coarse.grow_years + k * step_years for k in offsets)
    return max((run(y) for y in fine if 0.0 <= y < horizon_years), key=score)


def initial_doubling_time_years(a: L1LoopAssumptions) -> float:
    """Industry doubling time while lunar output, not imports, sets the pace."""
    base = 1.0 + a.load_mw_per_industry_t * a.solar_t_per_mw
    rate = (
        a.output_t_per_industry_t_year * a.sunlit_fraction
        / (base * (1.0 - a.industry_import_fraction))
        - 1.0 / a.industry_life_years
    )
    return math.log(2.0) / rate if rate > 0.0 else math.inf


def earth_built_rival_mw(a: L1LoopAssumptions, result: LoopResult, *,
                         emleo_per_t: float = 1.0) -> tuple[float, ...]:
    """Compute alive each step if the loop's EMLEO launched Earth-made satellites.

    The rival spends the identical EMLEO on the identical dates. A factor of
    1.0 leaves the satellites in LEO, which is the strongest rival by mass.
    """
    stock = result.history[0].cumulative_emleo_t / emleo_per_t / a.compute_t_per_mw
    rows = [stock]
    for before, after in zip(result.history, result.history[1:]):
        step = after.year - before.year
        launched = after.cumulative_emleo_t - before.cumulative_emleo_t
        stock += launched / emleo_per_t / a.compute_t_per_mw - stock * step / a.compute_life_years
        rows.append(stock)
    return tuple(rows)


def overtake_year(a: L1LoopAssumptions, result: LoopResult) -> float:
    """First year after which the loop always holds more compute than the rival."""
    answer = math.inf
    for row, rival in reversed(list(zip(result.history, earth_built_rival_mw(a, result)))):
        if row.compute_mw <= rival:
            break
        answer = row.year
    return answer


def import_limited_compute_ceiling_mw(a: L1LoopAssumptions) -> float:
    """Steady compute stock if every imported tonne were chips and other vitamins."""
    per_mw = a.compute_t_per_mw * a.compute_import_fraction
    return a.earth_imports_t_per_year / per_mw * a.compute_life_years


def driver_check(a: L1LoopAssumptions, launch_t_per_year: float):
    """Reuse the repository launcher surrogate at the L1 energy-floor speed."""
    return mass_driver_metrics(
        minimum_l1_launch_speed_km_s(), launch_t_per_year, a.packet_mass_t, NetworkScenario()
    )


SENSITIVITY_RANGES: dict[str, tuple[float, float]] = {
    "earth_imports_t_per_year": (500.0, 20_000.0),
    "seed_industry_t": (1_000.0, 20_000.0),
    "output_t_per_industry_t_year": (0.5, 5.0),
    "manufacturing_kwh_per_kg": (25.0, 200.0),
    "industry_import_fraction": (0.02, 0.30),
    "industry_life_years": (7.0, 25.0),
    "sunlit_fraction": (0.40, 0.80),
    "beam_orbital_t_per_mw_electric": (10.0, 40.0),
    "laser_efficiency": (0.25, 0.60),
    "night_hardware_import_fraction": (0.05, 0.30),
    "driver_mass_t": (1_000.0, 20_000.0),
    "l1_insertion_and_correction_dv_m_s": (50.0, 700.0),
    "compute_t_per_mw": (10.0, 59.0),
    "compute_import_fraction": (0.01, 0.30),
    "compute_life_years": (4.0, 12.0),
}


def with_value(a: L1LoopAssumptions, name: str, value: float) -> L1LoopAssumptions:
    """Change one input; transport-fleet capital follows the import rate."""
    if name == "earth_imports_t_per_year":
        scale = value / a.earth_imports_t_per_year
        return replace(a, earth_imports_t_per_year=value,
                       transport_capital_emleo_t=a.transport_capital_emleo_t * scale)
    return replace(a, **{name: value})
