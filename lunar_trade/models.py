"""Typed interfaces passed between architecture modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class OrbitCandidate:
    candidate_id: str
    family: str
    source_class: str
    semi_major_axis_km: float
    eccentricity: float
    inclination_deg: float
    orbits_per_lunar_rotation: float
    repeat_ground_track_claim: str
    stability_evidence: str
    source_url: str = ""
    notes: str = ""


@dataclass(frozen=True)
class PacketInterface:
    muzzle_speed_km_s: float
    aligned_one_burn_dv_m_s: float
    continuous_dv_p50_m_s: float
    continuous_dv_p95_m_s: float
    planned_burn_count: int
    phase_feasible_fraction: float
    rendezvous_wait_p50_days: float
    rendezvous_wait_p95_days: float
    propellant_fraction_p50: float
    propellant_fraction_p95: float
    useful_fraction: float
    driver_energy_kwh_per_launched_kg: float
    driver_energy_kwh_per_useful_kg: float


@dataclass(frozen=True)
class TetherReturnInterface:
    feasible: bool
    tether_length_km: float | None
    tip_speed_km_s: float | None
    tip_acceleration_m_s2: float | None
    terminal_speed_m_s: float | None
    reason: str


@dataclass(frozen=True)
class TLIInterface:
    one_way_dv_m_s_by_vinf: Mapping[float, float]
    ranking_one_way_dv_m_s: float


@dataclass(frozen=True)
class ScreenResult:
    orbit: OrbitCandidate
    perilune_altitude_km: float
    apolune_altitude_km: float
    orbital_period_hours: float
    near_track_passes_per_month: int
    packet: PacketInterface
    tether_return: TetherReturnInterface
    tli: TLIInterface
    feasible: bool
    rejection_reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def normalized_useful_packets_per_month(self) -> float:
        return self.near_track_passes_per_month * self.packet.useful_fraction
