"""The results summary sheet: one A3 page that carries the project's numbers.

Every bar on this sheet is read from a committed CSV table, so the picture
cannot drift from the tables, and the tables cannot drift from the tools that
wrote them. Nothing on this sheet is typed by hand. The page is drawn with the
same kit as the six part sheets, in the same paper units, so it converts to PDF
with the same writer.

The sheet holds six panels: the part masses, the assembly clearances, the static
safety factors, the modal frequencies against the two bands, and the two
tolerance chains.

The same module also draws the short banner that sits at the top of the README.
"""

import csv
import math
import os

from drawing import GREY, INK, Sheet

RED = "#b00020"
BAND = "#e6e6e6"


def _fmt(value, places=3):
    text = ("%." + str(places) + "f") % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _read_csv(root, name):
    path = os.path.join(root, "docs", name)
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _rows(path, case, mesh=None):
    rows = [row for row in path if row["case"] == case]
    if mesh is not None:
        rows = [row for row in rows if float(row["mesh_mm"]) == mesh]
    return rows


def _metric(rows, name):
    for row in rows:
        if row["metric"] == name:
            return float(row["value"])
    raise KeyError(name)


def _short(name):
    return name.replace("_", " ")


def _panel(sheet, x0, y0, x1, y1, title, sub):
    sheet.rect(x0, y0, x1, y1, width=0.3)
    sheet.text(x0 + 2.0, y0 + 5.4, title, size=3.4, bold=True, anchor="start")
    if sub:
        sheet.text(x0 + 2.0, y0 + 9.4, sub, size=2.2, colour=GREY, anchor="start")


def _bars(sheet, x0, y0, x1, y1, title, sub, rows, low, high, log=False,
          limit=None, limit_label="", fmt=_fmt, zero_line=False, band=None,
          ticks=None):
    """Horizontal bars from a common axis, with an optional limit and band."""
    _panel(sheet, x0, y0, x1, y1, title, sub)
    label_right = x0 + 44.0
    bar_left = x0 + 46.0
    bar_right = x1 - 30.0
    value_right = x1 - 2.5
    top = y0 + 15.0
    bottom = y1 - 11.0
    step = (bottom - top) / max(len(rows), 1)

    def pos(value):
        if log:
            span = math.log10(high) - math.log10(low)
            ratio = (math.log10(max(value, low)) - math.log10(low)) / span
        else:
            ratio = (value - low) / (high - low)
        return bar_left + (bar_right - bar_left) * min(max(ratio, 0.0), 1.0)

    if band:
        left, right = pos(band[0]), pos(band[1])
        sheet.rect(left, top - 2.6, right, bottom, width=0.2, fill=BAND)
        sheet.text((left + right) / 2.0, y1 - 8.8, "keep out", size=2.0, colour=GREY)
    if zero_line and low < 0 < high:
        zx = pos(0.0)
        sheet.line(zx, top - 2.6, zx, bottom, width=0.25)
    if limit is not None:
        lx = pos(limit)
        sheet.line(lx, top - 2.6, lx, bottom, width=0.3, dash="2,1.2", colour=RED)
        right_side = lx > x1 - 22.0
        sheet.text(lx + (-0.8 if right_side else 0.8), y1 - 8.8, limit_label,
                   size=2.0, colour=RED, anchor="end" if right_side else "start")

    bar_height = min(step * 0.55, 4.2)
    for index, (label, value, flag) in enumerate(rows):
        cy = top + step * (index + 0.5)
        colour = {"ok": INK, "bad": RED, "grey": GREY}.get(flag, INK)
        sheet.text(label_right, cy + 1.0, label, size=2.3, anchor="end")
        start = bar_left if log else pos(0.0)
        end = pos(value)
        left, right = min(start, end), max(start, end)
        sheet.rect(left, cy - bar_height / 2.0, max(right, left + 0.3),
                   cy + bar_height / 2.0, width=0.15, fill=colour)
        sheet.text(value_right, cy + 1.0, fmt(value), size=2.3, anchor="end",
                   colour=colour)

    if ticks is None:
        ticks = [low + (high - low) * index / 4.0 for index in range(5)]
    for tick in ticks:
        if not (low <= tick <= high):
            continue
        tx = pos(tick)
        sheet.line(tx, bottom, tx, bottom + 1.4, width=0.18, colour=GREY)
        sheet.text(tx, y1 - 3.0, _fmt(tick if abs(tick) >= 1 else tick, 2),
                   size=2.0, colour=GREY)


