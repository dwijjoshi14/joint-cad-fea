#!/usr/bin/env python3
"""Stage 5 tolerance stack up: the 0.2 mm at the bracket foot hole, and the 0.05
degree angle budget at the handle.

Two chains, and for each chain the cases that matter:

    clearance_at_foot_hole   the radial gap between the shaft and the 6.4 mm
                             hole in the encoder bracket foot
    angle_at_handle          the angle error the AS5600 contributes

Run it with python3. It needs no FreeCAD and no solver:

    python3 tools/stack_up.py            # print the tables, write docs/stack_up.csv
    python3 tools/stack_up.py --check    # compare with the committed file

--check recomputes both chains, compares every number with docs/stack_up.csv and
exits 1 if one changed. A stack up that nobody re-runs is not a stack up.

The worst case puts every contributor at the end that hurts. The RSS takes the
root sum square of the half bands around the mean. For a clearance the worst
case governs, because the gap has a hard floor.
"""

import argparse
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")
CSV_PATH = os.path.join(ROOT, "docs", "stack_up.csv")

CLEARANCE_CHAIN = "clearance_at_foot_hole"
ANGLE_CHAIN = "angle_at_handle"

CSV_COLUMNS = (
    "kind",
    "chain",
    "case",
    "contributor",
    "nominal",
    "band_minus",
    "band_plus",
    "sensitivity",
    "value",
    "verdict",
    "note",
)

RELATIVE_TOLERANCE = 0.01
ABSOLUTE_TOLERANCE = 0.0005

# Design choices. None of these is a datasheet value, so each one sits next to
# the chain that uses it, the way STANDOFF_LENGTH_MM sits in cad/assembly.py.
FOOT_HOLE_POSITION_DIA_MM = 0.2  # position of the foot hole to A, B and C
M3_CLEARANCE_HOLE_MM = 3.4  # an M3 clearance hole
M3_SCREW_MM = 3.0
RECOMMENDED_FOOT_HOLE_MM = 6.6  # the foot hole the clearance would need
H8_PLUS_MM = 0.022  # the H8 band the foot hole is drawn with
DOWEL_POSITION_DIA_MM = 0.05  # position of the two 3 mm dowel holes
DOWEL_HOLE_MM = 3.012  # 3 H7
DOWEL_PIN_MM = 2.994  # 3 h6
BEARING_CLEARANCE_MM = 0.009  # ISO 5753 normal, 6 mm bore, maximum
BEARING_ZONE_CENTRE_Z_MM = 52.0  # between the two 606 bearings, z 46 to 58
SENSOR_Z_MM = 89.0  # the shaft top, where the magnet and the sensor sit
SENSOR_X_MM = 18.5  # cad/encoder_bracket.py, FOOT_X / 2 - PLATE_T / 2


def value_of(values, key):
    if key not in values:
        raise SystemExit("params/joint.json has no %s" % key)
    return values[key]["value"]


def part(name, nominal, minus, plus, sensitivity, note):
    """One contributor: a dimension, its band, and how it moves the stack."""
    return {
        "kind": "contributor",
        "contributor": name,
        "nominal": nominal,
        "band_minus": minus,
        "band_plus": plus,
        "sensitivity": sensitivity,
        "note": note,
    }


def result_row(chain, case, name, value, verdict, note):
    return {
        "kind": "result",
        "chain": chain,
        "case": case,
        "contributor": name,
        "value": value,
        "verdict": verdict,
        "note": note,
    }


def contributor_row(contributor, chain, case):
    return dict(contributor, chain=chain, case=case)


