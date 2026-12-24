"""How much of a laser beam from L1 would reach people, aircraft and satellites.

Line-by-line vertical absorption with HITRAN lines, Voigt shapes and a
simplified standard atmosphere. Clear air only: no clouds, dust, scattering,
line mixing or continuum. Every omission removes light, except that HITRAN
pressure shifts are included at a fixed sea-level coefficient.
"""

from __future__ import annotations

from dataclasses import dataclass
import http.client
import math
from pathlib import Path
import urllib.request

import numpy as np
from scipy.special import wofz

BOLTZMANN = 1.380649e-23
LIGHT_KM_S = 299_792.458
SECOND_RADIATION_CM_K = 1.4387769
REFERENCE_K = 296.0
SUNLIGHT_W_M2 = 1361.0
SPEED_OF_LIGHT_M_S = 2.99792458e8

# name: HITRAN global isotopologue id, wavenumber range (1/cm), kg/mol, dry-air mole fraction
GASES = {
    "o2": (36, 12_950, 13_200, 0.03199, 0.2095),
    "co2": (7, 2_280, 2_400, 0.04399, 420e-6),
    "h2o": (1, 5_250, 5_450, 0.01801, None),
}


@dataclass(frozen=True)
class Lines:
    centre: np.ndarray        # 1/cm
    strength: np.ndarray      # cm/molecule at 296 K
    width: np.ndarray         # air half width, 1/cm/atm
    lower_energy: np.ndarray  # 1/cm
    width_power: np.ndarray
    shift: np.ndarray         # 1/cm/atm
    molar_mass: float


def parse_lines(text: str, molar_mass: float) -> Lines:
    """Read the 160-character HITRAN format."""
    rows = [r for r in text.splitlines() if len(r) >= 67]
    def column(a: int, b: int) -> np.ndarray:
        return np.array([float(r[a:b]) for r in rows])
    return Lines(column(3, 15), column(15, 25), column(35, 40), column(45, 55),
                 column(55, 59), column(59, 67), molar_mass)


def load_lines(gas: str, directory: Path | None = None) -> Lines:
    """Read cached HITRAN lines, downloading them once if needed."""
    iso, low, high, mass, _ = GASES[gas]
    folder = directory or Path(__file__).resolve().parents[1] / "data" / "hitran"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{gas}.par"
    if not path.exists() or not path.stat().st_size:
        url = f"https://hitran.org/lbl/api?iso_ids_list={iso}&numin={low}&numax={high}"
        with urllib.request.urlopen(url, timeout=120) as reply:
            try:
                raw = reply.read()
            except http.client.IncompleteRead as short:
                # The server counts CRLF line ends but sends LF, so the stated
                # length is one byte per line too long. Checked just below.
                raw = short.partial
        rows = raw.decode("ascii").splitlines()
        if not rows or any(len(r) != 160 for r in rows):
            raise RuntimeError(f"HITRAN returned an incomplete table for {gas}")
        path.write_text("\n".join(rows) + "\n", encoding="ascii")
    return parse_lines(path.read_text(encoding="ascii"), mass)


def standard_atmosphere(altitude_km: float) -> tuple[float, float]:
    """1976 standard temperature (K) and pressure (atm) to 86 km."""
    base = ((0.0, 288.15, -6.5), (11.0, 216.65, 0.0), (20.0, 216.65, 1.0), (32.0, 228.65, 2.8),
            (47.0, 270.65, 0.0), (51.0, 270.65, -2.8), (71.0, 214.65, -2.0), (84.852, 186.946, 0.0))
    height = 6_356.766 * altitude_km / (6_356.766 + altitude_km)
    pressure = 1.0
    for index, (start, kelvin, lapse) in enumerate(base):
        end = base[index + 1][0] if index + 1 < len(base) else math.inf
        top = min(height, end)
        warm = kelvin + lapse * (top - start)
        if lapse:
            pressure *= (kelvin / warm) ** (34.1632 / lapse)
        else:
            pressure *= math.exp(-34.1632 * (top - start) / kelvin)
        if height <= end:
            return warm, pressure
    raise AssertionError("unreachable")


