"""The six A3 sheets, one function each.

The vector kit is in cad/drawing.py. This file puts it to work: a sheet per
part, then a sheet for the assembly datums and the two chains. Every size
arrives as a keyword from tools/make_drawing.py, which measures the solid.
Nothing here types a size that a part script owns.
"""

import math

from drawing import (
    Sheet,
    _box,
    _centre,
    _circle,
    _map,
    _seg,
    dia,
    dim_h,
    dim_v,
)


# ----------------------------------------------------------------------
# Sheet 1, mount plate
# ----------------------------------------------------------------------

def sheet_mount_plate(m):
    sheet = Sheet("JC-101", "Mount plate", "mount_plate", "6061-T6", "1:1.35")
    scale = 1.35
    p = _map(100.0, 115.0, scale)
    w, h, t = m["plate_x"], m["plate_y"], m["plate_t"]
    half = 8.0

    # plan view, looking down the joint axis
    _box(sheet, p, -w / 2, -h / 2, w / 2, h / 2)
    _centre(sheet, p, -w / 2 - half, 0, w / 2 + half, 0)
    _centre(sheet, p, 0, -h / 2 - half, 0, h / 2 + half)
    _circle(sheet, p, (0, 0), m["pilot_dia"] / 2)
    r = m["motor_hole_circle"] / 2
    for index in range(m["motor_hole_count"]):
        angle = math.radians(90.0 * index)
        _circle(sheet, p, (r * math.cos(angle), r * math.sin(angle)), m["motor_hole_dia"] / 2)
    s = m["standoff_spacing"] / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            _circle(sheet, p, (sx * s, sy * s), m["standoff_hole_dia"] / 2)
    f = m["frame_spacing"] / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            _circle(sheet, p, (sx * f, sy * f), m["frame_hole_dia"] / 2)

    # front view, looking along -Y
    fp = _map(100.0, 236.0, scale)
    _box(sheet, fp, -w / 2, 0, w / 2, t)
    _seg(sheet, fp, -m["pilot_dia"] / 2, 0, -m["pilot_dia"] / 2, t, dash="2,1")
    _seg(sheet, fp, m["pilot_dia"] / 2, 0, m["pilot_dia"] / 2, t, dash="2,1")
    _centre(sheet, fp, -w / 2 - half, 0, w / 2 + half, 0)

    # dimensions
    dim_h(sheet, p, -w / 2, w / 2, -h / 2 - 11, "%.0f" % w, -h / 2)
    dim_v(sheet, p, -h / 2, h / 2, -w / 2 - 11, "%.0f" % h, -w / 2)
    dim_h(sheet, p, -r, r, -h / 2 - 4.5, "Ø%.0f B.C." % m["motor_hole_circle"], -r)
    dim_h(sheet, p, -s, s, h / 2 + 4.5, "%.0f" % m["standoff_spacing"], h / 2)
    dim_v(sheet, p, -s, s, w / 2 + 4.5, "%.0f" % m["standoff_spacing"], w / 2)
    dim_v(sheet, fp, 0, t, w / 2 + 14, "%.0f" % t, w / 2)
    dia(sheet, p, (0, 0), m["pilot_dia"] / 2, 135,
        "Ø%.3f H7 (B)" % m["pilot_dia"], reach=26.0)
    dia(sheet, p, (r, r), m["motor_hole_dia"] / 2, 45,
        "4 x Ø%.1f, C" % m["motor_hole_dia"], reach=6.0)
    dia(sheet, p, (-s, s), m["standoff_hole_dia"] / 2, 135,
        "4 x Ø%.1f" % m["standoff_hole_dia"], reach=10.0)
    dia(sheet, p, (f, f), m["frame_hole_dia"] / 2, 45,
        "4 x Ø%.1f on a %.0f square" % (m["frame_hole_dia"], m["frame_spacing"]),
        reach=6.0)

    # datums: A on the seating face, B and C named on their callouts
    sheet.datum(*fp(0, 0), "A", direction=(0, -1))

    # controls and notes, right hand column
    sheet.text(205, 40, "GD&T", size=3.4, bold=True, anchor="start")
    sheet.fcf(205, 45, [("flatness", None), ("", "0.05")])
    sheet.text(205, 55, "Datum A, the motor seating face", size=2.6, anchor="start")
    sheet.fcf(205, 62, [("perpendicularity", None), ("", "Ø0.02"), ("", "A")])
    sheet.text(205, 72, "Pilot bore, datum B, to A", size=2.6, anchor="start")
    sheet.fcf(205, 79, [("position", None), ("", "Ø0.2"), ("", "A"), ("", "B"), ("", "C")])
    sheet.text(205, 89, "4 motor holes to A B C", size=2.6, anchor="start")
    sheet.fcf(205, 96, [("position", None), ("", "Ø0.3"), ("", "A"), ("", "B")])
    sheet.text(205, 106, "4 standoff holes to A B", size=2.6, anchor="start")
    sheet.fcf(205, 113, [("parallelism", None), ("", "0.05"), ("", "A")])
    sheet.text(205, 123, "Top face to A: the housing sits on it", size=2.6, anchor="start")

    sheet.notes(205, 138, (
        "1. Datum A is the motor seating face. The pilot bore is",
        "   datum B and it locates the motor. Datum C is the +X",
        "   motor hole on the %.0f bolt circle." % m["motor_hole_circle"],
        "2. The four M2.5 screws clamp, they do not locate.",
        "3. The pilot bore is 22 H7. The motor pilot is 22.000,",
        "   so the fit is 0.000 to 0.021 loose. The fit lets the",
        "   motor move by up to 0.021, and that goes into the",
        "   coupling misalignment.",
        "4. Break all edges 0.3 max. No finish is specified.",
    ))

    for key, tol, kind, note in (
        ("plate_x", "", "dimension", "overall"),
        ("plate_y", "", "dimension", "overall"),
        ("plate_t", "", "dimension", "overall"),
        ("pilot_dia", "H7 +0.021/0", "tolerance", "datum B, locates the motor"),
        ("motor_hole_dia", "", "dimension", "4 holes"),
        ("motor_hole_circle", "", "dimension", "bolt circle"),
        ("standoff_spacing", "", "dimension", "4 holes"),
        ("standoff_hole_dia", "", "dimension", "4 holes"),
        ("frame_spacing", "", "dimension", "4 holes"),
        ("frame_hole_dia", "", "dimension", "4 holes"),
    ):
        sheet.record(key, m[key], tol, kind, note)
    sheet.record("flatness_A", 0.05, "", "control", "flatness of datum A")
    sheet.record("perp_B", 0.02, "Ø", "control", "perpendicularity of B to A")
    sheet.record("pos_motor_holes", 0.2, "Ø", "control", "position to A B C")
    sheet.record("pos_standoff_holes", 0.3, "Ø", "control", "position to A B")
    return sheet