def stack(contributors):
    """Nominal, worst case ends, mean and the RSS half band of one chain."""
    nominal = sum(c["sensitivity"] * c["nominal"] for c in contributors)
    low = nominal + sum(
        c["sensitivity"] * (c["band_minus"] if c["sensitivity"] > 0 else c["band_plus"])
        for c in contributors
    )
    high = nominal + sum(
        c["sensitivity"] * (c["band_plus"] if c["sensitivity"] > 0 else c["band_minus"])
        for c in contributors
    )
    half = math.sqrt(
        sum(
            (abs(c["sensitivity"]) * (c["band_plus"] - c["band_minus"]) / 2.0) ** 2
            for c in contributors
        )
    )
    mean = (low + high) / 2.0
    return {
        "nominal": nominal,
        "low": low,
        "high": high,
        "mean": mean,
        "rss": half,
        "rss_low": mean - half,
        "rss_high": mean + half,
    }


def shaft_contributor(values):
    high = value_of(values, "shaft_diameter_6_h6_max_mm")
    low = value_of(values, "shaft_diameter_6_h6_min_mm")
    return part(
        "shaft diameter, 6 h6",
        high,
        low - high,
        0.0,
        -0.5,
        "a bigger shaft closes the gap, so half the diameter band reaches the gap",
    )


def foot_hole_contributor(values):
    low = value_of(values, "foot_hole_6_4_h8_min_mm")
    high = value_of(values, "foot_hole_6_4_h8_max_mm")
    return part(
        "foot hole, 6.4 H8",
        low,
        0.0,
        high - low,
        0.5,
        "a bigger hole opens the gap, so half the diameter band reaches the gap",
    )


def clearance_cases(values):
    shaft = shaft_contributor(values)
    hole = foot_hole_contributor(values)
    free = part(
        "bracket offset from the shaft axis",
        0.0,
        0.0,
        0.0,
        -1.0,
        "the foot has no fastening holes, so the hole centres on the shaft",
    )
    hole_position = part(
        "foot hole position, diameter 0.2",
        0.0,
        -FOOT_HOLE_POSITION_DIA_MM / 2.0,
        FOOT_HOLE_POSITION_DIA_MM / 2.0,
        -1.0,
        "position to the foot datums, if the foot is fixed",
    )
    m3_play = part(
        "M3 clearance play, 3.4 hole on a 3.0 screw",
        0.0,
        -(M3_CLEARANCE_HOLE_MM - M3_SCREW_MM) / 2.0,
        (M3_CLEARANCE_HOLE_MM - M3_SCREW_MM) / 2.0,
        -1.0,
        "a screw in a clearance hole does not locate the foot",
    )
    dowel_position = part(
        "dowel hole position, diameter 0.05",
        0.0,
        -DOWEL_POSITION_DIA_MM / 2.0,
        DOWEL_POSITION_DIA_MM / 2.0,
        -1.0,
        "two 3 mm dowels locate the foot and the housing",
    )
    dowel_play = part(
        "dowel fit play, 3.012 hole on a 2.994 pin",
        0.0,
        -(DOWEL_HOLE_MM - DOWEL_PIN_MM) / 2.0,
        (DOWEL_HOLE_MM - DOWEL_PIN_MM) / 2.0,
        -1.0,
        "3 H7 on 3 h6, radial play",
    )
    opened = part(
        "foot hole, 6.6 H8",
        RECOMMENDED_FOOT_HOLE_MM,
        0.0,
        H8_PLUS_MM,
        0.5,
        "the recommended change, which keeps 0.2 mm of gap after the other errors",
    )
    return [
        (
            "as_drawn",
            [shaft, hole, free],
            "the foot is not fixed, so the hole centres on the shaft",
        ),
        (
            "fixed_with_m3",
            [shaft, hole, free, hole_position, m3_play],
            "the foot fixed with two M3 in clearance holes",
        ),
        (
            "doweled_and_opened",
            [shaft, opened, dowel_position, dowel_play],
            "the recommended change: dowels and a 6.6 mm hole",
        ),
    ]


