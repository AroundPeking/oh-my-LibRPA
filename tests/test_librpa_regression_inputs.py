"""OML's input audit against LibRPA's own regression inputs.

``tests/fixtures/librpa_regression_inputs.json`` holds the ``librpa.in`` of every
case in LibRPA master_ghj's ``regression_tests/testcases`` (43 at 1aee6b6e). OML's
audit must accept them: each disagreement is either a rule OML should relax or a
case worth flagging, and both belong in the allowlist below with a reason.
"""

from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from oml_mcp.librpa_input import audit_librpa_in

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "librpa_regression_inputs.json").read_text(encoding="utf-8"))

ALLOWED_DISAGREEMENTS = {
    "g0w0_band_abacus_BN_soc_libri": (
        "carries the dump-only alias cs_R_threshold; OML flags aliases the driver ignores, LibRPA keeps it in this reference"
    ),
}


def dimension_of(text: str) -> str:
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "use_2d_dielectric" and value.strip().lower() in {"t", "true", ".true."}:
            return "2d"
    return "3d"


class RegressionInputsTest(unittest.TestCase):
    def test_snapshot_covers_the_fork_at_the_pinned_commit(self):
        self.assertEqual(FIXTURE["_source"]["commit"][:12], "1aee6b6e0134")
        self.assertGreaterEqual(len(FIXTURE["cases"]), 43)

    def test_audit_accepts_every_librpa_regression_input(self):
        problems = []
        for name, text in sorted(FIXTURE["cases"].items()):
            with tempfile.TemporaryDirectory() as tmp:
                path = pathlib.Path(tmp) / "librpa.in"
                path.write_text(text, encoding="utf-8")
                report = audit_librpa_in(path, dimension=dimension_of(text))
            fails = [f"{f.gate_id}: {f.message}" for f in report.findings if f.status == "FAIL"]
            if fails and name not in ALLOWED_DISAGREEMENTS:
                problems.append(f"{name}: {fails}")
            if not fails and name in ALLOWED_DISAGREEMENTS:
                problems.append(f"{name}: now accepted; drop it from the allowlist")
        self.assertEqual(problems, [], "\n" + "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
