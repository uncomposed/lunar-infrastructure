"""Single source of truth for first-pass assumptions.

Units are km, s, kg, radians internally unless a name explicitly says
otherwise.
"""

MOON_MU_KM3_S2 = 4902.800066
MOON_RADIUS_KM = 1737.4
MOON_SIDEREAL_PERIOD_DAYS = 27.321661
STANDARD_GRAVITY_M_S2 = 9.80665

KAT_LAT_DEG = 9.378
KAT_LON_DEG = -34.775

# Packet assumptions
PACKET_ISP_S = 230.0
PACKET_FIXED_HARDWARE_FRACTION = 0.05
PREFERRED_PACKET_DV_LIMIT_M_S = 100.0
MASS_DRIVER_EFFICIENCY = 0.80
MIN_PACKET_PHASING_ALTITUDE_KM = 75.0
MAX_PACKET_WAIT_DAYS = 30.0
MAX_PACKET_PHASING_REVOLUTIONS = 512
PACKET_LAUNCH_PHASE_SAMPLES = 72

# A near-track crossing is a geometry proxy, not a solved packet trajectory.
SITE_CORRIDOR_RADIUS_KM = 250.0

# Tether-return screening assumptions. The tip is modeled below the hub at
# perilune and moving retrograde. Structural taper and libration are deferred.
RETURN_TERMINAL_DV_LIMIT_M_S = 300.0
MIN_RELEASE_ALTITUDE_KM = 5.0
# Legacy coarse catalog range, retained so old comparison branches reproduce.
MAX_TETHER_LENGTH_KM = 1500.0
# Governing arm-length cap for new operational architecture searches. Shorter
# arms are preferred when they reduce lifecycle EMLEO and close loads/access.
MAX_OPERATIONAL_TETHER_ARM_KM = 200.0
MAX_TETHER_TIP_SPEED_KM_S = 3.0
MAX_TETHER_TIP_ACCEL_M_S2 = 50.0
TETHER_LENGTH_STEP_KM = 1.0

# Tether-access search assumptions.  The passive-clearance gate uses the
# highest LOLA/USGS elevation (10.78 km above the 1737.4 km reference sphere)
# plus engineering margin.  It is deliberately global and terrain-independent:
# if the hub radius minus the full tether length clears this envelope, no
# uncontrolled tether attitude can intersect mapped terrain.
LOLA_GLOBAL_MAX_ELEVATION_KM = 10.78
PASSIVE_TIP_TERRAIN_MARGIN_KM = 5.0
PASSIVE_TIP_CLEARANCE_RADIUS_KM = (
    MOON_RADIUS_KM + LOLA_GLOBAL_MAX_ELEVATION_KM + PASSIVE_TIP_TERRAIN_MARGIN_KM
)
# Screening value for the largest radial extent of the tether system after it
# has entered the retracted safe-haven configuration.  This is deliberately
# exposed: it is not a spool design or a claim that a 10 km stowed envelope is
# required.  The correctionless safety gate must be rerun when packaging is
# defined.
DEFAULT_STOWED_RADIAL_EXTENT_KM = 10.0

# Reduced-clearance operations require response and retrieval inputs from the
# mechanism design.  No default reel rate or response time is assumed because
# doing so would silently grant active safety credit.
DEFAULT_ABORT_TIME_RESERVE_S = 60.0
TERMINAL_TARGET_ALTITUDE_KM = 1.0
TERMINAL_TRANSFER_MIN_TIME_S = 90.0
TERMINAL_TRANSFER_MAX_TIME_S = 900.0
TERMINAL_TRANSFER_TIME_SAMPLES = 25
TERMINAL_TRANSFER_DV_CAP_M_S = 500.0

# The 0.8 km/s case is used for ranking; the other values are sensitivity cases.
TLI_VINF_CASES_KM_S = (0.6, 0.8, 1.0)
TLI_RANKING_VINF_KM_S = 0.8

# Ideal RGT seed sweep. These are two-body resonances and require differential
# correction before they can be treated as physical full-potential RGTs.
RGT_ORBITS_PER_LUNAR_ROTATION = tuple(range(8, 329))
RGT_PERILUNE_ALTITUDES_KM = (75.0, 100.0, 150.0, 250.0, 400.0, 600.0, 1000.0, 1500.0)
RGT_SEED_INCLINATION_DEG = 24.4
MAX_APOLUNE_ALTITUDE_KM = 60000.0