def angle_cases(values):
    step = value_of(values, "as5600_angle_per_count_deg")
    play_mm = BEARING_CLEARANCE_MM / 2.0
    lever_mm = SENSOR_Z_MM - BEARING_ZONE_CENTRE_Z_MM
    tilt = math.degrees(math.atan(play_mm / lever_mm))
    quantisation = part(
        "AS5600 quantisation, half a count",
        0.0,
        -step / 2.0,
        step / 2.0,
        1.0,
        "12 bit, 360 over 4096 counts, half a count either way",
    )
    bearing = part(
        "bearing radial play, %.1f mm lever" % lever_mm,
        0.0,
        -tilt,
        tilt,
        1.0,
        "0.0045 mm of radial play over %.1f mm is %.4f deg" % (lever_mm, tilt),
    )
    slip = part(
        "clamp slip",
        0.0,
        0.0,
        0.0,
        1.0,
        "stage 3 holds 0.52 N m on the flat without slip",
    )
    fine_step = 360.0 / 16384.0
    fine = part(
        "14 bit sensor, half a count",
        0.0,
        -fine_step / 2.0,
        fine_step / 2.0,
        1.0,
        "a 14 bit sensor is %.4f deg per count" % fine_step,
    )
    return [
        (
            "as_drawn",
            None,
            "the drawn bracket puts the sensor %.1f mm from the joint axis" % SENSOR_X_MM,
        ),
        (
            "sensor_on_axis_12_bit",
            [quantisation, bearing, slip],
            "the sensor on the axis, AS5600 as drawn",
        ),
        (
            "sensor_on_axis_14_bit",
            [fine, bearing, slip],
            "the sensor on the axis, a 14 bit sensor",
        ),
    ]


def twist_note(values):
    requirement = value_of(values, "encoder_noise_deg")
    twist = value_of(values, "shaft_twist_at_rated_torque_deg")
    return "%.2f times the budget; not counted, because the sensor measures the handle side, so this is compliance" % (
        twist / requirement,
    )


def clearance_rows(values):
    requirement = value_of(values, "minimum_clearance_mm")
    rows = []
    for case, contributors, case_note in clearance_cases(values):
        for contributor in contributors:
            rows.append(contributor_row(contributor, CLEARANCE_CHAIN, case))
        span = stack(contributors)
        margin = span["low"] - requirement
        verdict = "holds" if margin >= -1e-9 else "does not hold"
        if margin >= -1e-9:
            verdict_note = "%.4f mm against the %.4f mm needed, margin %.4f mm" % (
                span["low"],
                requirement,
                margin,
            )
        else:
            verdict_note = "%.4f mm against the %.4f mm needed, short by %.4f mm" % (
                span["low"],
                requirement,
                -margin,
            )
        rows.append(
            result_row(
                CLEARANCE_CHAIN,
                case,
                "worst case minimum gap",
                span["low"],
                verdict,
                "%s; %s" % (verdict_note, case_note),
            )
        )
        rows.append(
            result_row(
                CLEARANCE_CHAIN,
                case,
                "worst case maximum gap",
                span["high"],
                verdict,
                "every contributor at the open end",
            )
        )
        rows.append(
            result_row(
                CLEARANCE_CHAIN,
                case,
                "mean gap",
                span["mean"],
                verdict,
                "middle of the worst case span",
            )
        )
        rows.append(
            result_row(
                CLEARANCE_CHAIN,
                case,
                "RSS minimum gap",
                span["rss_low"],
                verdict,
                "mean minus the root sum square of the half bands; a hint, not the floor",
            )
        )
        rows.append(
            result_row(
                CLEARANCE_CHAIN,
                case,
                "RSS half band",
                span["rss"],
                verdict,
                "root sum square of the half bands",
            )
        )
    return rows