# ----------------------------------------------------------------------
# Sheet 2, bearing housing
# ----------------------------------------------------------------------

def sheet_bearing_housing(m):
    sheet = Sheet("JC-102", "Bearing housing", "bearing_housing", "6061-T6", "1:2")
    scale = 2.0
    p = _map(105.0, 85.0, scale)
    bx, by, bz = m["block_x"], m["block_y"], m["block_z"]

    _box(sheet, p, -bx / 2, -by / 2, bx / 2, by / 2)
    _centre(sheet, p, -bx / 2 - 5, 0, bx / 2 + 5, 0)
    _centre(sheet, p, 0, -by / 2 - 5, 0, by / 2 + 5)
    _circle(sheet, p, (0, 0), m["bore_dia"] / 2)
    _circle(sheet, p, (0, 0), m["shoulder_dia"] / 2, dash="2,1")
    s = m["mount_spacing"] / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            _circle(sheet, p, (sx * s, sy * s), m["mount_hole_dia"] / 2)

    # section A-A, through the axis
    sp = _map(105.0, 228.0, scale)
    left, right = -bx / 2, bx / 2
    _box(sheet, sp, left, 0, right, bz)
    shoulder_top = bz - m["bore_depth"]
    _seg(sheet, sp, -m["bore_dia"] / 2, bz, -m["bore_dia"] / 2, shoulder_top)
    _seg(sheet, sp, m["bore_dia"] / 2, bz, m["bore_dia"] / 2, shoulder_top)
    _seg(sheet, sp, -m["shoulder_dia"] / 2, shoulder_top, -m["shoulder_dia"] / 2, 0)
    _seg(sheet, sp, m["shoulder_dia"] / 2, shoulder_top, m["shoulder_dia"] / 2, 0)
    _seg(sheet, sp, -m["shoulder_dia"] / 2, shoulder_top, -m["bore_dia"] / 2, shoulder_top)
    _seg(sheet, sp, m["shoulder_dia"] / 2, shoulder_top, m["bore_dia"] / 2, shoulder_top)
    _centre(sheet, sp, -bx / 2 - 5, 0, bx / 2 + 5, 0)
    for sx in (-1, 1):
        x0 = sx * m["bore_dia"] / 2
        x1 = sx * bx / 2
        ax, ay = sp(min(x0, x1), bz)
        bx2, by2 = sp(max(x0, x1), 0)
        sheet.hatch(ax, ay, bx2, by2, spacing=1.8)
    sheet.text(*sp(0, bz + 6), "A-A", size=3.4, bold=True)

    dim_h(sheet, p, -bx / 2, bx / 2, -by / 2 - 9, "%.0f" % bx, -by / 2)
    dim_v(sheet, p, -by / 2, by / 2, -bx / 2 - 9, "%.0f" % by, -bx / 2)
    dim_h(sheet, p, -s, s, by / 2 + 6, "%.0f" % m["mount_spacing"], by / 2)
    dim_v(sheet, sp, 0, bz, bx / 2 + 9, "%.0f" % bz, bx / 2)
    dim_v(sheet, sp, shoulder_top, bz, bx / 2 + 21,
          "%.0f" % m["bore_depth"], bx / 2)
    dim_v(sheet, sp, 0, shoulder_top, -bx / 2 - 9,
          "%.0f" % (bz - m["bore_depth"]), -bx / 2)
    dia(sheet, p, (0, 0), m["bore_dia"] / 2, 135, "Ø%.1f H7 (B)" % m["bore_dia"],
        reach=24.0)
    dia(sheet, p, (s, s), m["mount_hole_dia"] / 2, 45,
        "4 x Ø%.1f" % m["mount_hole_dia"], reach=6.0)
    sheet.leader(*p(0, -m["shoulder_dia"] / 2), *p(-36, -42),
                 "Ø%.1f shoulder, %.0f through" % (m["shoulder_dia"], bz - m["bore_depth"]),
                 anchor="start")

    sheet.datum(*sp(-bx / 2, 0), "A", direction=(0, -1))

    sheet.fcf(195, 45, [("perpendicularity", None), ("", "Ø0.02"), ("", "A")])
    sheet.text(195, 41.5, "Bore, datum B, to A", size=2.6, anchor="start")
    sheet.fcf(195, 62, [("flatness", None), ("", "0.05")])
    sheet.text(195, 58.5, "Datum A, the face on the standoffs", size=2.6, anchor="start")
    sheet.fcf(195, 79, [("parallelism", None), ("", "0.05"), ("", "A")])
    sheet.text(195, 75.5, "Top face, the bracket foot sits on it", size=2.6, anchor="start")
    sheet.fcf(195, 96, [("position", None), ("", "Ø0.3"), ("", "A"), ("", "B")])
    sheet.text(195, 92.5, "4 x M4 standoff holes", size=2.6, anchor="start")

    sheet.notes(195, 122, (
        "1. The 17 H7 bore takes two 606 bearings, pressed in",
        "   from the top and stopped by the 12.2 shoulder.",
        "2. The 17 H7 bore is datum B. Two bearings in one bore",
        "   are coaxial by the bore, so a coaxiality control on a",
        "   second bore is not needed.",
        "3. The 12.2 shoulder bore is a clearance bore, not a fit.",
        "4. The 17 H7 fit on a 17.000 bearing outside diameter",
        "   is 0.000 to 0.018 loose, which is the bearing creep",
        "   risk in the housing.",
        "5. Break all edges 0.3 max.",
    ))

    for key, tol, kind, note in (
        ("block_x", "", "dimension", "overall"),
        ("block_y", "", "dimension", "overall"),
        ("block_z", "", "dimension", "overall"),
        ("bore_dia", "H7 +0.018/0", "tolerance", "datum B, two bearings"),
        ("bore_depth", "", "dimension", "from the top face"),
        ("shoulder_dia", "", "dimension", "clearance bore"),
        ("mount_spacing", "", "dimension", "4 holes"),
        ("mount_hole_dia", "", "dimension", "4 holes"),
    ):
        sheet.record(key, m[key], tol, kind, note)
    sheet.record("flatness_A", 0.05, "", "control", "flatness of datum A")
    sheet.record("perp_B", 0.02, "Ø", "control", "perpendicularity of B to A")
    sheet.record("parallel_top", 0.05, "", "control", "top face to A")
    sheet.record("pos_mount_holes", 0.3, "Ø", "control", "position to A B")
    return sheet