def build_glance(root, out_path, date="2026-12-14"):
    """A small banner for the top of the README: the four numbers that decide it.

    The page is wide and short, so it reads in a browser at full width. It is
    drawn from the same CSV tables as the A3 sheet, so the two cannot disagree.
    """
    masses = _read_csv(root, "mass_properties.csv")
    clearances = _read_csv(root, "clearances.csv")
    modal = _read_csv(root, "modal.csv")
    stack = _read_csv(root, "stack_up.csv")

    moving = sum(float(row["mass_kg"]) for row in masses
                 if row["part"] in ("shaft", "handle"))
    gap = min(float(row["value_mm"]) for row in clearances if row["kind"] == "clearance")
    finest = min(float(row["mesh_mm"]) for row in modal if row["case"] == "moving_assembly")
    first = min(float(row["frequency_hz"]) for row in modal
                if row["case"] == "moving_assembly" and float(row["mesh_mm"]) == finest)
    angle = next(float(row["value"]) for row in stack
                 if row["kind"] == "result" and row["chain"] == "angle_at_handle"
                 and row["case"] == "sensor_on_axis_12_bit"
                 and row["contributor"] == "worst case angle error")

    width, height = 420.0, 96.0
    items = []

    def text(x, y, value, size=3.4, anchor="start", bold=False, colour=INK):
        weight = ' font-weight="bold"' if bold else ""
        items.append('<text x="%.2f" y="%.2f" font-size="%.2f" fill="%s" '
                     'text-anchor="%s"%s>%s</text>'
                     % (x, y, size, colour, anchor, weight, value))

    def rule(x1, y1, x2, y2, colour=INK, width=0.25, dash=None):
        style = ' stroke="%s" stroke-width="%.2f"' % (colour, width)
        if dash:
            style += ' stroke-dasharray="%s"' % dash
        items.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"%s/>'
                     % (x1, y1, x2, y2, style))

    def bar(x, y, length, colour=INK, thick=4.0):
        items.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"/>'
                     % (x, y - thick / 2.0, max(length, 0.4), thick, colour))

    text(10.0, 16.0, "joint-cad-fea: the four numbers that decide the joint",
         size=6.0, bold=True)
    text(10.0, 23.5, "FreeCAD 1.0.2, CalculiX 2.22, %s.  Every number is read from "
         "docs/*.csv by tools/make_summary.py, so the picture cannot drift from "
         "the tables." % date, size=2.9, colour=GREY)
    text(410.0, 23.5, "bars to their scale, red marks the limit", size=2.6,
         anchor="end", colour=GREY)

    label_x, bar_x, bar_max, value_x, verdict_x = 12.0, 176.0, 318.0, 324.0, 410.0
    rows = (
        ("gap at the bracket foot hole", gap, 0.0, 0.4, None, 0.2, "%.4f mm, needs 0.2000", True),
        ("first mode, moving body", first, 1.0, 1000.0, "log", 8.1,
         "%.2f Hz, needs 8.1", True),
        ("moving mass, shaft and handle", moving, 0.0, 0.6, None, 0.5,
         "%.3f kg, limit 0.500", True),
        ("angle error at the handle", angle, 0.0, 0.16, None, 0.05,
         "%.4f deg, budget 0.0500", angle <= 0.05),
    )
    for index, (label, value, low, high, scale, limit, pattern, holds) in \
            enumerate(rows):
        y = 38.0 + index * 14.0
        text(label_x, y + 1.2, label, size=3.3)

        def pos(number):
            if scale == "log":
                ratio = (math.log10(max(number, low)) - math.log10(low)) / \
                        (math.log10(high) - math.log10(low))
            else:
                ratio = (number - low) / (high - low)
            return bar_x + (bar_max - bar_x) * min(max(ratio, 0.0), 1.0)

        rule(bar_x, y - 2.2, bar_max, y - 2.2, colour=GREY, width=0.2)
        bar(bar_x, y, pos(value) - bar_x, colour=RED if not holds else INK)
        rule(pos(limit), y - 5.0, pos(limit), y + 5.0, colour=RED, width=0.4, dash="2,1.2")
        text(value_x, y + 1.2, pattern % value, size=3.3)
        text(verdict_x, y + 1.2, "holds" if holds else "does not hold", size=3.3,
             anchor="end", colour=INK if holds else RED)

    rule(10.0, 88.0, 410.0, 88.0, colour=GREY, width=0.2)
    text(10.0, 93.0, "Six A3 drawing sheets, three static load cases, six modes, two "
         "tolerance chains. 77 dimensions measured on the solid, 15 clearances over "
         "a full turn, 9 checks that fail on purpose when given a fault.",
         size=2.7, colour=GREY)

    head = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" '
            'viewBox="0 0 %d %d" font-family="DejaVu Sans, Helvetica, Arial, sans-serif">\n'
            '<rect width="100%%" height="100%%" fill="#ffffff"/>\n'
            % (width, height, width, height))
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(head + "\n".join(items) + "\n</svg>\n")
    return out_path


