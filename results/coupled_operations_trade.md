# Coupled lunar-tether operations trade

> **Branch status:** These KAT/RGT rows predate the current far-side DARE
> operating baseline and remain comparison evidence. They do not model the
> surface-hopper-to-tip capture or the revised layered clearance policy; see
> [`lunar_tether_operating_concept.md`](lunar_tether_operating_concept.md).

No candidate is promoted. The table separates resource advantages from the
failed or unverified gates that prevent a plausible proxy from becoming an
operational orbit recommendation.

| Candidate | Orbit km | Tether events in 4 months <=500/750 | Capture or departure | Packet best / P50 | Packet phases <=500; max gap | Full-state closure km / m/s | Stowed clearance | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| rgt_n73_hp300_i9.378_tip120 | 300 x 6353 | 0/13 | 374 m/s | 55 / 1185 m/s | 21; 17.8 d | 45.9 / 59.2 | 222.3 km | not periodic, abort open, severance open, missed-shot open |
| rgt_n95_hp300_i9.378_tip120 | 300 x 4722 | 0/15 | 422 m/s | 59 / 1207 m/s | 18; 19.8 d | 8.7 / 74.9 | 238.8 km | not periodic, abort open, severance open, missed-shot open |
| rgt_n300_hp200_i9.378_tip30 | 200 x 273 | 157/310 | 782 m/s | 75 / 2944 m/s | 13; 9.5 d | 54.7 / 128.4 | 130.1 km | not periodic, abort open, severance open, missed-shot open |
| rgt_n240_hp550_i9.378_tip60 | 550 x 556 | 46/244 | 755 m/s | 207 / 2330 m/s | 16; 10.8 d | 21.7 / 66.8 | 494.6 km | not periodic, abort open, severance open, missed-shot open |

## Interpretation

- n73/n95 lead lunar-interface and packet delta-v, but require a 750 m/s terminal-carrier class and fail the local full-state periodic solve.
- n300 is newly admissible to the retracted-safe-haven screen and leads low-terminal-delta-v cadence, but it fails the fully deployed passive gate and has the largest full-state residual of the tested anchors.
- n240 retains much more stowed clearance than n300 and a denser sub-500 m/s packet-window pattern than the eccentric cases, but it also fails periodic velocity closure.
- Best-shot packet delta-v is not representative: all four six-hour phase-scan P50 values exceed 1 km/s. Waiting for sub-500 m/s windows creates maximum gaps of roughly 9.5 to 19.8 days.
- The monthly control-delta-v values are diagnostics for nonperiodic seeds, not stationkeeping budgets. They must not be annualized into architecture mass until a periodic reference is found.

## Falsification and next solve

Search orbit orientation, ascending/descending site crossing, argument of perilune, and multiple-shooting states rather than correcting only the local KAT-perilune seed. A row may enter maintenance optimization only after six-state closure passes. Separately, solve reel dynamics, both severance fragments, and missed-packet impact footprints before reduced-clearance promotion.
