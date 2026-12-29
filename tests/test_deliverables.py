"""Stage 6 tests: the summary, the PDF, the package and the report agree.

The summary is drawn from the CSV tables, the PDF is built from the sheets, and
the package is built from a list of files. Each test runs the command a reader
runs, so a table that moves without the picture and the PDF moving fails here.
"""

import hashlib
import os
import re
import subprocess
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMMARY_TOOL = os.path.join(ROOT, "tools", "make_summary.py")
GLANCE_PATH = os.path.join(ROOT, "docs", "results-at-a-glance.svg")
PDF_TOOL = os.path.join(ROOT, "tools", "make_pdf.py")
PACKAGE_TOOL = os.path.join(ROOT, "tools", "package.py")

SVG_PATH = os.path.join(ROOT, "docs", "results-summary.svg")
PNG_PATH = os.path.join(ROOT, "docs", "results-summary.png")
PDF_PATH = os.path.join(ROOT, "docs", "joint-drawing-set.pdf")
REPORT_PATH = os.path.join(ROOT, "docs", "report.md")
PORTFOLIO_PATH = os.path.join(ROOT, "docs", "portfolio.md")
ZIP_PATH = os.path.join(ROOT, "docs", "joint-cad-fea-2026-12-14.zip")

PAGE_PT = 2.834645669


def run(tool, *arguments):
    return subprocess.run([sys.executable, tool] + list(arguments),
                          capture_output=True, text=True, cwd=ROOT)


class TestSummarySheet(unittest.TestCase):
    def test_the_sheet_draws_and_the_numbers_agree(self):
        result = run(SUMMARY_TOOL)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS the summary sheet", result.stdout)
        self.assertIn("PASS first mode", result.stdout)
        self.assertIn("PASS tightest clearance", result.stdout)

    def test_the_sheet_is_closed_svg(self):
        with open(SVG_PATH, encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith("<?xml"))
        self.assertTrue(text.rstrip().endswith("</svg>"))
        self.assertGreater(len(text), 5000)
        self.assertIn("JC-200", text)

    def test_the_picture_is_in_the_readme(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        self.assertIn("docs/results-at-a-glance.svg", readme)
        with open(GLANCE_PATH, encoding="utf-8") as handle:
            banner = handle.read()
        self.assertTrue(banner.startswith("<?xml"))
        self.assertTrue(banner.rstrip().endswith("</svg>"))
        for number in ("0.2000 mm", "73.37 Hz", "0.194 kg", "0.0509 deg", "does not hold"):
            self.assertIn(number, banner, number)


class TestDrawingSetPdf(unittest.TestCase):
    def test_the_pdf_builds_and_passes_its_check(self):
        result = run(PDF_TOOL, "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS 7 A3 pages", result.stdout)
        self.assertIn("PASS the drawing set", result.stdout)

    def test_every_page_is_a3_landscape(self):
        with open(PDF_PATH, "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"%PDF-1.4"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        box = b"/MediaBox [0 0 %.4f %.4f]" % (420 * PAGE_PT, 297 * PAGE_PT)
        self.assertEqual(data.count(box), 7)

    def test_the_pdf_is_one_file_of_sheets_and_the_summary(self):
        self.assertGreater(os.path.getsize(PDF_PATH), 60000)

    def test_the_committed_pdf_is_the_file_the_tool_builds(self):
        result = run(PDF_TOOL)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        commit = subprocess.run(
            ["git", "-c", "safe.directory=%s" % ROOT, "-C", ROOT,
             "show", "HEAD:docs/joint-drawing-set.pdf"],
            capture_output=True)
        if commit.returncode != 0:
            self.skipTest("no committed PDF to compare with")
        with open(PDF_PATH, "rb") as handle:
            built = handle.read()
        advice = ("run python3 tools/make_pdf.py and commit "
                  "docs/joint-drawing-set.pdf")
        self.assertEqual(len(commit.stdout), len(built),
                         "the committed PDF is %d bytes and the build is %d bytes: %s"
                         % (len(commit.stdout), len(built), advice))
        self.assertEqual(hashlib.sha256(commit.stdout).hexdigest(),
                         hashlib.sha256(built).hexdigest(),
                         "the committed PDF is not the file tools/make_pdf.py "
                         "builds: %s" % advice)


class TestPackage(unittest.TestCase):
    def test_the_package_builds_and_holds_every_file(self):
        result = run(PACKAGE_TOOL, "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS the package", result.stdout)
        with zipfile.ZipFile(ZIP_PATH) as archive:
            names = set(archive.namelist())
            self.assertIsNone(archive.testzip())
        for name in ("docs/joint-drawing-set.pdf", "docs/report.md",
                     "docs/portfolio.md", "docs/results-at-a-glance.svg",
                     "docs/results-summary.svg",
                     "docs/stack_up.csv", "params/joint.json",
                     "tools/make_pdf.py", "cad/pdf.py"):
            self.assertIn(name, names)

    def test_the_zip_is_deterministic(self):
        run(PACKAGE_TOOL)
        with open(ZIP_PATH, "rb") as handle:
            first = handle.read()
        run(PACKAGE_TOOL)
        with open(ZIP_PATH, "rb") as handle:
            second = handle.read()
        self.assertEqual(first, second)


class TestReport(unittest.TestCase):
    def setUp(self):
        with open(REPORT_PATH, encoding="utf-8") as handle:
            self.text = handle.read()

    def test_the_report_carries_the_numbers_the_tables_carry(self):
        for number in ("0.194", "73.37", "0.2000", "-0.1000", "0.0509",
                       "0.0180", "0.000586112921", "95.32", "2418"):
            self.assertIn(number, self.text, number)

    def test_the_report_states_status_and_tool(self):
        for phrase in ("Machining is the next step", "SolidWorks was not used"):
            self.assertIn(phrase, self.text, phrase)

    def test_every_link_in_the_report_points_at_a_file(self):
        for target in re.findall(r"\]\(([a-z0-9-]+\.(?:pdf|png))\)", self.text):
            path = os.path.join(ROOT, "docs", target)
            self.assertTrue(os.path.exists(path), target)

    def test_the_portfolio_notes_exist(self):
        with open(PORTFOLIO_PATH, encoding="utf-8") as handle:
            notes = handle.read()
        self.assertIn("joint-drawing-set.pdf", notes)
        self.assertIn("What not to claim", notes)


if __name__ == "__main__":
    unittest.main()
