"""Day 5 drawing sheets. A3 landscape, third angle, SVG, units mm.

Every dimension on a sheet is a number measured on the built solid, passed in
by tools/make_drawing.py. Nothing here types a size that a part script owns, so
a sheet cannot disagree with the part. The tolerances and the GD&T values are
design choices and they live in this file, next to the control that carries
them.

The sheets use a small vector kit: lines, circles, dimension lines with arrows,
datum triangles, and feature control frames drawn as six simple glyphs.
"""

import math

PAPER_W = 420.0
PAPER_H = 297.0
MARGIN = 10.0
INK = "#000000"
GREY = "#555555"
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

THIN = 0.25
THICK = 0.45

# ISO 1101 symbols, drawn as strokes so the sheet does not need a symbol font.
GLYPHS = (
    "flatness",
    "perpendicularity",
    "position",
    "parallelism",
    "cylindricity",
    "runout",
)


def _fmt(value, places=3):
    text = ("%." + str(places) + "f") % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


class Sheet:
    """One A3 sheet: paper coordinates in mm, origin top left, y down."""

    def __init__(self, number, title, part, material, scale):
        self.number = number
        self.title = title
        self.part = part
        self.material = material
        self.scale = scale
        self.items = []
        self.rows = []

    # -- primitives ------------------------------------------------------

    def line(self, x1, y1, x2, y2, width=THIN, dash=None, colour=INK):
        style = ' stroke="%s" stroke-width="%.2f"' % (colour, width)
        if dash:
            style += ' stroke-dasharray="%s"' % dash
        self.items.append(
            '<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"%s/>' % (x1, y1, x2, y2, style)
        )

    def rect(self, x0, y0, x1, y1, width=THICK, dash=None, fill="none"):
        style = ' fill="%s" stroke="%s" stroke-width="%.2f"' % (fill, INK, width)
        if dash:
            style += ' stroke-dasharray="%s"' % dash
        self.items.append(
            '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f"%s/>'
            % (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), style)
        )

    def circle(self, cx, cy, r, width=THICK, dash=None):
        style = ' fill="none" stroke="%s" stroke-width="%.2f"' % (INK, width)
        if dash:
            style += ' stroke-dasharray="%s"' % dash
        self.items.append(
            '<circle cx="%.2f" cy="%.2f" r="%.2f"%s/>' % (cx, cy, r, style)
        )

    def path(self, data, width=THIN, fill="none", dash=None):
        style = ' fill="%s" stroke="%s" stroke-width="%.2f"' % (fill, INK, width)
        if dash:
            style += ' stroke-dasharray="%s"' % dash
        self.items.append('<path d="%s"%s/>' % (data, style))

    def polyline(self, points, width=THIN, dash=None):
        data = " ".join("%.2f,%.2f" % point for point in points)
        self.path("M" + data.replace(" ", " L"), width=width, dash=dash)

    def text(self, x, y, value, size=3.2, anchor="middle", bold=False, colour=INK):
        weight = ' font-weight="bold"' if bold else ""
        self.items.append(
            '<text x="%.2f" y="%.2f" font-family="%s" font-size="%.2f" '
            'fill="%s" text-anchor="%s"%s>%s</text>'
            % (x, y, FONT, size, colour, anchor, weight, _escape(value))
        )

    def arrow(self, x, y, direction, length=1.8, width=0.55):
        """Filled arrowhead with its tip at (x, y) pointing along direction."""
        dx, dy = direction
        norm = math.hypot(dx, dy) or 1.0
        dx, dy = dx / norm, dy / norm
        bx, by = x - dx * length, y - dy * length
        px, py = -dy * width / 2.0, dx * width / 2.0
        points = [(x, y), (bx + px, by + py), (bx - px, by - py)]
        data = " ".join("%.2f,%.2f" % point for point in points)
        self.items.append('<polygon points="%s" fill="%s"/>' % (data, INK))

    def hatch(self, x0, y0, x1, y1, spacing=2.2):
        """45 degree section lines inside a rectangle."""
        left, right = min(x0, x1), max(x0, x1)
        top, bottom = min(y0, y1), max(y0, y1)
        height = bottom - top
        start = left - height
        while start < right:
            ax, ay = start, bottom
            bx, by = start + height, top
            # clip the segment to the rectangle
            if ax < left:
                ax, ay = left, bottom - (left - start)
            if bx > right:
                bx, by = right, top + (start + height - right)
            if ax < right and bx > left:
                self.line(ax, ay, bx, by, width=0.18)
            start += spacing

    # -- dimensions ------------------------------------------------------

    def dim_h(self, x1, x2, y, label, y_from, size=2.9, outside=False):
        """Horizontal dimension, paper coordinates, extension lines from y_from."""
        sign = 1.0 if y >= y_from else -1.0
        for x in (x1, x2):
            self.line(x, y_from, x, y + sign * 2.5, width=0.18, colour=GREY)
        if outside or abs(x2 - x1) < 9.0:
            self.line(x1 - 4.0, y, x2 + 4.0, y, width=0.18)
            self.arrow(x1, y, (-1, 0), length=1.6, width=0.5)
            self.arrow(x2, y, (1, 0), length=1.6, width=0.5)
        else:
            self.line(x1, y, x2, y, width=0.18)
            self.arrow(x1, y, (-1, 0), length=1.6, width=0.5)
            self.arrow(x2, y, (1, 0), length=1.6, width=0.5)
        self.text((x1 + x2) / 2.0, y - 1.2, label, size=size)

    def dim_v(self, y1, y2, x, label, x_from, size=2.9, outside=False):
        """Vertical dimension, paper coordinates, extension lines from x_from."""
        sign = 1.0 if x >= x_from else -1.0
        for y in (y1, y2):
            self.line(x_from, y, x + sign * 2.5, y, width=0.18, colour=GREY)
        if outside or abs(y2 - y1) < 9.0:
            self.line(x, y1 - 4.0, x, y2 + 4.0, width=0.18)
            self.arrow(x, y1, (0, -1), length=1.6, width=0.5)
            self.arrow(x, y2, (0, 1), length=1.6, width=0.5)
        else:
            self.line(x, y1, x, y2, width=0.18)
            self.arrow(x, y1, (0, -1), length=1.6, width=0.5)
            self.arrow(x, y2, (0, 1), length=1.6, width=0.5)
        cy = (y1 + y2) / 2.0
        self.items.append(
            '<text x="%.2f" y="%.2f" font-family="%s" font-size="%.2f" fill="%s" '
            'text-anchor="middle" transform="rotate(-90 %.2f %.2f)">%s</text>'
            % (x - 1.2, cy, FONT, size, INK, x - 1.2, cy, _escape(label))
        )

    def leader(self, x, y, tx, ty, label, size=2.9, anchor="start"):
        self.line(x, y, tx, ty, width=0.18)
        shelf = 4.0 if anchor == "start" else -4.0
        self.line(tx, ty, tx + shelf, ty, width=0.18)
        self.arrow(x, y, (x - tx, y - ty))
        self.text(tx + shelf + (1.0 if anchor == "start" else -1.0), ty - 1.0,
                  label, size=size, anchor=anchor)

    def datum(self, x, y, letter, direction=(0, 1), size=6.0):
        """Datum triangle sitting on a feature, with its letter in a box."""
        dx, dy = direction
        norm = math.hypot(dx, dy) or 1.0
        dx, dy = dx / norm, dy / norm
        base_x, base_y = x - dx * size, y - dy * size
        px, py = -dy * size / 2.0, dx * size / 2.0
        points = [(x, y), (base_x + px, base_y + py), (base_x - px, base_y - py)]
        data = " ".join("%.2f,%.2f" % point for point in points)
        self.items.append('<polygon points="%s" fill="none" stroke="%s" stroke-width="%.2f"/>'
                          % (data, INK, THIN))
        bx = base_x + dx * 6.0
        by = base_y + dy * 6.0
        self.rect(bx - 3.2, by - 3.2, bx + 3.2, by + 3.2, width=0.3)
        self.text(bx, by + 1.2, letter, size=3.4, bold=True)

    def fcf(self, x, y, cells, height=5.4):
        """Feature control frame. cells is a list of (glyph or None, text)."""
        cursor = x
        for glyph, value in cells:
            if glyph:
                width = height
                self.rect(cursor, y, cursor + width, y + height, width=0.3)
                _glyph(self, glyph, cursor, y, width, height)
                cursor += width
            if value is not None:
                width = max(10.0, 1.55 * len(value) + 3.0)
                self.rect(cursor, y, cursor + width, y + height, width=0.3)
                self.text(cursor + width / 2.0, y + height / 2.0 + 1.2, value, size=3.0)
                cursor += width

    def notes(self, x, y, lines, size=2.8, leading=4.2):
        for index, line in enumerate(lines):
            self.text(x, y + index * leading, line, size=size, anchor="start")

    def record(self, feature, nominal, tolerance="", kind="dimension", note=""):
        self.rows.append(
            (self.number, self.part, feature, _fmt(nominal), tolerance, kind, note)
        )

    # -- the sheet frame -------------------------------------------------

    def frame(self, note_lines=()):
        self.rect(MARGIN, MARGIN, PAPER_W - MARGIN, PAPER_H - MARGIN, width=0.6)
        # zone marks
        for index in range(8):
            x = MARGIN + (PAPER_W - 2 * MARGIN) / 8.0 * (index + 0.5)
            self.text(x, MARGIN - 2.4, str(index + 1), size=2.4)
            self.text(x, PAPER_H - MARGIN + 6.2, str(index + 1), size=2.4)

        bx0, by0 = 288.0, 240.0
        self.rect(bx0, by0, PAPER_W - MARGIN, PAPER_H - MARGIN, width=0.5)
        self.line(bx0, by0 + 9.0, PAPER_W - MARGIN, by0 + 9.0, width=0.3)
        self.line(bx0, by0 + 17.0, PAPER_W - MARGIN, by0 + 17.0, width=0.3)
        self.line(bx0, by0 + 24.0, PAPER_W - MARGIN, by0 + 24.0, width=0.3)
        self.line(bx0, by0 + 31.0, PAPER_W - MARGIN, by0 + 31.0, width=0.3)
        self.line(bx0, by0 + 38.0, PAPER_W - MARGIN, by0 + 38.0, width=0.3)
        self.text(bx0 + 2.0, by0 + 6.2, "joint-cad-fea", size=4.2, anchor="start", bold=True)
        self.text(PAPER_W - MARGIN - 2.0, by0 + 6.2, self.number, size=3.4, anchor="end")
        self.text(bx0 + 2.0, by0 + 14.4, self.title, size=3.6, anchor="start", bold=True)
        self.text(bx0 + 2.0, by0 + 21.6, "Part: " + self.part, size=2.8, anchor="start")
        self.text(bx0 + 2.0, by0 + 28.4, "Material: " + self.material, size=2.8, anchor="start")
        self.text(bx0 + 2.0, by0 + 35.0, "Scale " + self.scale + "   Units mm", size=2.8,
                  anchor="start")
        self.text(bx0 + 2.0, by0 + 43.0, "Third angle.  ISO 2768-m general tolerance.",
                  size=2.5, anchor="start")
        self.text(PAPER_W - MARGIN - 2.0, by0 + 35.0, "2026-12-13", size=2.8, anchor="end")
        self.text(PAPER_W - MARGIN - 2.0, by0 + 43.0, "D. Joshi", size=2.8, anchor="end")
        if note_lines:
            self.notes(bx0 + 2.0, by0 - 4.0, note_lines)

    def save(self, path):
        head = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" '
            'viewBox="0 0 %d %d">\n<rect width="100%%" height="100%%" fill="#ffffff"/>\n'
            % (PAPER_W, PAPER_H, PAPER_W, PAPER_H)
        )
        body = "\n".join(self.items)
        tail = "\n</svg>\n"
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(head + body + tail)
        return path


