"""Write the A3 sheets to PDF, with nothing outside the Python standard library.

`cad/drawing.py` writes each sheet as SVG in a small subset: line, rect, circle,
polygon and text, plus a rotate transform on the vertical labels. This module
reads that subset back and writes A3 landscape PDF pages, so a reader with no
CAD licence can open and print the drawing set at 1:1. The strokes stay vector.

The PDF uses the standard Helvetica font, because a PDF reader has it and an
embedded DejaVu subset would add a font file to every build. Helvetica and
DejaVu Sans do not have the same glyph widths, so a centred label can sit a
fraction of a millimetre away from where the SVG puts it. The box, the arrow and
the number are the same; the gap before the number is not to a tenth.

`to_png` is the same walk with Pillow as the brush, for a screen image of a sheet.
It is optional: the PDF is the released artefact and it needs no package.
"""

import math
import re
import xml.etree.ElementTree as ET

MM_TO_PT = 72.0 / 25.4
PAPER_W_MM = 420.0
PAPER_H_MM = 297.0
PAGE_W_PT = PAPER_W_MM * MM_TO_PT
PAGE_H_PT = PAPER_H_MM * MM_TO_PT
SVG_NS = "{http://www.w3.org/2000/svg}"

# Helvetica advance widths, 1/1000 em, ASCII 32 to 126. The standard 14 font is
# not embedded, so these are the numbers a reader will use.
_HELVETICA = (
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278,
    278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584,
    584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556,
    833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278,
    278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222,
    500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500,
    500, 334, 260, 334, 584,
)
_EXTRA_WIDTHS = {"\u00b0": 400, "\u00d8": 778, "\u00b1": 584, "\u00d7": 584,
                 "\u00b5": 556, "\u2013": 556, "\u2014": 1000, "\u03a6": 763}


def _width_em(text):
    total = 0
    for char in text:
        code = ord(char)
        if 32 <= code <= 126:
            total += _HELVETICA[code - 32]
        else:
            total += _EXTRA_WIDTHS.get(char, 556)
    return total / 1000.0


def _colour(value):
    """'#555555' to (0.333, 0.333, 0.333), or None for no paint."""
    if not value or value in ("none", "transparent"):
        return None
    value = value.strip()
    if not value.startswith("#"):
        return (0.0, 0.0, 0.0)
    value = value[1:]
    if len(value) == 3:
        value = "".join(part * 2 for part in value)
    return tuple(int(value[index:index + 2], 16) / 255.0 for index in (0, 2, 4))


def _number(node, name, default=0.0):
    try:
        return float(node.get(name, default))
    except (TypeError, ValueError):
        return float(default)


_ROTATE = re.compile(r"rotate\(\s*([-0-9.]+)[ ,]+([-0-9.]+)[ ,]+([-0-9.]+)\s*\)")


def read_ops(path):
    """Read one sheet back into a list of drawing ops, in paper millimetres."""
    root = ET.parse(path).getroot()
    ops = []
    for node in root:
        tag = node.tag.replace(SVG_NS, "")
        if tag == "rect":
            ops.append({
                "kind": "rect",
                "x": _number(node, "x"), "y": _number(node, "y"),
                "w": _number(node, "width"), "h": _number(node, "height"),
                "stroke": _colour(node.get("stroke")),
                "fill": _colour(node.get("fill")),
                "width": _number(node, "stroke-width", 0.25),
                "dash": node.get("stroke-dasharray"),
            })
        elif tag == "line":
            ops.append({
                "kind": "line",
                "x1": _number(node, "x1"), "y1": _number(node, "y1"),
                "x2": _number(node, "x2"), "y2": _number(node, "y2"),
                "stroke": _colour(node.get("stroke")),
                "width": _number(node, "stroke-width", 0.25),
                "dash": node.get("stroke-dasharray"),
            })
        elif tag == "circle":
            ops.append({
                "kind": "circle",
                "cx": _number(node, "cx"), "cy": _number(node, "cy"),
                "r": _number(node, "r"),
                "stroke": _colour(node.get("stroke")),
                "fill": _colour(node.get("fill")),
                "width": _number(node, "stroke-width", 0.25),
                "dash": node.get("stroke-dasharray"),
            })
        elif tag == "polygon":
            points = []
            for pair in (node.get("points") or "").split():
                if "," in pair:
                    ax, ay = pair.split(",", 1)
                    points.append((float(ax), float(ay)))
            ops.append({
                "kind": "polygon", "points": points,
                "stroke": _colour(node.get("stroke")),
                "fill": _colour(node.get("fill")),
                "width": _number(node, "stroke-width", 0.25),
                "dash": node.get("stroke-dasharray"),
            })
        elif tag == "path":
            points = []
            for token in (node.get("d") or "").replace("M", " ").replace("L", " ").split():
                if "," in token:
                    ax, ay = token.split(",", 1)
                    points.append((float(ax), float(ay)))
            ops.append({
                "kind": "polygon", "points": points,
                "stroke": _colour(node.get("stroke")),
                "fill": _colour(node.get("fill")),
                "width": _number(node, "stroke-width", 0.25),
                "dash": node.get("stroke-dasharray"),
            })
        elif tag == "text":
            angle, rx, ry = 0.0, 0.0, 0.0
            match = _ROTATE.search(node.get("transform") or "")
            if match:
                angle, rx, ry = (float(match.group(index)) for index in (1, 2, 3))
            ops.append({
                "kind": "text",
                "x": _number(node, "x"), "y": _number(node, "y"),
                "text": "".join(node.itertext()),
                "size": _number(node, "font-size", 3.0),
                "anchor": node.get("text-anchor", "start"),
                "bold": node.get("font-weight") == "bold",
                "colour": _colour(node.get("fill")) or (0.0, 0.0, 0.0),
                "angle": angle, "rx": rx, "ry": ry,
            })
    return ops