def mole_fraction(gas: str, altitude_km: float, water_column_mm: float = 14.0) -> float:
    fixed = GASES[gas][4]
    if fixed is not None:
        return fixed
    kelvin, pressure = standard_atmosphere(altitude_km)
    air = pressure * 101_325.0 / BOLTZMANN / kelvin
    # Water falls off with a 2 km scale height and levels out at 5 ppm.
    surface = water_column_mm * 1e-3 * 1_000.0 / 0.018015 * 6.02214e23 / 2_000.0
    return max(surface * math.exp(-altitude_km / 2.0) / air, 5e-6)


def optical_depth(gas: str, lines: Lines, wavenumber: np.ndarray, *, from_km: float = 0.0,
                  water_column_mm: float = 14.0, layers: int = 60, top_km: float = 85.0,
                  weakest: float = 1e-4) -> np.ndarray:
    """Straight-down absorption between space and ``from_km``.

    Lines weaker than ``weakest`` times the strongest are dropped for speed,
    which can only understate the absorption.
    """
    grid = np.asarray(wavenumber, dtype=float)
    keep = (lines.centre > grid.min() - 25.0) & (lines.centre < grid.max() + 25.0)
    keep &= lines.strength >= weakest * lines.strength.max()
    c, s, g, e, n, d = (x[keep] for x in (lines.centre, lines.strength, lines.width,
                                         lines.lower_energy, lines.width_power, lines.shift))
    edges = np.linspace(from_km, top_km, layers + 1)
    total = np.zeros_like(grid)
    for low, high in zip(edges, edges[1:]):
        mid = 0.5 * (low + high)
        kelvin, pressure = standard_atmosphere(mid)
        column = (pressure * 101_325.0 / BOLTZMANN / kelvin * 1e-6 * (high - low) * 1e5
                  * mole_fraction(gas, mid, water_column_mm))
        # Rotational partition function: T for linear molecules, T^1.5 for water.
        rotation = (REFERENCE_K / kelvin) ** (1.5 if gas == "h2o" else 1.0)
        strength = (s * rotation * np.exp(-SECOND_RADIATION_CM_K * e * (1 / kelvin - 1 / REFERENCE_K)))
        lorentz = g * pressure * (REFERENCE_K / kelvin) ** n
        sigma = c * math.sqrt(8.314462 * kelvin / lines.molar_mass) / SPEED_OF_LIGHT_M_S
        for k in range(0, len(grid), 512):
            x = grid[k:k + 512, None] - (c + d * pressure)
            z = (x + 1j * lorentz) / (sigma * math.sqrt(2.0))
            total[k:k + 512] += column * ((wofz(z).real / (sigma * math.sqrt(2.0 * math.pi))) @ strength)
    return total


def doppler_shift_per_cm(wavenumber: float, speed_km_s: float) -> float:
    return wavenumber * speed_km_s / LIGHT_KM_S


def spot_m(wavelength_m: float, range_m: float, lens_m: float) -> float:
    return 2.44 * wavelength_m * range_m / lens_m


def suns(optical_w: float, wavelength_m: float, range_m: float, lens_m: float,
         *, linked_lenses: int = 1) -> float:
    """Average brightness across the first-null spot, in units of sunlight.

    ``linked_lenses`` working in step act as one lens of the same total area.
    """
    spot = spot_m(wavelength_m, range_m, lens_m * math.sqrt(linked_lenses))
    return optical_w / (math.pi / 4.0 * spot * spot) / SUNLIGHT_W_M2


@dataclass(frozen=True)
class SafeSlot:
    wavenumber: float       # best-blocked colour, 1/cm
    low: float              # edges of the stretch that stays blocked
    high: float

    @property
    def wavelength_um(self) -> float:
        return 1e4 / self.wavenumber

    @property
    def tolerance_nm(self) -> float:
        """Largest colour error, either way, that keeps the beam blocked."""
        room = min(self.wavenumber - self.low, self.high - self.wavenumber)
        return room / self.wavenumber * self.wavelength_um * 1_000.0


def safe_slot(wavenumber: np.ndarray, depth: np.ndarray, *, needed: float = math.log(1e6)) -> SafeSlot:
    """Widest stretch around the deepest point where at most a millionth gets through."""
    peak = int(np.argmax(depth))
    if depth[peak] < needed:
        raise ValueError("no wavelength in this range is blocked well enough")
    low = high = peak
    while low > 0 and depth[low - 1] >= needed:
        low -= 1
    while high < len(depth) - 1 and depth[high + 1] >= needed:
        high += 1
    return SafeSlot(float(wavenumber[peak]), float(wavenumber[low]), float(wavenumber[high]))
