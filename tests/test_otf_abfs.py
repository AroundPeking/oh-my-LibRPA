"""Periodic OTF exports use the material's physical orbitals without external ABFs."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from oml_mcp.parsers import parse_abacus_input, parse_librpa_input
from oml_mcp.stru import sections
from oml_mcp.validators import validate_case

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "oh-my-librpa"
TEMPLATE = SKILL / "templates" / "abacus-librpa-gw" / "template"


class OtfBasisTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.select_case("new case")

    def select_case(self, name):
        self.case = self.root / name
        self.scf = self.case / "INPUT_scf"
        self.stru = self.case / "STRU"
        self.librpa = self.case / "librpa.in"

    def materialize(self, leaf="gw-solid-insulator-3d", shrink="true", cutoff="1e-5", system="solid"):
        return subprocess.run([
            "bash", SKILL / "scripts/materialize_gw_template.sh", "--case-dir", self.case,
            "--system-type", system, "--leaf", leaf, "--use-shrink-abfs", shrink,
            "--otf-eps-cut", cutoff,
        ], capture_output=True, text=True)

    def check_shell(self, success):
        for root in (ROOT, SKILL):
            result = subprocess.run(["bash", root / "scripts/check_consistency.sh", self.case,
                                     "--system-type", "solid"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
            if not success:
                self.assertIn("FAIL:", result.stderr)

    def audit(self, success):
        result = subprocess.run([
            sys.executable, ROOT / "scripts/verify_librpa_input.py", "--json",
            "--librpa-in", self.librpa, "--otf-input", self.scf,
        ], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["ok"], success)
        return data["otf"]

    def test_periodic_presets_with_and_without_shrink(self):
        template = sections((TEMPLATE / "STRU").read_text())
        del template["ABFS_ORBITAL"]
        for leaf in ("gw-solid-insulator-3d", "qsgw", "crpa"):
            for shrink in (True, False):
                with self.subTest(leaf=leaf, shrink=shrink):
                    self.select_case(f"case {leaf} {shrink}")
                    result = self.materialize(leaf, str(shrink).lower(), "2.5e-6")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(sections(self.stru.read_text()), template)
                    self.assertNotIn("exx_abfs_mode", (self.case / "INPUT_nscf").read_text())
                    scf = parse_abacus_input(self.scf)
                    self.assertEqual(scf.value("exx_abfs_mode"), "otf_2c_lri")
                    self.assertEqual(scf.value("exx_otf_out_abfs"), "1")
                    metadata = (self.case / ".oh-my-librpa-route.env").read_text()
                    self.assertIn("OH_MY_LIBRPA_OTF_EPS_CUT=2.5e-6", metadata)
                    self.assertEqual(float(scf.value("shrink_abfs_pca_thr")) >= 0, shrink)
                    consumer = parse_librpa_input(self.librpa)
                    for key in ("use_shrink_abfs", "use_shrink_chi"):
                        self.assertEqual(consumer.value(key), "t" if shrink else "f")
                    measurements = self.audit(True)["measurements"]
                    self.assertEqual(measurements["auxiliary_basis"],
                                     {"mode": "otf_2c_lri_generated", "threshold": 2.5e-6})
                    self.check_shell(True)
                    if leaf.startswith("gw"):
                        report = validate_case(self.case, task="gw", system_type="solid",
                                               use_symmetry=True, stage="input")
                        self.assertFalse([g for g in report.gates if g.status == "FAIL"])

    def test_coupled_gw_uses_the_replicated_layout(self):
        self.assertEqual(self.materialize().returncode, 0)
        text = self.librpa.read_text() + "crpa_enabled = true\n"
        self.librpa.write_text(text)
        self.check_shell(False)
        self.audit(False)
        self.librpa.write_text(text.replace("use_kpara_scf_eigvec = t", "use_kpara_scf_eigvec = f"))
        self.check_shell(True)
        self.audit(True)

    def test_invalid_cutoffs_and_molecule_rejected_before_creating_case(self):
        for value in ("0", "-1", "nan", "Inf", "1e999", "1e-999", "1e-5 trailing", ""):
            with self.subTest(value=value):
                self.assertNotEqual(self.materialize(cutoff=value).returncode, 0)
                self.assertFalse(self.case.exists())
        self.assertNotEqual(self.materialize("gw-atom-molecule", system="molecule").returncode, 0)
        self.assertFalse(self.case.exists())

    def test_reject_mixed_external_and_generated_functions(self):
        self.assertEqual(self.materialize().returncode, 0)
        self.stru.write_text((TEMPLATE / "STRU").read_text())
        self.check_shell(False)
        self.assertIn("ABFS_ORBITAL", self.audit(False)["message"])
        report = validate_case(self.case, task="gw", system_type="solid", use_symmetry=True, stage="input")
        self.assertIn("abacus.otf_2c_lri", [g.gate_id for g in report.gates if g.status == "FAIL"])

    def test_explicit_stru_and_shrink_setting(self):
        self.assertEqual(self.materialize().returncode, 0)
        self.stru.rename(self.case / "actual.stru")
        self.stru.write_text((TEMPLATE / "STRU").read_text())
        scf = self.scf.read_text() + "stru_file actual.stru\n"
        self.scf.write_text(scf)
        self.check_shell(True)
        self.audit(True)
        self.scf.write_text(scf.replace("shrink_abfs_pca_thr     1e-4", "shrink_abfs_pca_thr bogus"))
        self.check_shell(False)
        self.audit(False)

    def test_single_space_needs_unshrunk_response(self):
        self.assertEqual(self.materialize(shrink="false").returncode, 0)
        self.librpa.write_text(self.librpa.read_text().replace("use_shrink_chi = f", "use_shrink_chi = t"))
        self.check_shell(False)
        self.assertIn("use_shrink_chi", self.audit(False)["message"])

    def test_otf_does_not_weaken_default_or_overwrite_a_case(self):
        self.assertEqual((ROOT / "scripts/materialize_gw_template.sh").read_bytes(),
                         (SKILL / "scripts/materialize_gw_template.sh").read_bytes())
        subprocess.run(["bash", SKILL / "scripts/materialize_gw_template.sh", "--case-dir", self.case,
                        "--system-type", "solid"], capture_output=True, check=True)
        self.assertNotEqual(self.materialize().returncode, 0)
        self.assertEqual(self.stru.read_bytes(), (TEMPLATE / "STRU").read_bytes())
        self.assertIsNone(parse_abacus_input(self.scf).value("exx_abfs_mode"))
        self.stru.write_text(self.stru.read_text().split("ABFS_ORBITAL")[0])
        self.check_shell(False)

    def test_unshrunk_export_cannot_be_used_as_shrunk(self):
        self.assertEqual(self.materialize(shrink="false").returncode, 0)
        self.librpa.write_text(self.librpa.read_text().replace("use_shrink_abfs = f", "use_shrink_abfs = t"))
        self.check_shell(False)
        self.assertIn("shrink_abfs_pca_thr", self.audit(False)["message"])

    def test_bad_or_missing_evidence_fails_the_task_audit(self):
        self.assertEqual(self.materialize("qsgw").returncode, 0)
        original = self.scf.read_text()
        for value in ("0", "NaN", "-1.2", "1e999"):
            self.scf.write_text(original.replace("exx_otf_eps_cut\t1e-5", "exx_otf_eps_cut\t" + value))
            self.assertIn("exx_otf_eps_cut", self.audit(False)["message"])
        self.scf.write_text(original + "exx_otf_eps_cut 1e-6\n")
        self.assertIn("duplicate", self.audit(False)["message"])
        self.scf.write_text(original.replace("out_librpa_reader_version 1", "out_librpa_reader_version 0"))
        self.assertIn("reader-v1", self.audit(False)["message"])
        self.scf.write_text(original.replace("exx_otf_eps_cut", "# exx_otf_eps_cut"))
        self.assertIn("exx_otf_eps_cut", self.audit(False)["message"])
        self.scf.write_text(original + "stru_file missing.stru\n")
        self.assertIn("missing.stru", self.audit(False)["message"])
        self.scf.unlink()
        self.assertIn("not found", self.audit(False)["message"])