def angle_rows(values):
    requirement = value_of(values, "encoder_noise_deg")
    limit = value_of(values, "sensor_axis_offset_max_mm")
    twist = value_of(values, "shaft_twist_at_rated_torque_deg")
    rows = []
    for case, contributors, case_note in angle_cases(values):
        for contributor in contributors or ():
            rows.append(contributor_row(contributor, ANGLE_CHAIN, case))
        if contributors is None:
            rows.append(
                result_row(
                    ANGLE_CHAIN,
                    case,
                    "sensor offset from the joint axis",
                    SENSOR_X_MM,
                    "does not hold",
                    "%s; the limit is %.1f mm" % (case_note, limit),
                )
            )
            rows.append(
                result_row(
                    ANGLE_CHAIN,
                    case,
                    "shaft twist at rated torque, reported not counted",
                    twist,
                    "not counted",
                    twist_note(values),
                )
            )
            continue
        span = stack(contributors)
        worst = span["high"]
        margin = requirement - worst
        verdict = "holds" if margin >= -1e-9 else "does not hold"
        if margin >= -1e-9:
            verdict_note = "%.4f deg against the %.4f deg budget, margin %.4f deg" % (
                worst,
                requirement,
                margin,
            )
        else:
            verdict_note = "%.4f deg against the %.4f deg budget, over by %.4f deg" % (
                worst,
                requirement,
                -margin,
            )
        rows.append(
            result_row(
                ANGLE_CHAIN,
                case,
                "worst case angle error",
                worst,
                verdict,
                "%s; %s" % (verdict_note, case_note),
            )
        )
        rows.append(
            result_row(
                ANGLE_CHAIN,
                case,
                "RSS angle error",
                math.sqrt(sum(c["band_plus"] ** 2 for c in contributors)),
                verdict,
                "root sum square of the contributions",
            )
        )
        rows.append(
            result_row(
                ANGLE_CHAIN,
                case,
                "shaft twist at rated torque, reported not counted",
                twist,
                "not counted",
                twist_note(values),
            )
        )
    return rows


def all_rows(values):
    return clearance_rows(values) + angle_rows(values)


def format_value(value):
    if value is None:
        return ""
    return "%.6f" % value


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow(
                [
                    row.get("kind", ""),
                    row.get("chain", ""),
                    row.get("case", ""),
                    row.get("contributor", ""),
                    format_value(row.get("nominal")),
                    format_value(row.get("band_minus")),
                    format_value(row.get("band_plus")),
                    format_value(row.get("sensitivity")),
                    format_value(row.get("value")),
                    row.get("verdict", ""),
                    row.get("note", ""),
                ]
            )


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def print_clearance(values):
    requirement = value_of(values, "minimum_clearance_mm")
    print("clearance at the bracket foot hole, requirement %.4f mm radial" % requirement)
    for case, contributors, case_note in clearance_cases(values):
        span = stack(contributors)
        print()
        print("  case %s: %s" % (case, case_note))
        print("    %-46s %8s %9s %9s %6s" % ("contributor", "nominal", "band min", "band max", "sens"))
        for c in contributors:
            print(
                "    %-46s %8.4f %9.4f %9.4f %6.2f"
                % (c["contributor"], c["nominal"], c["band_minus"], c["band_plus"], c["sensitivity"])
            )
        print("    worst case gap  %.4f to %.4f mm, mean %.4f" % (span["low"], span["high"], span["mean"]))
        print(
            "    RSS half band   %.4f mm, so %.4f to %.4f mm"
            % (span["rss"], span["rss_low"], span["rss_high"])
        )
        margin = span["low"] - requirement
        if margin >= -1e-9:
            print("    verdict: holds, margin %.4f mm" % margin)
        else:
            print("    verdict: does not hold, short by %.4f mm" % -margin)