def _pdf_point(x, y):
    return x * MM_TO_PT, (PAPER_H_MM - y) * MM_TO_PT


def _paint(op, stroking):
    colour = op.get("stroke") if stroking else op.get("fill")
    key = "RG" if stroking else "rg"
    return "%.3f %.3f %.3f %s" % (colour[0], colour[1], colour[2], key)


def _path_ops(op):
    """The page ops that draw one op as a path, without paint."""
    out = []
    if op["kind"] == "line":
        ax, ay = _pdf_point(op["x1"], op["y1"])
        bx, by = _pdf_point(op["x2"], op["y2"])
        out.append("%.3f %.3f m %.3f %.3f l" % (ax, ay, bx, by))
    elif op["kind"] == "rect":
        x0, y0 = _pdf_point(op["x"], op["y"])
        x1, y1 = _pdf_point(op["x"] + op["w"], op["y"] + op["h"])
        out.append("%.3f %.3f m %.3f %.3f l %.3f %.3f l %.3f %.3f l h"
                   % (x0, y0, x1, y0, x1, y1, x0, y1))
    elif op["kind"] == "circle":
        cx, cy = _pdf_point(op["cx"], op["cy"])
        r = op["r"] * MM_TO_PT
        k = 0.5522847498 * r
        out.append("%.3f %.3f m" % (cx + r, cy))
        out.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                   % (cx + r, cy + k, cx + k, cy + r, cx, cy + r))
        out.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                   % (cx - k, cy + r, cx - r, cy + k, cx - r, cy))
        out.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                   % (cx - r, cy - k, cx - k, cy - r, cx, cy - r))
        out.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                   % (cx + k, cy - r, cx + r, cy - k, cx + r, cy))
    elif op["kind"] == "polygon":
        points = op["points"]
        if not points:
            return out
        ax, ay = _pdf_point(*points[0])
        out.append("%.3f %.3f m" % (ax, ay))
        for point in points[1:]:
            bx, by = _pdf_point(*point)
            out.append("%.3f %.3f l" % (bx, by))
    return out


def _op_content(op):
    if op["kind"] == "text":
        return _text_content(op)
    path = _path_ops(op)
    if not path:
        return ""
    out = ["q"]
    width = op.get("width", 0.25) * MM_TO_PT
    out.append("%.3f w" % max(width, 0.15))
    dash = op.get("dash")
    if dash:
        parts = [part for part in re.split(r"[ ,]+", dash.strip()) if part]
        array = " ".join("%.3f" % (float(part) * MM_TO_PT) for part in parts)
        out.append("[%s] 0 d" % array)
    out.extend(path)
    has_stroke = op.get("stroke") is not None
    has_fill = op.get("fill") is not None
    if has_stroke:
        out.append(_paint(op, True))
    if has_fill:
        out.append(_paint(op, False))
    if op["kind"] == "polygon":
        out.append("h" if op.get("fill") is not None else "")
    if has_stroke and has_fill:
        out.append("B")
    elif has_stroke:
        out.append("S")
    elif has_fill:
        out.append("f")
    out.append("Q")
    return " ".join(part for part in out if part)


def _text_content(op):
    size_pt = op["size"] * MM_TO_PT
    width_pt = _width_em(op["text"]) * size_pt
    anchor = op["anchor"]
    shift = {"start": 0.0, "middle": -width_pt / 2.0, "end": -width_pt}.get(anchor, 0.0)
    angle = math.radians(-op["angle"])  # SVG counts clockwise, the page does not
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    if op["angle"]:
        ax, ay = _pdf_point(op["rx"], op["ry"])
        bx, by = _pdf_point(op["x"], op["y"])
        ex, ey = ax + (bx - ax) * cos_a - (by - ay) * sin_a, ay + (bx - ax) * sin_a + (by - ay) * cos_a
    else:
        ex, ey = _pdf_point(op["x"], op["y"])
    ex += shift * cos_a
    ey += shift * sin_a
    font = "F2" if op["bold"] else "F1"
    text = op["text"].replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
    return ("q %.5f %.5f %.5f %.5f %.3f %.3f cm BT /%s %.3f Tf 0 0 Td (%s) Tj ET Q"
            % (cos_a, sin_a, -sin_a, cos_a, ex, ey, font, size_pt, text))