# ----------------------------------------------------------------------
# Sheet 3, shaft
# ----------------------------------------------------------------------

def sheet_shaft(m):
    sheet = Sheet("JC-103", "Shaft", "shaft", "6061-T6", "1:2.2")
    scale = 2.2
    p = _map(80.0, 250.0, scale)
    d, length = m["shaft_dia"], m["shaft_length"]
    r = d / 2.0
    flat = m["flat_across"]
    half_flat = flat / 2.0
    y_flat = flat - r
    centres = (m["flat_centre_1"], m["flat_centre_1"] + m["clamp_distance"])

    _box(sheet, p, -r, 0, r, length)
    _seg(sheet, p, 0, -4, 0, length + 4, dash="7,1.5,1,1.5", colour="#555555")
    for centre in centres:
        z0 = centre - m["flat_length"] / 2.0
        z1 = centre + m["flat_length"] / 2.0
        _seg(sheet, p, -half_flat, z0, half_flat, z0)
        _seg(sheet, p, -half_flat, z1, half_flat, z1)
        _seg(sheet, p, -half_flat, z0, -half_flat, z1)
        _seg(sheet, p, half_flat, z0, half_flat, z1)

    # section B-B at the lower flat, looking along +Z
    bp = _map(200.0, 105.0, 5.0)
    _circle(sheet, bp, (0, 0), r)
    _seg(sheet, bp, -half_flat, y_flat, half_flat, y_flat)
    _seg(sheet, bp, 0, -r - 2, 0, r + 2, dash="3,1,1,1", colour="#555555")
    sheet.text(*bp(0, r + 9), "B-B", size=3.4, bold=True)

    dim_h(sheet, p, -r, r, -13, "Ø%.0f h6 (A)" % d, -r)
    dim_v(sheet, p, 0, length, r + 20, "%.0f" % length, r)
    dim_v(sheet, p, 0, m["flat_centre_1"], -r - 11, "%.1f" % m["flat_centre_1"], -r)
    dim_v(sheet, p, m["flat_centre_1"], centres[1], -r - 11,
          "%.0f" % m["clamp_distance"], -r)
    dim_v(sheet, p, centres[1], length, -r - 11,
          "%.1f" % (length - centres[1]), -r)
    dim_v(sheet, p, centres[0] - m["flat_length"] / 2.0,
          centres[0] + m["flat_length"] / 2.0, r + 7,
          "%.0f" % m["flat_length"], half_flat)
    sheet.leader(*p(half_flat, centres[1]), *p(r + 12, centres[1] + 14),
                 "%.1f across flats (B), both flats coplanar" % flat)
    sheet.datum(*p(0, 0), "A", direction=(0, -1))

    sheet.fcf(225, 40, [("cylindricity", None), ("", "0.008")])
    sheet.text(225, 36.5, "Datum A, the 6 h6 surface", size=2.6, anchor="start")
    sheet.fcf(225, 57, [("runout", None), ("", "0.02"), ("", "A")])
    sheet.text(225, 53.5, "Total runout, both journal zones", size=2.6, anchor="start")
    sheet.fcf(225, 74, [("parallelism", None), ("", "0.02"), ("", "A")])
    sheet.text(225, 70.5, "Both flats, datum B and C", size=2.6, anchor="start")
    sheet.fcf(225, 91, [("position", None), ("", "0.05"), ("", "A"), ("", "B")])
    sheet.text(225, 87.5, "Flat C to A and B", size=2.6, anchor="start")

    sheet.notes(225, 120, (
        "1. Datum A is the 6 h6 surface. The coupling clamps the",
        "   lower flat and the handle hub grips the upper flat.",
        "2. The two flats are coplanar, both at y = 2.000. The",
        "   clamp face distance is %.0f, the length the control" % m["clamp_distance"],
        "   model uses for its coupling stiffness.",
        "3. The step at each flat end is sharp in this model. It",
        "   needs a 0.5 fillet before a part is made, and that",
        "   fillet moves the mass.",
        "4. Break all edges 0.3 max.",
    ))

    for key, tol, kind, note in (
        ("shaft_dia", "h6 0/-0.008", "tolerance", "datum A"),
        ("shaft_length", "", "dimension", "overall"),
        ("flat_across", "", "dimension", "both flats, coplanar"),
        ("flat_length", "", "dimension", "each flat"),
        ("flat_centre_1", "", "dimension", "to the lower flat"),
        ("clamp_distance", "", "dimension", "flat centre to flat centre"),
    ):
        sheet.record(key, m[key], tol, kind, note)
    sheet.record("cylindricity_A", 0.008, "", "control", "on datum A")
    sheet.record("runout_A", 0.02, "", "control", "total runout to A")
    sheet.record("parallel_flats", 0.02, "", "control", "both flats to A")
    sheet.record("pos_flat_C", 0.05, "", "control", "flat C to A B")
    return sheet