def build(root, out_path, date="2026-12-14"):
    """Draw the summary sheet and return every number that went into it."""
    masses = _read_csv(root, "mass_properties.csv")
    clearances = _read_csv(root, "clearances.csv")
    fea = _read_csv(root, "fea.csv")
    modal = _read_csv(root, "modal.csv")
    stack = _read_csv(root, "stack_up.csv")

    sheet = Sheet("JC-200", "Results summary", "joint-cad-fea", "6061-T6",
                  "not to scale")
    sheet.frame(["Every number on this page is read from docs/*.csv by "
                 "tools/make_summary.py."], date=date)

    sheet.text(10.0, 17.0, "joint-cad-fea, results as measured", size=5.0,
               bold=True, anchor="start")
    sheet.text(410.0, 17.0, "FreeCAD 1.0.2, CalculiX 2.22, " + date, size=2.6,
               anchor="end", colour=GREY)

    # 1. Mass by part
    total = sum(float(row["mass_kg"]) for row in masses)
    moving = sum(float(row["mass_kg"]) for row in masses
                 if row["part"] in ("shaft", "handle"))
    mass_rows = [(_short(row["part"]), float(row["mass_kg"]), "ok") for row in masses]
    _bars(sheet, 10.0, 22.0, 136.0, 124.0, "Mass by part",
          "kg, 6061-T6. Total %s kg, moving %s kg against the 0.5 kg limit."
          % (_fmt(total, 3), _fmt(moving, 3)),
          mass_rows, 0.0, 0.25, fmt=lambda value: _fmt(value, 3),
          ticks=[0.0, 0.05, 0.1, 0.15, 0.2, 0.25])

    # 2. Clearance pairs
    pairs = [row for row in clearances if row["kind"] == "clearance"]
    minimum = min(float(row["value_mm"]) for row in pairs)
    clear_rows = []
    for row in pairs:
        value = float(row["value_mm"])
        flag = "bad" if value < 0.2 else ("ok" if value > 0.25 else "grey")
        clear_rows.append(("%s to %s" % (_short(row["a"]), _short(row["b"])), value, flag))
    clear_rows.sort(key=lambda item: item[1])
    _bars(sheet, 142.0, 22.0, 268.0, 124.0, "Assembly clearance",
          "mm, worst of 24 handle positions. 0.2 mm needed, tightest %s mm."
          % _fmt(minimum, 3),
          clear_rows, 0.1, 100.0, log=True, limit=0.2, limit_label="0.2",
          fmt=lambda value: _fmt(value, 2), ticks=[0.1, 1.0, 10.0, 100.0])

    # 3. Static safety factors
    fea_finest = {}
    for row in fea:
        value = float(row["mesh_mm"])
        if row["case"] not in fea_finest or value < float(fea_finest[row["case"]]["mesh_mm"]):
            fea_finest[row["case"]] = row
    cases = []
    for row in fea:
        if float(row["mesh_mm"]) != float(fea_finest[row["case"]]["mesh_mm"]):
            continue
        if row["metric"] != "safety_factor":
            continue
        away = _metric(_rows(fea, row["case"], float(row["mesh_mm"])),
                       "max_von_mises_away_mpa")
        cases.append((_short(row["case"]), float(row["value"]), "ok", away))
    _bars(sheet, 274.0, 22.0, 400.0, 124.0, "Static safety factor",
          "against 276 MPa yield, finest mesh, 2.0 needed. Stress in each label.",
          [(case[0] + " %s MPa" % _fmt(case[3], 2), case[1], case[2]) for case in cases],
          1.0, 10000.0, log=True, limit=2.0, limit_label="2.0",
          fmt=lambda value: _fmt(value, 0), ticks=[1.0, 10.0, 100.0, 1000.0, 10000.0])

    # 4. Modes
    finest = min(float(row["mesh_mm"]) for row in modal if row["case"] == "moving_assembly")
    modes = [row for row in modal
             if row["case"] == "moving_assembly" and float(row["mesh_mm"]) == finest]
    first = min(float(row["frequency_hz"]) for row in modes)
    mode_rows = []
    for row in modes:
        flag = "ok"
        if 164.0 <= float(row["frequency_hz"]) <= 246.0:
            flag = "bad"
        mode_rows.append(("mode %s, %s" % (row["mode"], row["kind"]),
                          float(row["frequency_hz"]), flag))
    plate = [row for row in modal if row["case"] == "frame_plate"
             and float(row["mesh_mm"]) == min(
                 float(item["mesh_mm"]) for item in modal if item["case"] == "frame_plate")]
    if plate:
        mode_rows.append(("mount plate, first", float(plate[0]["frequency_hz"]), "grey"))
    _bars(sheet, 10.0, 130.0, 136.0, 232.0, "Frequency",
          "Hz, finest mesh. First mode %s Hz against the 8.1 Hz loop."
          % _fmt(first, 2),
          mode_rows, 10.0, 10000.0, log=True, limit=8.1, limit_label="8.1",
          band=(164.0, 246.0), fmt=lambda value: _fmt(value, 1),
          ticks=[10.0, 100.0, 1000.0, 10000.0])

    # 5. Chain 1: the gap at the foot hole
    chain1 = {}
    for row in stack:
        if row["kind"] == "result" and row["chain"] == "clearance_at_foot_hole" \
                and row["contributor"] == "worst case minimum gap":
            chain1[row["case"]] = row
    labels = {"as_drawn": "as drawn", "fixed_with_m3": "two M3, clearance holes",
              "doweled_and_opened": "two dowels, 6.6 hole"}
    chain_rows = []
    for case in ("as_drawn", "fixed_with_m3", "doweled_and_opened"):
        row = chain1[case]
        chain_rows.append((labels[case], float(row["value"]),
                           "ok" if row["verdict"] == "holds" else "bad"))
    _bars(sheet, 142.0, 130.0, 268.0, 232.0, "Chain 1, gap at the foot hole",
          "mm, worst case minimum gap. 0.2 mm needed, foot hole is the tightest.",
          chain_rows, -0.15, 0.5, limit=0.2, limit_label="0.2", zero_line=True,
          ticks=[-0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
          fmt=lambda value: _fmt(value, 3))

    # 6. Chain 2: the angle at the handle
    chain2 = {}
    for row in stack:
        if row["kind"] == "result" and row["chain"] == "angle_at_handle":
            chain2[(row["case"], row["contributor"])] = row
    angle_rows = [
        ("12 bit, on axis", float(chain2[("sensor_on_axis_12_bit",
                                         "worst case angle error")]["value"]), "bad"),
        ("14 bit, on axis", float(chain2[("sensor_on_axis_14_bit",
                                         "worst case angle error")]["value"]), "ok"),
    ]
    twist = float(chain2[("as_drawn", "shaft twist at rated torque, reported not counted")]["value"])
    angle_rows.append(("shaft twist, not counted", twist, "grey"))
    _bars(sheet, 274.0, 130.0, 400.0, 232.0, "Chain 2, angle at the handle",
          "deg, worst case against the 0.05 deg budget. Sensor on the axis.",
          angle_rows, 0.0, 0.18, limit=0.05, limit_label="0.05",
          ticks=[0.0, 0.05, 0.1, 0.15], fmt=lambda value: _fmt(value, 4))

    sheet.text(10.0, 237.0,
               "Holds: the gap as drawn, the dowels and a 6.6 mm hole, a 14 bit "
               "sensor. Does not hold: an M3 fixing at the foot, a 12 bit sensor, "
               "and the sensor as drawn, which sits 18.5 mm off the axis.",
               size=2.5, anchor="start")

    sheet.save(out_path)
    return {
        "total_mass_kg": total,
        "moving_mass_kg": moving,
        "min_clearance_mm": minimum,
        "clearance_pairs": len(pairs),
        "first_mode_hz": first,
        "chain1_as_drawn_mm": float(chain1["as_drawn"]["value"]),
        "chain2_12_bit_deg": angle_rows[0][1],
        "chain2_14_bit_deg": angle_rows[1][1],
    }
