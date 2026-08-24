#!/usr/bin/env python3
"""Build a newcomer-first one-page explanation of the cislunar architecture."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import TABLOID, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf" / "cislunar-logistics-one-pager.pdf"
PW, PH = landscape(TABLOID)

BG = HexColor("#080D18")
PANEL = HexColor("#111A2B")
PANEL_2 = HexColor("#17233A")
INK = HexColor("#F5F7FB")
MUTED = HexColor("#B8C2D6")
GRID = HexColor("#33415F")
MINT = HexColor("#71D6B2")
BLUE = HexColor("#77C8F3")
LAV = HexColor("#B6A8FF")
PEACH = HexColor("#FFB38A")
PINK = HexColor("#F08FC5")
YELLOW = HexColor("#FFD166")


def text(c, value, x, y, size=14, color=INK, font="Helvetica", align="left"):
    c.setFont(font, size)
    c.setFillColor(color)
    if align == "right":
        c.drawRightString(x, y, value)
    elif align == "center":
        c.drawCentredString(x, y, value)
    else:
        c.drawString(x, y, value)


def rounded_panel(c, x, y, w, h, fill=PANEL, stroke=None, radius=13):
    c.setFillColor(fill)
    c.setStrokeColor(stroke or fill)
    c.setLineWidth(1)
    c.roundRect(x, y, w, h, radius, stroke=1 if stroke else 0, fill=1)


def pill(c, label, x, y, w, fill, color=BG, size=11):
    rounded_panel(c, x, y, w, 24, fill=fill, radius=12)
    text(c, label, x + w / 2, y + 7, size, color, "Helvetica-Bold", "center")


def wrap_lines(value, font, size, width):
    words = value.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if not current or stringWidth(trial, font, size) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def paragraph(c, value, x, y, width, size=14, leading=18, color=INK,
              font="Helvetica", max_lines=None):
    lines = wrap_lines(value, font, size, width)
    if max_lines is not None and len(lines) > max_lines:
        raise ValueError(f"Paragraph exceeds {max_lines} lines: {value}")
    for line in lines:
        text(c, line, x, y, size, color, font)
        y -= leading
    return y


def bullet(c, value, x, y, width, accent=MINT, size=13.2, leading=17):
    c.setFillColor(accent)
    c.circle(x + 4, y + 5, 3.2, stroke=0, fill=1)
    return paragraph(c, value, x + 15, y, width - 15, size, leading, INK,
                     max_lines=3) - 7


def labeled_block(c, label, value, x, y, width, accent, desc_size=12.4):
    text(c, label, x, y, 13.5, accent, "Helvetica-Bold")
    return paragraph(c, value, x, y - 19, width, desc_size, 16, INK,
                     max_lines=4) - 12


def flow_node(c, label, x, y, w, h, fill, stroke):
    rounded_panel(c, x, y, w, h, fill=fill, stroke=stroke, radius=8)
    lines = label.split("\n")
    start_y = y + h / 2 + (len(lines) - 1) * 7 - 4
    for index, line in enumerate(lines):
        text(c, line, x + w / 2, start_y - index * 14, 11.2, INK,
             "Helvetica-Bold", "center")


def flow_arrow(c, x1, y1, x2, y2, color=MUTED, dashed=False, width=2):
    c.saveState()
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(width)
    if dashed:
        c.setDash(5, 4)
    c.line(x1, y1, x2 - 8, y2)
    c.setDash()
    path = c.beginPath()
    path.moveTo(x2, y2)
    path.lineTo(x2 - 9, y2 + 5)
    path.lineTo(x2 - 9, y2 - 5)
    path.close()
    c.drawPath(path, stroke=0, fill=1)
    c.restoreState()


def driver_trade_panel(c, x, y, w, h):
    rounded_panel(c, x, y, w, h)
    text(c, "1  WHY LOW-MASS PACKETS WIN", x + 22, y + h - 32, 18, YELLOW,
         "Helvetica-Bold")
    yy = y + h - 66
    yy = paragraph(
        c,
        "At fixed injection speed, every launched kilogram adds the same electrical burden:",
        x + 22,
        yy,
        w - 44,
        14,
        18,
        INK,
        max_lines=2,
    )

    rounded_panel(c, x + 22, yy - 61, w - 44, 62, fill=PANEL_2, radius=9)
    text(c, "E electrical / m  =  v^2 / (2 eta)", x + 34, yy - 25, 20, INK,
         "Helvetica-Bold")
    text(c, "2.114 km/s = 0.62 kWh/kg kinetic | 0.78 kWh/kg at eta = 80%", x + 34,
         yy - 48, 11.2, MUTED)
    yy -= 83

    yy = bullet(
        c,
        "Propellant and expendable flight hardware consume the same driver power and production capacity as useful cargo.",
        x + 22,
        yy,
        w - 44,
        YELLOW,
    )
    yy = bullet(
        c,
        "At fixed power, heavier packets reduce mass throughput; at fixed throughput, they require more power infrastructure.",
        x + 22,
        yy,
        w - 44,
        PEACH,
    )
    bullet(
        c,
        "Give the packet most of its velocity electrically. Reserve onboard propulsion for targeting and rendezvous cleanup.",
        x + 22,
        yy,
        w - 44,
        BLUE,
    )


def work_panel(c, x, y, w, h):
    rounded_panel(c, x, y, w, h)
    text(c, "2  PUT EACH JOB WHERE IT WINS", x + 22, y + h - 32, 18, MINT,
         "Helvetica-Bold")
    yy = y + h - 68
    yy = labeled_block(
        c,
        "LUNAR SURFACE",
        "Mine, sort, concentrate and form rugged feedstock. Refine here when lunar gravity, vacuum or waste rejection creates a clear advantage.",
        x + 22,
        yy,
        w - 44,
        MINT,
    )
    yy = labeled_block(
        c,
        "ORBIT / LIBRATION",
        "Test energy-intensive separation and refining where solar duty cycle and maintainability may improve - after transport and heat rejection are counted.",
        x + 22,
        yy,
        w - 44,
        LAV,
    )
    yy = labeled_block(
        c,
        "EARTH SUPPLY CHAIN",
        "Import low-mass complexity first: electronics, sensors, actuators, bearings and precision spares.",
        x + 22,
        yy,
        w - 44,
        PINK,
    )
    labeled_block(
        c,
        "REUSE + SCALE",
        "Return the separable flight kit and shell via the lunar tether. Add lunar-derived fiber only after strength and production tests.",
        x + 22,
        yy,
        w - 44,
        BLUE,
        desc_size=11.6,
    )


def ledger_panel(c, x, y, w, h):
    rounded_panel(c, x, y, w, h)
    text(c, "3  ENERGY + PROOF BOUNDARY", x + 22, y + h - 32, 18, BLUE,
         "Helvetica-Bold")
    yy = y + h - 67

    ledger = [
        ("MASS DRIVER", "2.114 km/s; 99.1% of packet injection delta-v magnitude.", YELLOW),
        ("ONBOARD PROPELLANT", "18.4 m/s P95 packet cleanup; ~405 m/s at lunar shuttle departure and capture.", BLUE),
        ("TETHERS", "Transfer spin/orbital momentum; opposite mass flow or reboost must restore the cycle.", LAV),
        ("AEROBRAKING", "Removes loaded-shuttle energy near Earth; it does not power the outbound leg.", PINK),
    ]
    for label, value, accent in ledger:
        text(c, label, x + 22, yy, 12.3, accent, "Helvetica-Bold")
        yy = paragraph(c, value, x + 22, yy - 15, w - 44, 11, 13, MUTED,
                       max_lines=2) - 4

    c.setStrokeColor(GRID)
    c.setLineWidth(1)
    c.line(x + 22, yy + 5, x + w - 22, yy + 5)
    yy -= 16
    text(c, "ASSUMPTIONS TO LABEL", x + 22, yy, 12.5, MINT,
         "Helvetica-Bold")
    yy = paragraph(
        c,
        "80% driver efficiency; maintainable 95/150 lunar node; <300 m/s terminal-speed tether surrogate. The Earth tether is optional.",
        x + 22,
        yy - 17,
        w - 44,
        11.3,
        14.2,
        INK,
        max_lines=3,
    ) - 8
    text(c, "REJECT OR REDESIGN IF", x + 22, yy, 12.5, PEACH,
         "Helvetica-Bold")
    paragraph(
        c,
        "Reject if packet-to-hub targeting, surface-tether catch/structure/momentum closure, or the delivered-cost case for orbital refining fails.",
        x + 22,
        yy - 18,
        w - 44,
        11,
        13,
        INK,
        max_lines=2,
    )


def diagram_panel(c, x, y, w, h):
    rounded_panel(c, x, y, w, h, fill=PANEL, stroke=GRID)
    text(c, "HOW IT BUILDS, THEN RUNS", x + 22, y + h - 31, 18, LAV,
         "Helvetica-Bold")
    pill(c, "CORE PATH", x + w - 282, y + h - 38, 105, MINT)
    pill(c, "OPTIONAL", x + w - 164, y + h - 38, 142, YELLOW)

    # Bootstrap band: the lunar tether is useful before the mass driver exists.
    text(c, "BOOTSTRAP", x + 24, y + 204, 12, PINK, "Helvetica-Bold")
    flow_node(c, "EARTH IMPORTS\nprecision equipment", x + 132, y + 178,
              158, 45, HexColor("#42243F"), PINK)
    flow_node(c, "LUNAR TETHER\nlowers equipment", x + 348, y + 178,
              158, 45, HexColor("#17374A"), MINT)
    flow_node(c, "EARLY LUNAR MASS\nlifted before driver", x + 566, y + 178,
              174, 45, HexColor("#17374A"), MINT)
    flow_node(c, "ORBITAL NODE\nbegins aggregation", x + 798, y + 178,
              164, 45, HexColor("#29234C"), LAV)
    flow_arrow(c, x + 290, y + 200, x + 348, y + 200, PINK)
    flow_arrow(c, x + 506, y + 200, x + 566, y + 200, MINT)
    flow_arrow(c, x + 740, y + 200, x + 798, y + 200, MINT)

    # Mature bulk path: large, direct labels replace the prior tiny network map.
    text(c, "MATURE CORE", x + 24, y + 139, 12, MINT, "Helvetica-Bold")
    nodes = [
        ("SURFACE\nPOWER", 132, 105, MINT),
        ("MASS\nDRIVER", 277, 105, YELLOW),
        ("BULK PACKET\n+ flight kit", 422, 105, PEACH),
        ("LUNAR NODE\ncapture", 585, 105, LAV),
        ("ORBITAL\nPROCESSING", 730, 105, LAV),
        ("REUSABLE\nSHUTTLE", 875, 105, BLUE),
        ("EARTH-ORBIT\nMARKETS", 1020, 105, PINK),
    ]
    node_w = 118
    for label, offset, yy, accent in nodes:
        flow_node(c, label, x + offset, y + yy, node_w, 48, PANEL_2, accent)
    for (_, left, _, _), (_, right, _, _) in zip(nodes, nodes[1:]):
        flow_arrow(c, x + left + node_w, y + 129, x + right, y + 129, MUTED)

    # Optional Earth return: visibly subordinate to the core.
    text(c, "OPTIONAL EARTH RETURN", x + 24, y + 70, 12, YELLOW,
         "Helvetica-Bold")
    rounded_panel(c, x + 208, y + 43, 724, 42, fill=HexColor("#232A3C"),
                  stroke=YELLOW, radius=9)
    text(c, "EMPTY SHUTTLE", x + 260, y + 58, 11.2, INK, "Helvetica-Bold")
    text(c, "->", x + 393, y + 58, 14, YELLOW, "Helvetica-Bold")
    text(c, "EARTH TETHER", x + 435, y + 58, 11.2, INK, "Helvetica-Bold")
    text(c, "->", x + 568, y + 58, 14, YELLOW, "Helvetica-Bold")
    text(c, "MOONWARD THROW", x + 610, y + 58, 11.2, INK,
         "Helvetica-Bold")
    text(c, "recharged by dedicated lunar mass", x + 910, y + 58, 11,
         MUTED, "Helvetica", "right")

    text(c, "A tether is a rotating flywheel/crane: it transfers momentum; opposite mass flow or reboost must restore its spin and orbit.",
         x + 24, y + 15, 11.2, MUTED)


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUT), pagesize=(PW, PH), pageCompression=1)
    c.setTitle("How a Lunar Mass-Driver Economy Bootstraps Itself")
    c.setAuthor("Lunar Infrastructure Architecture Team")
    c.setSubject("Newcomer-first one-page explanation of the reusable cislunar logistics architecture")
    c.setFillColor(BG)
    c.rect(0, 0, PW, PH, stroke=0, fill=1)

    text(c, "HOW A LUNAR MASS-DRIVER ECONOMY BOOTSTRAPS ITSELF", 42, 748,
         28, INK, "Helvetica-Bold")
    text(
        c,
        "Surface electricity does the heavy lifting. Tethers exchange momentum. Complex hardware circulates instead of being relaunched.",
        42,
        719,
        14.5,
        MUTED,
    )
    pill(c, "NEWCOMER-FIRST", 1015, 737, 167, MINT, size=11.5)
    text(c, "Reference model revision: 2026-08-21", 1182, 718, 11, MUTED,
         align="right")

    diagram_panel(c, 42, 422, 1140, 274)

    gap = 16
    panel_w = (1140 - 2 * gap) / 3
    driver_trade_panel(c, 42, 62, panel_w, 340)
    work_panel(c, 42 + panel_w + gap, 62, panel_w, 340)
    ledger_panel(c, 42 + 2 * (panel_w + gap), 62, panel_w, 340)

    text(
        c,
        "Evidence: NASA NTRS 19820052082 (reuse); 19980202363 (tethers); 20240013999 (regolith electrolysis); NASA Fission Surface Power (lunar night).",
        42,
        36,
        11,
        MUTED,
    )
    text(
        c,
        "Repo model: network_architectures.csv + high_fidelity_summary.md. Outputs/assumptions; not flight-qualified.",
        42,
        19,
        11,
        MUTED,
    )
    text(c, "Al2O3 -> Al + O2 is a candidate process-location trade, not a settled design.",
         1182, 19, 11, PEACH, align="right")

    c.showPage()
    c.save()
    print(OUT)


if __name__ == "__main__":
    build()
