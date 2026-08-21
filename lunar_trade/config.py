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
MIN_RELEASE_ALTITUDE_KM = 10.0
MAX_TETHER_LENGTH_KM = 1500.0
MAX_TETHER_TIP_SPEED_KM_S = 3.0
MAX_TETHER_TIP_ACCEL_M_S2 = 50.0
TETHER_LENGTH_STEP_KM = 1.0

# The 0.8 km/s case is used for ranking; the other values are sensitivity cases.
TLI_VINF_CASES_KM_S = (0.6, 0.8, 1.0)
TLI_RANKING_VINF_KM_S = 0.8

# Ideal RGT seed sweep. These are two-body resonances and require differential
# correction before they can be treated as physical full-potential RGTs.
RGT_ORBITS_PER_LUNAR_ROTATION = tuple(range(8, 329))
RGT_PERILUNE_ALTITUDES_KM = (75.0, 100.0, 150.0, 250.0, 400.0, 600.0, 1000.0, 1500.0)
RGT_SEED_INCLINATION_DEG = 24.4
MAX_APOLUNE_ALTITUDE_KM = 60000.0
