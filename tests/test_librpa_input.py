import tempfile
import unittest
from pathlib import Path

from oml_mcp.librpa_input import audit_librpa_in


def _write(directory: Path, text: str, name: str = "librpa.in") -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


class LibrpaInputAuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_clean_3d_input_passes(self):
        path = _write(
            self.root,
            "task = g0w0\nnfreq = 16\noption_dielect_func = 3\n"
            "use_fullcoul_wc = f\ncs_threshold = 0\n",
        )
        report = audit_librpa_in(path, dimension="3d", require_cs_threshold=True)
        self.assertTrue(report.ok, [f.to_dict() for f in report.findings])
        self.assertEqual(report.findings[0].status, "PASS")

    def test_replicated_states_for_qsgw_and_crpa(self):
        for task in ("qsgw", "crpa", "g0w0\ncrpa_enabled = true"):
            with self.subTest(task=task):
                text = f"task = {task}\nuse_kpara_scf_eigvec = t\n"
                report = audit_librpa_in(_write(self.root, text), dimension="3d")
                self.assertIn("librpa.input.replicated", [f.gate_id for f in report.findings if f.status == "FAIL"])
        self.assertTrue(audit_librpa_in(
            _write(self.root, "task = g0w0\nuse_kpara_scf_eigvec = t\n"), dimension="3d"
        ).ok)

    def test_full_coulomb_belongs_to_standalone_screening(self):
        full = "use_fullcoul_eps = t\nuse_fullcoul_wc = t\n"

        def check(text):
            return audit_librpa_in(_write(self.root, text), dimension="3d")

        self.assertTrue(check("task = crpa\n" + full).ok)
        self.assertFalse(check("task = crpa\n").ok)  # Wc defaults to cut.
        external = "task = crpa\ncrpa_model_file = model.in\n"
        self.assertEqual(check(external).findings[0].status, "WARN")
        self.assertFalse(check(external + "crpa_analysis_only = false\n").ok)
        for key in ("eps", "wc"):
            self.assertFalse(check("task = crpa\n" + full.replace(f"_{key} = t", f"_{key} = f")).ok)
        self.assertTrue(check("task = crpa\ncrpa_analysis_only = t\nuse_fullcoul_wc = f\n").ok)
        self.assertFalse(check("task = crpa\ncrpa_enabled = t\n" + full).ok)
        self.assertFalse(check("task = g0w0\ncrpa_enabled = t\ncrpa_analysis_only = t\n").ok)
        self.assertTrue(check("task = g0w0\ncrpa_enabled = t\nuse_fullcoul_wc = f\n").ok)
        self.assertFalse(check("task = g0w0\ncrpa_enabled = t\n" + full).ok)

    def test_crpa_checks_the_live_response_only_for_screening(self):
        def check(text):
            return audit_librpa_in(_write(self.root, text), dimension="3d")

        for case in ("task = crpa\nuse_fullcoul_wc = t\n", "task = qsgw\ncrpa_enabled = t\n"):
            for switch in ("t", "f"):
                self.assertTrue(check(case + f"use_shrink_abfs = {switch}\nuse_shrink_chi = {switch}\n").ok)
            for incompatible in (
                "use_shrink_abfs = f\nuse_shrink_chi = t", "use_shrink_abfs = t\nuse_shrink_chi = f",
                "tfgrids_type = fd_matsubara", "n_bands_chi0 = 0",
                "n_bands_exclude_chi0 = 1", "chi0_method = conventional",
            ):
                with self.subTest(case=case, incompatible=incompatible):
                    findings = check(case + incompatible + "\n").findings
                    self.assertIn("librpa.input.crpa", [f.gate_id for f in findings if f.status == "FAIL"])
        self.assertFalse(check("task = g0w0\ncrpa_enabled = t\nread_sigc_mat_rf = t\n").ok)
        self.assertTrue(check("task = crpa\ncrpa_analysis_only = t\nn_bands_chi0 = 8\n").ok)
        self.assertTrue(check("task = qsgw\nn_bands_chi0 = 8\n").ok)

    def test_strict_2d_gw_switches_do_not_supply_crpa_wings(self):
        text = ("task = crpa\nreplace_w_head = t\noption_dielect_func = 3\n"
                "use_fullcoul_wc = t\nuse_2d_dielectric = t\n")
        self.assertFalse(audit_librpa_in(_write(self.root, text), dimension="2d").ok)
        self.assertTrue(audit_librpa_in(_write(self.root, text + "crpa_analysis_only = t\n"), dimension="2d").ok)

    def test_crpa_optics_also_apply_to_coupled_screening(self):
        for case in ("task = crpa\nuse_fullcoul_wc = t\n", "task = g0w0\ncrpa_enabled = t\n"):
            for head, option, two_d, valid in (
                ("f", 0, "f", True), ("t", 3, "f", True), ("f", 3, "f", False),
                ("t", 4, "f", False), ("t", 53, "f", False), ("t", 3, "t", False),
            ):
                with self.subTest(case=case, head=head, option=option, two_d=two_d):
                    text = case + f"replace_w_head = {head}\noption_dielect_func = {option}\nuse_2d_dielectric = {two_d}\n"
                    self.assertEqual(audit_librpa_in(_write(self.root, text), dimension="3d").ok, valid)

    def test_qsgw_hartree_cannot_alias_screening_prefixes(self):
        for dedicated, ordinary in (
            ("prefix_coul_hartree", "prefix_coul_full"), ("prefix_coul_hartree", "prefix_coul_cut"),
            ("prefix_lri_coeff_hartree", "prefix_lri_coeff"),
            ("prefix_lri_coeff_hartree", "prefix_lri_coeff_shrink"),
        ):
            text = f"task = qsgw\n{dedicated} = shared_\n{ordinary} = shared_\n"
            with self.subTest(ordinary=ordinary):
                self.assertFalse(audit_librpa_in(_write(self.root, text), dimension="3d").ok)
                fixed = text + "qsgw_update_hartree = f\n"
                self.assertTrue(audit_librpa_in(_write(self.root, fixed), dimension="3d").ok)

    def test_qsgw_starting_point_and_velocity(self):
        base = "task = qsgw\nreplace_w_head = t\noption_dielect_func = "
        report = audit_librpa_in(_write(self.root, base + "3\n"), dimension="3d")
        self.assertEqual({f.gate_id for f in report.findings if f.status == "WARN"},
                         {"librpa.input.hartree", "librpa.input.qsgw_optics"})
        for option, velocity, valid in ((3, "current_hr", True), (3, "rotate_reference", True),
                                        (3, "reference", False), (4, "reference", True), (6, "current_hr", False)):
            with self.subTest(option=option, velocity=velocity):
                text = base + f"{option}\nqsgw_headwing_velocity = {velocity}\nqsgw_update_hartree = false\n"
                self.assertEqual(audit_librpa_in(_write(self.root, text), dimension="3d").ok, valid)

    def test_dump_alias_is_rejected(self):
        path = _write(
            self.root,
            "task = g0w0\nnfreq = 16\noption_dielect_func = 3\n"
            "use_fullcoul_wc = f\ncs_R_threshold = 0\n",
        )
        report = audit_librpa_in(path, dimension="3d", require_cs_threshold=True)
        self.assertFalse(report.ok)
        gate_ids = [f.gate_id for f in report.findings]
        self.assertIn("librpa.input.dump_alias", gate_ids)
        self.assertIn("librpa.input.cs_threshold", gate_ids)

    def test_dump_header_is_rejected(self):
        path = _write(
            self.root,
            "Begin driver parameters\n"
            "task = g0w0\ncs_threshold = 0\noption_dielect_func = 3\n"
            "End control parameters\n",
        )
        report = audit_librpa_in(path, dimension="3d")
        self.assertFalse(report.ok)
        self.assertIn("librpa.input.dump_shape", [f.gate_id for f in report.findings])

    def test_duplicate_keys_are_rejected(self):
        path = _write(self.root, "task = g0w0\ntask = exx\n")
        report = audit_librpa_in(path, dimension="3d")
        self.assertFalse(report.ok)
        self.assertIn("librpa.input.duplicates", [f.gate_id for f in report.findings])

    def test_3d_input_rejects_strict2d_switches(self):
        path = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 4\nuse_fullcoul_wc = t\n",
        )
        report = audit_librpa_in(path, dimension="3d")
        self.assertFalse(report.ok)
        self.assertIn("librpa.input.dielect", [f.gate_id for f in report.findings])

    def test_strict2d_input_passes_only_with_the_full_contract(self):
        # option_dielect_func = 3 is the only value that builds the wing: the
        # G0W0 driver passes need_wing = (option_dielect_func == 3). Value 4
        # enters the same block with need_wing false, which is head-only.
        # rpa_headwing_mode is not part of a GW contract at all.
        complete = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 3\nuse_fullcoul_wc = t\n"
            "use_2d_dielectric = t\n",
            "complete.in",
        )
        self.assertTrue(audit_librpa_in(complete, dimension="2d").ok)
        head_only = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 4\nuse_fullcoul_wc = t\n"
            "use_2d_dielectric = t\n",
            "head_only.in",
        )
        report = audit_librpa_in(head_only, dimension="2d")
        self.assertFalse(report.ok)
        self.assertIn("expected 3", report.findings[0].message)
        partial = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 3\nuse_fullcoul_wc = t\n",
            "partial.in",
        )
        self.assertFalse(audit_librpa_in(partial, dimension="2d").ok)

    def test_strict2d_input_rejects_the_full_bz_headwing_option_53(self):
        # 53 builds head AND wing like 3 and adds the full-BZ direct head/wing
        # inputs; atoms, molecules and 3D supercells need it (user decision
        # 2026-11-30). LibRPA master_ghj refuses it with use_2d_dielectric = t
        # (src/api/compute_g0w0.cpp: "53 requires use_2d_dielectric=false").
        path = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 53\nuse_fullcoul_wc = t\n"
            "use_2d_dielectric = t\n",
            "full_bz_2d.in",
        )
        report = audit_librpa_in(path, dimension="2d")
        self.assertFalse(report.ok)
        self.assertIn("use_2d_dielectric=false", report.findings[0].message)
        path3d = _write(self.root, "task = g0w0\noption_dielect_func = 53\n", "full_bz_3d.in")
        self.assertTrue(audit_librpa_in(path3d, dimension="3d").ok)

    def test_missing_cs_threshold_only_fails_when_required(self):
        path = _write(self.root, "task = g0w0\noption_dielect_func = 3\n")
        self.assertTrue(audit_librpa_in(path, dimension="3d").ok)
        report = audit_librpa_in(path, dimension="3d", require_cs_threshold=True)
        self.assertFalse(report.ok)
        self.assertIn("librpa.input.cs_threshold", [f.gate_id for f in report.findings])

    def test_frequency_points_must_match_nfreq(self):
        librpa = _write(self.root, "task = g0w0\nnfreq = 6\noption_dielect_func = 3\n")
        control = self.root / "control.in"
        control.write_text("frequency_points 16\n", encoding="utf-8")
        report = audit_librpa_in(librpa, dimension="3d", control_in=control)
        self.assertFalse(report.ok)
        self.assertIn("librpa.input.frequency_pair", [f.gate_id for f in report.findings])

    def test_finite_t_qsgw_checks(self):
        bad_routing = _write(
            self.root,
            "task = qsgw\ntfgrids_type = fd_matsubara\nparallel_routing = libgdla\n"
            "fn_thermal_tau_grid = tau.dat\nfn_thermal_gw_grid = gw.dat\n",
            "ft_bad_routing.in",
        )
        rep = audit_librpa_in(bad_routing, dimension="3d")
        self.assertFalse(rep.ok)
        self.assertIn("librpa.input.qsgw_thermal", [f.gate_id for f in rep.findings if f.status == "FAIL"])

        half_grid = _write(
            self.root,
            "task = qsgw\ntfgrids_type = fd_matsubara\nparallel_routing = libri\n"
            "fn_thermal_tau_grid = tau.dat\n",
            "ft_half_grid.in",
        )
        rep = audit_librpa_in(half_grid, dimension="3d")
        self.assertFalse(rep.ok)
        self.assertIn("librpa.input.qsgw_thermal", [f.gate_id for f in rep.findings if f.status == "FAIL"])

        fixed_hartree = _write(
            self.root,
            "task = qsgw\ntfgrids_type = fd_matsubara\nparallel_routing = libri\n"
            "fn_thermal_tau_grid = tau.dat\nfn_thermal_gw_grid = gw.dat\n"
            "qsgw_update_hartree = false\nqsgw_output_qp = false\n",
            "ft_fixed_h.in",
        )
        rep = audit_librpa_in(fixed_hartree, dimension="3d")
        self.assertTrue(rep.ok)
        warn_ids = {f.gate_id for f in rep.findings if f.status == "WARN"}
        self.assertIn("librpa.input.qsgw_thermal", warn_ids)
        self.assertIn("librpa.input.qsgw_output_qp", warn_ids)

    def test_gpu_ddla_eigensolver_guard_and_band_path_disabled(self):
        unpinned = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 3\nuse_gpu = t\n"
            "use_gpu_replace_scalapack = t\nlinear_algorithm = ddla\n"
            "fn_band_kpath_info = NONE_DISABLE_BAND_PATH\n",
            "ddla_warn.in",
        )
        rep = audit_librpa_in(unpinned, dimension="3d")
        self.assertTrue(rep.ok)
        warn_ids = {f.gate_id for f in rep.findings if f.status == "WARN"}
        self.assertIn("librpa.input.gpu_ddla_eigensolver", warn_ids)
        self.assertIn("librpa.input.band_path_disabled", warn_ids)

        explicit_ddla_eigen = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 3\nuse_gpu = t\n"
            "use_gpu_replace_scalapack = t\nlinear_algorithm = ddla\n"
            "eigensolver_method = ddla\n",
            "ddla_fail.in",
        )
        rep = audit_librpa_in(explicit_ddla_eigen, dimension="3d")
        self.assertFalse(rep.ok)
        self.assertIn("librpa.input.gpu_ddla_eigensolver", [f.gate_id for f in rep.findings if f.status == "FAIL"])

        safe_pinned = _write(
            self.root,
            "task = g0w0\noption_dielect_func = 3\nuse_gpu = t\n"
            "use_gpu_replace_scalapack = t\nlinear_algorithm = ddla\n"
            "eigensolver_method = scalapack\n",
            "ddla_safe.in",
        )
        rep = audit_librpa_in(safe_pinned, dimension="3d")
        self.assertTrue(rep.ok)
        self.assertEqual(rep.findings[0].status, "PASS")


