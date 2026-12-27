"""Unit tests for skills/quant-trading-model-doc/scripts/check_doc.py."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT_PATH = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "check_doc.py"

MINIMAL_DOC = """# Model Doc

## 0. Document Topology
Standalone model.

## 1. Purpose
Estimate implied volatility.

## 2. Data Inputs
| Field | Meaning |
| --- | --- |
| spot | Underlying price |

## 3. Data Outputs
| Output | Meaning |
| --- | --- |
| iv | Implied volatility |

## 4. Model Definition
`iv = f(spot)`

## 5. Calibration or Fitting Procedure
{calibration_body}

## 6. Prediction and Information Boundary
As-of prior close.

## 7. Fallback Policy
Return prior day fit.

## 8. Validation Examples
Input 100 -> output 0.2.
"""


def _run_check(doc_path: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT_PATH), str(doc_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=False,
    )


class CheckDocTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_doc(self, calibration_body: str, extra: str = "") -> pathlib.Path:
        doc = self.root / "model.md"
        doc.write_text(MINIMAL_DOC.format(calibration_body=calibration_body) + extra, encoding="utf-8")
        return doc

    def test_optional_sections_9_and_10_can_be_omitted_or_empty(self) -> None:
        doc_omitted = self._write_doc("Bounds: `[0.01, 5.0]`.")
        proc = _run_check(doc_omitted)
        self.assertEqual(proc.returncode, 0, proc.stdout)

        doc_empty_optional = self._write_doc(
            "Bounds: `[0.01, 5.0]`.",
            extra="\n## 9. Operational Notes\n\n## 10. Non-goals\n",
        )
        proc2 = _run_check(doc_empty_optional)
        self.assertEqual(proc2.returncode, 0, proc2.stdout)

    def test_proposed_interval_without_reason_is_rejected(self) -> None:
        doc = self._write_doc("Bounds: PROPOSED — [0.01, 5.0]")
        proc = _run_check(doc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("PROPOSED without a reason", proc.stdout)

    def test_proposed_missing_value_or_empty_reason_is_rejected(self) -> None:
        for line in (
            "PROPOSED — (reason: missing value)",
            "PROPOSED — [0.01, 5.0] (reason:   )",
            "PROPOSED — 5 (reason: ) see note (a)",
            "| bounds | PROPOSED — [0.01, 5.0] | (reason: wrong cell) |",
        ):
            with self.subTest(line=line):
                doc = self._write_doc(line)
                proc = _run_check(doc)
                self.assertEqual(proc.returncode, 1, proc.stdout)

    def test_proposed_with_value_and_explicit_reason_passes(self) -> None:
        doc = self._write_doc(
            "| bounds | PROPOSED — [0.01, 5.0] (reason: matches historical range) |"
        )
        proc = _run_check(doc)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("OPEN (1)", proc.stdout)


if __name__ == "__main__":
    unittest.main()