# ----------------------------------------------------------------------
# Sheet 4, handle
# ----------------------------------------------------------------------

def sheet_handle(m):
    sheet = Sheet("JC-104", "Handle", "handle", "6061-T6", "1:1.5")
    scale = 1.5
    p = _map(95.0, 190.0, scale)
    hub_r = m["hub_dia"] / 2.0
    knob_r = m["knob_dia"] / 2.0
    hub_h = m["hub_length"]
    arm_z0 = (hub_h - m["arm_thickness"]) / 2.0
    knob_z0 = (hub_h - m["knob_length"]) / 2.0

    # front view, looking along -Y: hub, arm, knob
    _box(sheet, p, -hub_r, 0, hub_r, hub_h)
    _box(sheet, p, 0, arm_z0, m["arm_length"], arm_z0 + m["arm_thickness"])
    _box(sheet, p, m["arm_length"] - knob_r, knob_z0,
         m["arm_length"] + knob_r, knob_z0 + m["knob_length"])
    _seg(sheet, p, 0, knob_z0 - 4, 0, knob_z0 + m["knob_length"] + 4,
         dash="7,1.5,1,1.5", colour="#555555")
    _seg(sheet, p, -m["bore_dia"] / 2, 0, -m["bore_dia"] / 2, hub_h, dash="2,1")
    _seg(sheet, p, m["bore_dia"] / 2, 0, m["bore_dia"] / 2, hub_h, dash="2,1")

    # end view, looking along +X
    ep = _map(255.0, 80.0, scale)
    _circle(sheet, ep, (0, 0), knob_r)
    _box(sheet, ep, -m["arm_width"] / 2, -m["arm_thickness"] / 2,
         m["arm_width"] / 2, m["arm_thickness"] / 2)
    _circle(sheet, ep, (0, 0), hub_r, dash="2,1")
    _circle(sheet, ep, (0, 0), m["bore_dia"] / 2, dash="2,1")
    _centre(sheet, ep, -knob_r - 4, 0, knob_r + 4, 0)
    _centre(sheet, ep, 0, -knob_r - 4, 0, knob_r + 4)

    dim_h(sheet, p, -hub_r, hub_r, hub_h + 8, "Ø%.0f" % m["hub_dia"], hub_h)
    dim_v(sheet, p, 0, hub_h, -hub_r - 12, "%.0f" % hub_h, -hub_r)
    dim_h(sheet, p, 0, m["arm_length"], -8, "%.0f" % m["arm_length"], 0)
    dim_v(sheet, p, knob_z0, knob_z0 + m["knob_length"], m["arm_length"] + knob_r + 12,
          "%.0f" % m["knob_length"], m["arm_length"] + knob_r)
    dim_h(sheet, p, m["arm_length"] - knob_r, m["arm_length"] + knob_r,
          knob_z0 + m["knob_length"] + 10, "Ø%.0f" % m["knob_dia"],
          m["arm_length"] + knob_r)
    dim_v(sheet, ep, -m["arm_width"] / 2, m["arm_width"] / 2,
          -knob_r - 12, "%.0f (C)" % m["arm_width"], -knob_r)
    dim_h(sheet, ep, -m["arm_thickness"] / 2, m["arm_thickness"] / 2,
          -knob_r - 10, "%.0f" % m["arm_thickness"], -knob_r)
    dia(sheet, ep, (0, 0), m["bore_dia"] / 2, 135, "Ø%.0f H7 (A)" % m["bore_dia"],
        reach=10.0)

    sheet.fcf(240, 118, [("cylindricity", None), ("", "0.008")])
    sheet.text(240, 114.5, "Hub bore, datum A", size=2.6, anchor="start")
    sheet.fcf(240, 135, [("perpendicularity", None), ("", "0.05"), ("", "A")])
    sheet.text(240, 131.5, "Hub end face, datum B", size=2.6, anchor="start")
    sheet.fcf(240, 152, [("position", None), ("", "0.2"), ("", "A"), ("", "B"), ("", "C")])
    sheet.text(240, 148.5, "Arm and knob to A B C", size=2.6, anchor="start")

    sheet.notes(240, 172, (
        "1. Datum A is the hub bore. Datum B is the hub end",
        "   face, z = 64 in the assembly. Datum C is the +Y",
        "   arm side.",
        "2. The bore is 6 H7 on a 6 h6 shaft. It is plain in",
        "   this model: no clamp slit, screw or key. As drawn",
        "   the handle carries no torque. It needs a clamp or",
        "   a pin, and that is a shape change and a mass change.",
        "3. The arm sits along +X. The 0.05 degree budget is",
        "   at the sensor, and docs/tolerance_stack_up.md",
        "   carries it.",
    ))

    for key, tol, kind, note in (
        ("hub_dia", "", "dimension", "overall"),
        ("hub_length", "", "dimension", "overall"),
        ("bore_dia", "H7 +0.012/0", "tolerance", "datum A"),
        ("arm_length", "", "dimension", "hub axis to knob axis"),
        ("arm_width", "", "dimension", "overall"),
        ("arm_thickness", "", "dimension", "overall"),
        ("knob_dia", "", "dimension", "overall"),
        ("knob_length", "", "dimension", "overall"),
    ):
        sheet.record(key, m[key], tol, kind, note)
    sheet.record("cylindricity_A", 0.008, "", "control", "on datum A")
    sheet.record("perp_B", 0.05, "", "control", "hub end face to A")
    sheet.record("pos_arm", 0.2, "", "control", "arm to A B C")
    return sheet