def page_content(ops):
    body = "".join(part for part in (_op_content(op) for op in ops) if part)
    return body.encode("cp1252", "replace").decode("latin-1")


def _pdf_bytes(contents):
    width, height = PAGE_W_PT, PAGE_H_PT
    count = len(contents)
    first_page = 3
    font_regular = first_page + 2 * count
    font_bold = font_regular + 1
    kids = " ".join("%d 0 R" % (first_page + 2 * index) for index in range(count))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [" + kids.encode() + b"] /Count %d >>" % count,
    ]
    for index, content in enumerate(contents):
        objects.append(
            ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.4f %.4f] "
             "/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> /Contents %d 0 R >>"
             % (width, height, font_regular, font_bold, first_page + 2 * index + 1)
             ).encode()
        )
        payload = content.encode("latin-1")
        objects.append(b"<< /Length %d >>\nstream\n" % len(payload) + payload + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                   b"/Encoding /WinAnsiEncoding >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
                   b"/Encoding /WinAnsiEncoding >>")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % index + body + b"\nendobj\n"
    start_xref = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += (b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objects) + 1, start_xref))
    return bytes(out)


def write_pdf(svg_paths, out_path):
    """Write one A3 landscape page per SVG file, in the order given."""
    contents = [page_content(read_ops(path)) for path in svg_paths]
    data = _pdf_bytes(contents)
    with open(out_path, "wb") as handle:
        handle.write(data)
    return out_path


def page_count(path):
    with open(path, "rb") as handle:
        data = handle.read()
    return data.count(b"/Type /Page /Parent") or data.count(b"/Type /Page")


def to_png(svg_path, png_path, dpi=150):
    """Draw one sheet to a screen image with Pillow. Rotated text is refused."""
    from PIL import Image, ImageDraw, ImageFont  # noqa: F401  optional dependency

    ops = read_ops(svg_path)
    scale = dpi / 25.4
    size = (int(round(PAPER_W_MM * scale)), int(round(PAPER_H_MM * scale)))
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)

    def point(x, y):
        return x * scale, y * scale

    def ink(colour):
        return tuple(int(round(part * 255)) for part in colour)

    def stroke_width(op):
        return max(1, int(round(op.get("width", 0.25) * scale)))

    for op in ops:
        if op["kind"] == "rect":
            x0, y0 = point(op["x"], op["y"])
            x1, y1 = point(op["x"] + op["w"], op["y"] + op["h"])
            fill = ink(op["fill"]) if op["fill"] else None
            outline = ink(op["stroke"]) if op["stroke"] else None
            draw.rectangle([x0, y0, x1, y1], fill=fill, outline=outline,
                           width=stroke_width(op) if outline else 0)
        elif op["kind"] == "line":
            draw.line([point(op["x1"], op["y1"]), point(op["x2"], op["y2"])],
                      fill=ink(op["stroke"] or (0, 0, 0)), width=stroke_width(op))
        elif op["kind"] == "circle":
            cx, cy = point(op["cx"], op["cy"])
            r = op["r"] * scale
            draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                         outline=ink(op["stroke"]) if op["stroke"] else None,
                         width=stroke_width(op) if op["stroke"] else 0)
        elif op["kind"] in ("polygon", "path"):
            if len(op["points"]) < 2:
                continue
            points = [point(*pair) for pair in op["points"]]
            draw.polygon(points, fill=ink(op["fill"]) if op["fill"] else None,
                         outline=ink(op["stroke"]) if op["stroke"] else None)
        elif op["kind"] == "text":
            font = ImageFont.load_default(size=max(6, int(round(op["size"] * scale * 1.06))))
            if not op["angle"]:
                anchor = {"start": "ls", "middle": "ms", "end": "rs"}[op["anchor"]]
                draw.text(point(op["x"], op["y"]), op["text"], font=font,
                          fill=ink(op["colour"]), anchor=anchor)
            else:
                # A rotated label is drawn flat, rotated, and pasted back.
                width = draw.textlength(op["text"], font=font)
                pad = int(round(op["size"] * scale))
                strip = Image.new("RGBA", (int(width) + 2 * pad, 3 * pad), (255, 255, 255, 0))
                ImageDraw.Draw(strip).text((pad, pad), op["text"], font=font,
                                           fill=ink(op["colour"]) + (255,))
                turned = strip.rotate(-op["angle"], expand=True, resample=Image.BICUBIC)
                ax, ay = point(op["x"], op["y"])
                if op["anchor"] == "middle":
                    cx, cy = ax, ay
                else:
                    turn = math.radians(-op["angle"])
                    sign = 1.0 if op["anchor"] == "start" else -1.0
                    cx = ax + sign * width / 2.0 * math.cos(turn)
                    cy = ay + sign * width / 2.0 * math.sin(turn)
                image.paste(turned, (int(cx - turned.width / 2.0),
                                     int(cy - turned.height / 2.0)), turned)
    image.save(png_path)
    return png_path