def _escape(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _glyph(sheet, kind, x, y, w, h):
    """Draw an ISO 1101 symbol inside a cell x..x+w, y..y+h."""
    cx, cy = x + w / 2.0, y + h / 2.0
    if kind == "flatness":
        sheet.line(cx - 2.4, cy + 1.1, cx + 1.2, cy + 1.1, 0.2)
        sheet.line(cx - 1.2, cy - 1.1, cx + 2.4, cy - 1.1, 0.2)
        sheet.line(cx - 2.4, cy + 1.1, cx - 1.2, cy - 1.1, 0.2)
        sheet.line(cx + 1.2, cy + 1.1, cx + 2.4, cy - 1.1, 0.2)
    elif kind == "perpendicularity":
        sheet.line(cx - 2.0, cy - 1.7, cx - 2.0, cy + 1.8, 0.2)
        sheet.line(cx - 2.0, cy + 1.8, cx + 2.3, cy + 1.8, 0.2)
    elif kind == "position":
        sheet.circle(cx, cy, 1.6, width=0.2)
        sheet.line(cx - 2.6, cy, cx + 2.6, cy, 0.2)
        sheet.line(cx, cy - 2.1, cx, cy + 2.1, 0.2)
    elif kind == "parallelism":
        sheet.line(cx - 2.2, cy + 1.8, cx - 0.6, cy - 1.7, 0.2)
        sheet.line(cx + 0.4, cy + 1.8, cx + 2.0, cy - 1.7, 0.2)
    elif kind == "cylindricity":
        sheet.circle(cx, cy, 1.4, width=0.2)
        sheet.line(cx - 2.7, cy + 1.9, cx - 1.6, cy - 1.9, 0.2)
        sheet.line(cx + 1.6, cy + 1.9, cx + 2.7, cy - 1.9, 0.2)
    elif kind == "runout":
        sheet.line(cx - 2.4, cy - 1.9, cx + 0.4, cy + 1.2, 0.2)
        sheet.arrow(cx + 0.4, cy + 1.2, (0.4, 1.0), length=1.2, width=0.4)


class _View:
    """Maps part coordinates to paper for one view, and remembers the scale."""

    def __init__(self, cx, cy, scale):
        self.cx = cx
        self.cy = cy
        self.scale = scale

    def __call__(self, x, y):
        return (self.cx + self.scale * x, self.cy - self.scale * y)


_map = _View


def _circle(sheet, p, centre, radius, **kwargs):
    px, py = p(*centre)
    sheet.circle(px, py, radius * p.scale, **kwargs)


def _box(sheet, p, x0, y0, x1, y1, **kwargs):
    ax, ay = p(x0, y0)
    bx, by = p(x1, y1)
    sheet.rect(ax, ay, bx, by, **kwargs)


def _seg(sheet, p, x1, y1, x2, y2, **kwargs):
    ax, ay = p(x1, y1)
    bx, by = p(x2, y2)
    sheet.line(ax, ay, bx, by, **kwargs)


def _centre(sheet, p, x1, y1, x2, y2):
    ax, ay = p(x1, y1)
    bx, by = p(x2, y2)
    sheet.line(ax, ay, bx, by, width=0.18, dash="7,1.5,1,1.5", colour=GREY)


def dim_h(sheet, p, x1, x2, y, label, y_from, **kwargs):
    ax, ay = p(x1, y)
    bx, _by = p(x2, y)
    _fx, fy = p(0, y_from)
    sheet.dim_h(ax, bx, ay, label, fy, **kwargs)


def dim_v(sheet, p, y1, y2, x, label, x_from, **kwargs):
    _ax, ay = p(x, y1)
    _bx, by = p(x, y2)
    fx, _fy = p(x_from, 0)
    sheet.dim_v(ay, by, p(x, y1)[0], label, fx, **kwargs)


def dia(sheet, p, centre, radius, angle_deg, label, reach=16.0, size=2.9):
    angle = math.radians(angle_deg)
    x0, y0 = p(centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle))
    x1, y1 = p(centre[0] + (radius + 4.0) * math.cos(angle),
                centre[1] + (radius + 4.0) * math.sin(angle))
    sheet.line(x0, y0, x1, y1, width=0.18)
    sheet.arrow(x0, y0, (x0 - x1, y0 - y1))
    shelf = reach if math.cos(angle) >= 0 else -reach
    sheet.line(x1, y1, x1 + shelf, y1, width=0.18)
    sheet.text(x1 + shelf + (1.0 if shelf > 0 else -1.0), y1 - 1.0, label, size=size,
               anchor="start" if shelf > 0 else "end")


def view_label(sheet, x, y, text):
    sheet.text(x, y, text, size=3.4, bold=True, anchor="start")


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