if __name__ == "__main__":
    unittest.main()


class RegularizationEchoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_echo_must_match_the_input(self):
        from oml_mcp.librpa_input import check_regularization_echo

        librpa = _write(self.root, "task = g0w0\nminimax_regulation = 1e-12\n")
        log = self.root / "LibRPA.1.out"
        log.write_text(
            "Begin driver parameters\nminimax_regulation = 1e-12\nEnd control parameters\n",
            encoding="utf-8",
        )
        self.assertEqual(check_regularization_echo(librpa, (log,)).status, "PASS")
        log.write_text(
            "Begin driver parameters\nminimax_regulation = 0\nEnd control parameters\n",
            encoding="utf-8",
        )
        self.assertEqual(check_regularization_echo(librpa, (log,)).status, "FAIL")

    def test_missing_line_in_a_dump_fails(self):
        from oml_mcp.librpa_input import check_regularization_echo

        librpa = _write(self.root, "task = g0w0\nminimax_regulation = 1e-12\n")
        log = self.root / "LibRPA.1.out"
        log.write_text(
            "Begin driver parameters\nnfreq = 16\nEnd control parameters\n",
            encoding="utf-8",
        )
        finding = check_regularization_echo(librpa, (log,))
        self.assertEqual(finding.status, "FAIL")
        self.assertIn("may ignore", finding.message)

    def test_the_penalty_value_is_validated(self):
        negative = _write(self.root, "task = g0w0\nminimax_regulation = -1e-12\n", "negative.in")
        self.assertFalse(audit_librpa_in(negative, dimension="3d").ok)
        deviating = _write(self.root, "task = g0w0\nminimax_regulation = 1e-13\n", "deviate.in")
        report = audit_librpa_in(deviating, dimension="3d")
        self.assertTrue(report.ok)
        self.assertIn("librpa.input.penalty", [f.gate_id for f in report.findings])