def print_angle(values):
    requirement = value_of(values, "encoder_noise_deg")
    limit = value_of(values, "sensor_axis_offset_max_mm")
    print()
    print("angle at the handle, requirement %.4f deg" % requirement)
    for case, contributors, case_note in angle_cases(values):
        print()
        print("  case %s: %s" % (case, case_note))
        if contributors is None:
            print(
                "    sensor offset  %.4f mm from the joint axis, limit %.4f mm"
                % (SENSOR_X_MM, limit)
            )
            print("    verdict: does not hold, the sensor cannot read the joint angle from there")
            continue
        print("    %-46s %8s %9s %9s %6s" % ("contributor", "nominal", "band min", "band max", "sens"))
        for c in contributors:
            print(
                "    %-46s %8.4f %9.4f %9.4f %6.2f"
                % (c["contributor"], c["nominal"], c["band_minus"], c["band_plus"], c["sensitivity"])
            )
        span = stack(contributors)
        worst = span["high"]
        margin = requirement - worst
        rss = math.sqrt(sum(c["band_plus"] ** 2 for c in contributors))
        print("    worst case %.4f deg, RSS %.4f deg" % (worst, rss))
        if margin >= -1e-9:
            print("    verdict: holds, margin %.4f deg" % margin)
        else:
            print("    verdict: does not hold, over by %.4f deg" % -margin)
    print()
    print(
        "  reported and not counted: shaft twist at rated torque %.4f deg, %.1f times the budget"
        % (
            value_of(values, "shaft_twist_at_rated_torque_deg"),
            value_of(values, "shaft_twist_at_rated_torque_deg") / requirement,
        )
    )


def angle_worst(values, case_name):
    for case, contributors, _note in angle_cases(values):
        if case == case_name:
            return stack(contributors)["high"]
    raise SystemExit("no case %s" % case_name)


def check(rows, values):
    if not os.path.exists(CSV_PATH):
        print("FAIL the committed table %s is missing" % os.path.relpath(CSV_PATH, ROOT))
        return 1

    committed = {}
    for row in read_csv(CSV_PATH):
        committed[(row["kind"], row["chain"], row["case"], row["contributor"])] = row

    failures = []
    for row in rows:
        key = (row["kind"], row["chain"], row["case"], row["contributor"])
        old = committed.pop(key, None)
        if old is None:
            failures.append("%s %s %s %s is not in the committed table" % key)
            continue
        for field in ("nominal", "band_minus", "band_plus", "sensitivity", "value"):
            new_text = format_value(row.get(field))
            old_text = old.get(field, "")
            if not new_text and not old_text:
                continue
            if not new_text or not old_text:
                failures.append(
                    "%s %s %s %s %s is %r against committed %r"
                    % (key + (field, new_text, old_text))
                )
                continue
            new_value = float(new_text)
            old_value = float(old_text)
            allowed = max(RELATIVE_TOLERANCE * abs(old_value), ABSOLUTE_TOLERANCE)
            if abs(new_value - old_value) > allowed:
                failures.append(
                    "%s %s %s %s %s is %.6f against committed %s"
                    % (key + (field, new_value, old_text))
                )
        if row["kind"] == "result" and row.get("verdict", "") != old.get("verdict", ""):
            failures.append(
                "%s %s %s %s verdict is %r against committed %r"
                % (key + (row.get("verdict", ""), old.get("verdict", "")))
            )

    for key in committed:
        failures.append("%s %s %s %s is in the committed table and not in the run" % key)

    print()
    if failures:
        for failure in failures:
            print("FAIL %s" % failure)
        return 1
    print(
        "PASS both chains reproduce the committed table; the clearance holds only while the bracket is free, "
        "and the 12 bit angle chain is %.4f deg over"
        % (angle_worst(values, "sensor_on_axis_12_bit") - value_of(values, "encoder_noise_deg"))
    )
    return 0


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--check", action="store_true", help="compare with the committed table")
    parser.add_argument("mode", nargs="?", choices=["check"], help="same as --check")
    args = parser.parse_args()
    args.check = args.check or args.mode == "check"

    with open(PARAMS_PATH, encoding="utf-8") as handle:
        params = json.load(handle)
    values = params["values"]

    rows = all_rows(values)

    print("tolerance stack up, 2026-12-13")
    print()
    print_clearance(values)
    print_angle(values)
    print()

    if not args.check:
        write_csv(CSV_PATH, rows)
        print("wrote %s" % os.path.relpath(CSV_PATH, ROOT))
        return 0

    return check(rows, values)


if __name__ == "__main__":
    sys.exit(main())
