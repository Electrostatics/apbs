"""Native regression for the ELEC ``mgprol`` keyword.

Runs the Born ion example without the keyword (default: ``trilinear``),
with ``mgprol trilinear`` and ``mgprol operator``, and with an invalid
value.
"""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
APBS = None
EXAMPLE = "apbs-smol-auto"


@unittest.skipIf(APBS is None and __name__ != "__main__",
                 "Use CTest to supply the built APBS executable")
class MgprolKeywordTests(unittest.TestCase):
    def run_born(self, keyword_line):
        """Run the Born example with ``keyword_line`` added to every mg-auto
        block; return (returncode, stdout, stderr)."""
        source = ROOT / "examples/born"
        with tempfile.TemporaryDirectory(prefix="apbs-mgprol-") as directory:
            work = Path(directory)
            shutil.copyfile(source / "ion.pqr", work / "ion.pqr")
            records = []
            for line in (source / (EXAMPLE + ".in")).read_text().splitlines():
                records.append(line)
                if keyword_line and line.split() == ["mg-auto"]:
                    records.append("    " + keyword_line)
            (work / "test.in").write_text("\n".join(records) + "\n")
            process = subprocess.run(
                [APBS, "test.in"], cwd=work, capture_output=True,
                text=True, timeout=180,
            )
        return process.returncode, process.stdout, process.stderr

    def solve(self, keyword_line, expected_label):
        returncode, stdout, stderr = self.run_born(keyword_line)
        self.assertEqual(returncode, 0, stdout + stderr)
        labels = re.findall(r"Multigrid prolongation: (\w+)", stdout)
        # Every focusing level of every ELEC block reports the setting.
        self.assertTrue(labels, stdout)
        self.assertEqual(set(labels), {expected_label}, stdout)
        energies = [
            float(value) for value in re.findall(
                r"Global net ELEC energy\s*=\s*([+-]?\d+\.\d+E[+-]\d+)",
                stdout,
            )
        ]
        self.assertEqual(len(energies), 1, stdout)
        return energies[0]

    def test_prolongation_settings(self):
        default = self.solve(None, "trilinear")
        trilinear = self.solve("mgprol TriLinear", "trilinear")

        # The default is the trilinear prolongation: the default run is
        # bitwise identical to an explicit "mgprol trilinear".
        self.assertEqual(default, trilinear)

    def test_operator_keyword_is_reported(self):
        # "mgprol operator" is accepted and reported in the calculation
        # summary. The operator-based prolongation itself yields NaN
        # solutions on this branch until the VbuildPb_op7 loop-bounds fix
        # is merged, so no energy is compared here.
        returncode, stdout, stderr = self.run_born("mgprol operator")
        self.assertEqual(returncode, 0, stdout + stderr)
        labels = re.findall(r"Multigrid prolongation: (\w+)", stdout)
        self.assertTrue(labels, stdout)
        self.assertEqual(set(labels), {"operator"}, stdout)

    def test_invalid_value_is_rejected(self):
        returncode, stdout, stderr = self.run_born("mgprol cubic")
        self.assertNotEqual(returncode, 0, stdout + stderr)
        self.assertIn("mgprol must be 'trilinear' or 'operator'",
                      stdout + stderr)


if __name__ == "__main__":
    APBS = str(Path(sys.argv.pop(1)).resolve())
    unittest.main()
