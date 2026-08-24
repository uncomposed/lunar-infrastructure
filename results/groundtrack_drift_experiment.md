# Quick ground-track drift experiment

## Question

Can a useful lunar hub orbit be accepted when its low-altitude ground track is
not exactly repeating, provided the drift remains cheap enough for the packet
to absorb?

This is a screening experiment, not a replacement for fixed-rail packet
multiple shooting. It uses the existing four-month degree-50 GRGM1200B/DE440
propagation of Russell-Lara Orbit C and compares corresponding pericenter
passages near the KAT control site after each published 27.3540977-day cycle.

Reproduce with:

```bash
python scripts/analyze_groundtrack_drift.py
```

## Results

| Elapsed repeat cycles | Median surface displacement | Dominant east displacement | Conservative plane-change equivalent |
|---:|---:|---:|---:|
| 1 | 16.7 km | 16.7 km | 15.6 m/s |
| 2 | 33.7 km | 33.6 km | 31.4 m/s |
| 3 | 51.0 km | 50.9 km | 47.6 m/s |

Orbit C is near-polar, so the eastward displacement near KAT is approximately
track-normal rather than along-track. The drift is close to linear over the
four-month screen. This does not make Orbit C operationally acceptable: its
present fixed-rail packet solution is still expensive and its full-state
periodicity and missed-shot disposition remain unresolved. It only shows that
failure of exact ground-track closure need not itself be fatal.

At a representative 125 km low-lunar altitude, circular speed is about 1.6225
km/s. The small-angle plane-change approximation gives

\[
\Delta v_\perp \simeq v\frac{d_\perp}{R_\mathrm{Moon}}
\simeq 0.934\ \frac{\mathrm{m/s}}{\mathrm{km}}d_\perp.
\]

Equivalently, each 1 m/s deliberately allocated to plane correction buys
about 1.07 km of cross-track tolerance. This is conservative when some of the
surface displacement is along-track, because along-track error can often be
absorbed by launch or rendezvous timing.

## Access-radius sensitivity at the fixed KAT control

| Site-corridor radius | Low-pass count in four months | Maximum campaign gap |
|---:|---:|---:|
| 10 km | 5 | 41.15 days |
| 25 km | 12 | 13.72 days |
| 50 km | 25 | 13.63 days |
| 75 km | 37 | 13.47 days |
| 100 km | 50 | 13.38 days |
| 150 km | 74 | 13.13 days |
| 250 km | 122 | 12.63 days |

Relaxing the corridor mostly adds clustered passages; it barely improves the
roughly two-week worst gap after the radius reaches 25 km. Raw passage count
therefore overstates the operational value of a very wide corridor.

## Proposed search rule

Do not require exact ground-track closure. For the first orbit-family screen,
measure cumulative **track-normal** displacement over the complete
correctionless campaign and assign a separate packet correction allocation:

- green: at most 25 km, approximately at most 24 m/s;
- yellow: 25–55 km, approximately 24–52 m/s;
- red: more than 55 km, unless a full packet solve demonstrates that the
  displacement is predominantly along-track or otherwise cheaper to absorb.

The 55 km boundary is not a physical constant. It represents a provisional 50
m/s packet cross-track allocation at low lunar altitude. If the packet
propellant budget allocates only 25 m/s to this error source, the corresponding
boundary should be about 27 km. The run manifest must state this allocation so
orbit drift cannot silently consume the entire rendezvous reserve.

## Required replacement before promotion

The next solver must decompose displacement in the instantaneous orbital-track
frame, optimize launch time and fixed rail azimuth, permit explicitly bounded
multi-revolution packet flight, and propagate the packet in the same force
model as the hub. It must also verify terrain clearance and missed-shot
disposal. The rule above is only a cheap rejection test.
