"""Per-leaf presets: valid, applied identically by the shell script and by Python,
and producing inputs the LibRPA audit accepts."""

from __future__ import annotations

import pathlib
import subprocess
import tempfile
import unittest

from oml_mcp.librpa_input import audit_librpa_in
from oml_mcp.presets import BASE_TEMPLATE, PRESET_ROOT, list_presets, load_preset, render_librpa_in

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "oh-my-librpa" / "scripts" / "materialize_gw_template.sh"

# The seventeen parameter blocks of LibRPA's runtime_parameters.yml (master_ghj 1aee6b6e).
LIBRPA_BLOCKS = {
    "Driver", "Input Files", "Hartree operator", "Sternheimer RPA", "Common Settings", "Coulomb Matrices",
    "Response function", "RPA correlation", "Constrained RPA", "ABF Compression", "GW",
    "Screened-Coulomb matrix backends", "G0W0 native velocity", "QSGW", "LibRI Filtering", "Output Control",
    "Driver Compatibility Aliases",
}
DIMENSION = {
    "gw-supercell-3d": "3d", "gw-solid-insulator-3d": "3d", "gw-solid-metal-3d": "3d", "gw-atom-molecule": "3d",
    "rpa-total": "3d", "qsgw": "3d", "crpa": "3d",
    "gw-supercell-2d": "2d", "gw-solid-insulator-2d": "2d", "gw-solid-metal-2d": "2d",
}


class PresetFilesTest(unittest.TestCase):
    def test_every_route_leaf_has_a_preset_and_every_preset_is_complete(self):
        leaves = {
            p.name
            for p in (ROOT / "skills").iterdir()
            if p.is_dir() and p.name not in {"oh-my-librpa", "gw-toolchain"}
            and (p.name.startswith(("gw-", "rpa-")) or p.name in {"bse", "qsgw", "crpa"})
        }
        have = set(list_presets())
        self.assertEqual(sorted(leaves - {"bse"}), sorted(have), "each GW/RPA/QSGW/cRPA leaf needs one preset (BSE has no LibRPA driver input)")
        for leaf in list_presets():
            with self.subTest(leaf=leaf):
                preset = load_preset(leaf)
                self.assertEqual(preset["leaf"], leaf)
                self.assertIn(preset["base"], {"solid", "molecule", "none"})
                self.assertTrue(set(preset["blocks"]) <= LIBRPA_BLOCKS, preset["blocks"])
                for key in preset["librpa_in"]:
                    self.assertIn(key, preset["reasons"], f"{leaf}: `{key}` needs a reason")
                for key in preset["abacus_input"]:
                    self.assertIn(key, preset["reasons"], f"{leaf}: ABACUS `{key}` needs a reason")

    def test_rendered_inputs_pass_the_librpa_audit_and_carry_the_leaf_rules(self):
        for leaf, dimension in DIMENSION.items():
            with self.subTest(leaf=leaf):
                text = render_librpa_in(BASE_TEMPLATE[load_preset(leaf)["base"]].read_text(encoding="utf-8"), load_preset(leaf))
                path = pathlib.Path(tempfile.mkdtemp()) / "librpa.in"
                path.write_text(text, encoding="utf-8")
                report = audit_librpa_in(path, dimension=dimension)
                self.assertTrue(report.ok, [f.message for f in report.findings if f.status == "FAIL"])
                get = lambda key: [l.split("=", 1)[1].strip() for l in text.splitlines() if l.startswith(f"{key} =")]
                if dimension == "2d":
                    self.assertEqual(get("option_dielect_func"), ["3"], "53 is refused with use_2d_dielectric = t")
                    self.assertEqual(get("use_2d_dielectric"), ["t"])
                if leaf in {"gw-supercell-3d", "gw-atom-molecule"}:
                    self.assertEqual(get("option_dielect_func"), ["53"])
                    self.assertEqual(get("replace_w_head"), ["t"])
                if leaf == "rpa-total":
                    self.assertEqual(get("task"), ["rpa"])
                    self.assertEqual(get("option_dielect_func"), [], "GW-only key removed")
                    self.assertEqual(get("replace_w_head"), [])
                if leaf in {"qsgw", "crpa"}:
                    self.assertEqual(get("task"), [leaf])
                    self.assertEqual(get("use_kpara_scf_eigvec"), ["f"])
                if leaf == "crpa":
                    self.assertEqual(get("use_fullcoul_eps"), ["t"])
                    self.assertEqual(get("use_fullcoul_wc"), ["t"])
                if leaf == "gw-solid-insulator-3d":
                    self.assertEqual(get("use_kpara_scf_eigvec"), ["t"])
                self.assertNotIn("use_scalapack", text)
                self.assertNotIn("use_cholesky", text)


class PresetApplicationTest(unittest.TestCase):
    def test_shell_and_python_apply_the_same_preset(self):
        for leaf in ("gw-supercell-3d", "gw-solid-insulator-2d", "gw-solid-metal-2d", "gw-solid-metal-3d",
                     "gw-atom-molecule", "rpa-total", "qsgw", "crpa"):
            with self.subTest(leaf=leaf), tempfile.TemporaryDirectory() as tmp:
                case = pathlib.Path(tmp) / "case"
                system_type = "molecule" if leaf == "gw-atom-molecule" else ("2D" if leaf.endswith("-2d") else "solid")
                subprocess.run(["bash", str(SCRIPT), "--case-dir", str(case), "--system-type", system_type, "--leaf", leaf],
                               check=True, capture_output=True, text=True)
                shell = (case / "librpa.in").read_text(encoding="utf-8")
                preset = load_preset(leaf)
                python = render_librpa_in(BASE_TEMPLATE[preset["base"]].read_text(encoding="utf-8"), preset)
                self.assertEqual(shell, python)
                self.assertIn(f"OH_MY_LIBRPA_LEAF={leaf}", (case / ".oh-my-librpa-route.env").read_text())

    def test_shell_refuses_a_leaf_that_needs_another_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = pathlib.Path(tmp) / "case"
            result = subprocess.run(["bash", str(SCRIPT), "--case-dir", str(case), "--system-type", "solid", "--leaf", "gw-atom-molecule"],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("molecule", result.stderr)
            result = subprocess.run(["bash", str(SCRIPT), "--case-dir", str(pathlib.Path(tmp) / "c2"), "--system-type", "solid", "--leaf", "rpa-delta-st-atom"],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no librpa.in preset", result.stderr)


if __name__ == "__main__":
    unittest.main()