# ----------------------------------------------------------------------
# Sheet 5, encoder bracket
# ----------------------------------------------------------------------

def sheet_encoder_bracket(m):
    sheet = Sheet("JC-105", "Encoder bracket", "encoder_bracket", "6061-T6", "1:1.8")
    scale = 1.8
    p = _map(105.0, 100.0, scale)
    fx, fy, t = m["foot_x"], m["foot_y"], m["plate_t"]
    leg_x0 = m["leg_x0"]
    leg_x1 = m["leg_x1"]

    _box(sheet, p, -fx / 2, -fy / 2, fx / 2, fy / 2)
    _box(sheet, p, leg_x0, -fy / 2, leg_x1, fy / 2)
    _circle(sheet, p, (0, 0), m["foot_hole_dia"] / 2)
    _centre(sheet, p, -fx / 2 - 5, 0, fx / 2 + 5, 0)
    _centre(sheet, p, 0, -fy / 2 - 5, 0, fy / 2 + 5)
    for sy in (-1, 1):
        _circle(sheet, p, (m["sensor_x"], m["sensor_spacing"] / 2.0 * sy),
                m["sensor_hole_dia"] / 2)
        _centre(sheet, p, m["sensor_x"] - 3, m["sensor_spacing"] / 2.0 * sy,
                m["sensor_x"] + 3, m["sensor_spacing"] / 2.0 * sy)
    sheet.text(*p(-fx / 2, fy / 2 + 5), "PLAN", size=3.2, bold=True)

    # front view, looking along -Y
    fp = _map(105.0, 215.0, scale)
    _box(sheet, fp, -fx / 2, 0, fx / 2, t)
    _box(sheet, fp, leg_x0, 0, leg_x1, m["leg_height"])
    _seg(sheet, fp, -m["foot_hole_dia"] / 2, 0, -m["foot_hole_dia"] / 2, t, dash="2,1")
    _seg(sheet, fp, m["foot_hole_dia"] / 2, 0, m["foot_hole_dia"] / 2, t, dash="2,1")
    sheet.text(*fp(-fx / 2, m["leg_height"] + 5), "FRONT", size=3.2, bold=True)

    dim_h(sheet, p, -fx / 2, fx / 2, -fy / 2 - 9, "%.0f" % fx, -fy / 2)
    dim_v(sheet, p, -fy / 2, fy / 2, -fx / 2 - 9, "%.0f" % fy, -fx / 2)
    dim_v(sheet, fp, 0, m["leg_height"], leg_x1 + 9, "%.0f" % m["leg_height"], leg_x1)
    dim_v(sheet, fp, 0, t, leg_x1 + 21, "%.0f" % t, leg_x1)
    dim_h(sheet, p, 0, m["sensor_x"], fy / 2 + 9, "%.1f" % m["sensor_x"], 0)
    dim_v(sheet, p, -m["sensor_spacing"] / 2.0, m["sensor_spacing"] / 2.0,
          m["sensor_x"] + 10, "%.0f" % m["sensor_spacing"], m["sensor_x"])
    dia(sheet, p, (0, 0), m["foot_hole_dia"] / 2, 135,
        "Ø%.1f H8 (B)" % m["foot_hole_dia"], reach=12.0)
    dia(sheet, p, (m["sensor_x"], m["sensor_spacing"] / 2.0), m["sensor_hole_dia"] / 2,
        45, "2 x Ø%.1f" % m["sensor_hole_dia"], reach=8.0)

    sheet.datum(*fp(-fx / 2, 0), "A", direction=(0, -1))

    sheet.fcf(195, 45, [("flatness", None), ("", "0.05")])
    sheet.text(195, 41.5, "Datum A, the foot face on the housing", size=2.6, anchor="start")
    sheet.fcf(195, 62, [("perpendicularity", None), ("", "Ø0.05"), ("", "A")])
    sheet.text(195, 58.5, "Foot hole, datum B, to A", size=2.6, anchor="start")
    sheet.fcf(195, 79, [("perpendicularity", None), ("", "0.1"), ("", "A")])
    sheet.text(195, 75.5, "Leg face, datum C, to A", size=2.6, anchor="start")
    sheet.fcf(195, 96, [("position", None), ("", "Ø0.2"), ("", "A"), ("", "B"), ("", "C")])
    sheet.text(195, 92.5, "2 sensor holes to A B C", size=2.6, anchor="start")

    sheet.notes(195, 124, (
        "NONCONFORMANCE 1. The sensor holes are %.1f from the joint axis."
        % m["sensor_x"],
        "The AS5600 must sit within 0.5 mm of that axis. As drawn the",
        "bracket cannot read the joint angle. docs/tolerance_stack_up.md,",
        "chain 2, holds the number.",
        "",
        "NONCONFORMANCE 2. The foot has no fastening holes. The bracket",
        "rests on the housing top face and is located only by the shaft in",
        "the %.1f hole. Any fixing in the foot needs a location feature, or" % m["foot_hole_dia"],
        "the 0.200 mm clearance is lost: chain 1, case fixed_with_m3.",
        "",
        "CLEARANCE. Ø%.1f H8 on a Ø6 h6 shaft gives %.3f to %.3f mm on the"
        % (m["foot_hole_dia"], m["clearance_min"], m["clearance_max"]),
        "radius while the foot is free in X and Y. The minimum is the",
        "requirement and the margin is zero.",
    ))

    for key, tol, kind, note in (
        ("foot_x", "", "dimension", "overall"),
        ("foot_y", "", "dimension", "overall"),
        ("plate_t", "", "dimension", "overall"),
        ("leg_height", "", "dimension", "overall"),
        ("foot_hole_dia", "H8 +0.022/0", "tolerance", "datum B"),
        ("sensor_hole_dia", "", "dimension", "2 holes"),
        ("sensor_spacing", "", "dimension", "2 holes"),
        ("sensor_x", "", "dimension", "from datum B, nonconformance"),
    ):
        sheet.record(key, m[key], tol, kind, note)
    sheet.record("flatness_A", 0.05, "", "control", "flatness of datum A")
    sheet.record("perp_B", 0.05, "Ø", "control", "foot hole to A")
    sheet.record("perp_C", 0.1, "", "control", "leg face to A")
    sheet.record("pos_sensor_holes", 0.2, "Ø", "control", "position to A B C")
    return sheet


# ----------------------------------------------------------------------
# Sheet 6, assembly datums
# ----------------------------------------------------------------------

def sheet_assembly(m):
    sheet = Sheet("JC-100", "Assembly, datums and interfaces", "assembly",
                  "five machined parts", "1:1.5")
    scale = 1.5
    p = _map(120.0, 245.0, scale)

    def box(x0, z0, x1, z1, **kwargs):
        _box(sheet, p, x0, z0, x1, z1, **kwargs)

    z = m["z"]
    plate_half = 50.0
    box(-plate_half, z["plate"][0], plate_half, z["plate"][1])
    box(-25, z["housing"][0], 25, z["housing"][1])
    box(-15, z["bracket"][0], 20, z["bracket"][1], dash="3,1.5")
    box(-3.5, z["shaft"][0], 3.5, z["shaft"][1])
    box(-10, z["coupling"][0], 10, z["coupling"][1])
    box(-10, z["handle_hub"][0], 10, z["handle_hub"][1])
    box(10, 69.0, 60.0, 79.0)
    box(45, z["knob"][0], 75, z["knob"][1])
    _seg(sheet, p, 0, -14, 0, z["knob"][1] + 6, dash="7,1.5,1,1.5", colour="#555555")

    # z levels, one chain on the left
    levels = (z["plate"][1], z["housing"][0], z["housing"][1],
              z["handle_hub"][0], z["handle_hub"][1], z["knob"][1])
    previous = 0.0
    for level in levels:
        dim_v(sheet, p, previous, level, -56, "%.0f" % level, -plate_half)
        previous = level

    sheet.datum(*p(-40, 0), "A", direction=(0, -1))
    sheet.datum(*p(0, 0), "B", direction=(0, -1))
    sheet.datum(*p(16, 0), "C", direction=(0, -1))
    sheet.text(*p(0, z["plate"][0] - 22), "A  B  C, the plate datums", size=2.6)

    sheet.text(245, 34, "Assembly datum scheme", size=3.6, bold=True, anchor="start")
    sheet.notes(245, 46, (
        "A  motor seating face, z = 0, the plate bottom face",
        "B  22 H7 pilot bore, the motor and shaft axis",
        "C  the +X motor hole on the 32 bolt circle",
        "",
        "Every part datum hangs off these three. The plate",
        "carries A and B. The housing carries its own A on",
        "the standoff face and its B on the 17 H7 bore. The",
        "shaft carries A on the 6 h6 surface. The handle",
        "carries A on the 6 H7 hub bore. The bracket carries",
        "A on the foot face and B on the 6.4 hole.",
        "",
        "The frame from A to the knob is %.0f mm, under the"
        % z["knob"][1],
        "160 mm envelope. Key levels, mm: plate 0 to 8,",
        "housing 40 to 58, bracket 40 to 65, shaft 19 to 89,",
        "hub 64 to 84, knob top %.0f." % z["knob"][1],
    ))
    sheet.text(245, 148, "Chain 1, radial gap, 0.200 mm", size=2.8, anchor="start", bold=True)
    sheet.notes(245, 155, (
        "The shaft in the %.1f foot hole. As drawn the foot is"
        % m["foot_hole_dia"],
        "free in X and Y, so the hole centres on the shaft and",
        "the gap is set by the two sizes alone: %.3f to %.3f mm."
        % (m["clearance_min"], m["clearance_max"]),
    ))
    sheet.text(245, 176, "Chain 2, angle at the handle, 0.050 deg", size=2.8,
               anchor="start", bold=True)
    sheet.notes(245, 183, (
        "The sensor sits %.1f mm from the joint axis, against a"
        % m["sensor_x"],
        "0.5 mm limit. The angle cannot be carried until the",
        "sensor moves onto the axis.",
    ))

    sheet.record("overall_height", z["knob"][1], "", "dimension", "plate face to knob top")
    for key in ("plate", "housing", "bracket", "shaft", "coupling", "handle_hub", "knob"):
        sheet.record("z_" + key, z[key][0], "", "dimension", "bottom face, z mm")
        sheet.record("z_" + key + "_top", z[key][1], "", "dimension", "top face, z mm")
    sheet.record("gap_min", m["clearance_min"], "", "result", "chain 1 as drawn")
    sheet.record("gap_max", m["clearance_max"], "", "result", "chain 1 as drawn")
    sheet.record("sensor_x", m["sensor_x"], "", "result", "chain 2 as drawn")
    return sheet


SHEET_BUILDERS = (
    ("mount_plate", sheet_mount_plate),
    ("bearing_housing", sheet_bearing_housing),
    ("shaft", sheet_shaft),
    ("handle", sheet_handle),
    ("encoder_bracket", sheet_encoder_bracket),
    ("assembly", sheet_assembly),
)


def build_sheets(measured, assembly):
    """Return every sheet, in order. measured maps a part name to its dict."""
    sheets = []
    for name, builder in SHEET_BUILDERS:
        if name == "assembly":
            sheet = builder(assembly)
        else:
            sheet = builder(measured[name])
        sheet.frame()
        sheets.append(sheet)
    return sheets
