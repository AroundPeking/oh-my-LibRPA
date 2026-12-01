import pathlib
import sys
import tempfile
import unittest

import numpy as np

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from oml_mcp.server import build_server
from oml_mcp.profiles import V2_PROFILE_ID

from tests.test_artifacts import write_eigenvector_v1
from tests.test_sternheimer_diagnostics import write_comparison_fixture, write_grid_coulomb
import tests.test_validators as validator_fixtures


class MCPServerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = build_server()

    async def test_exact_tool_surface_and_annotations(self):
        tools = await self.server.list_tools()
        self.assertEqual(
            {tool.name for tool in tools},
            {
                "inspect_profile",
                "ingest_case",
                "plan_case",
                "validate_case",
                "inspect_reader_v1",
                "inspect_grid_coulomb_consistency",
                "inspect_sternheimer_comparison",
                "inspect_coulomb_matrix",
                "run_diagnostic_battery",
                "score_run_steps",
            },
        )
        forbidden = ("shell", "ssh", "cleanup", "delete", "command", "run_job")
        self.assertFalse(any(word in tool.name for tool in tools for word in forbidden))
        for tool in tools:
            annotations = tool.annotations
            self.assertIsNotNone(annotations)
            self.assertTrue(annotations.read_only_hint, tool.name)
            self.assertFalse(annotations.destructive_hint, tool.name)

        by_name = {tool.name: tool for tool in tools}
        stage_schema = by_name["run_diagnostic_battery"].input_schema
        self.assertEqual(
            stage_schema["properties"]["stages"]["anyOf"][0]["items"]["enum"],
            ["scf", "pyatb", "nscf", "preprocess", "librpa", "aims"],
        )

    async def call(self, name: str, arguments: dict):
        result = await self.server.call_tool(name, arguments)
        self.assertFalse(result.is_error, result.content)
        self.assertIsNotNone(result.structured_content)
        return result.structured_content

    async def test_profile_intake_plan_and_validation_return_structured_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            validator_fixtures.WorkflowValidatorTest().make_case(root)

            profile = await self.call("inspect_profile", {})
            intake = await self.call("ingest_case", {"path": str(root)})
            plan = await self.call(
                "plan_case",
                {
                    "path": str(root),
                    "task": "gw",
                    "system_type": "solid",
                    "use_symmetry": True,
                },
            )
            report = await self.call(
                "validate_case",
                {
                    "path": str(root),
                    "task": "gw",
                    "system_type": "solid",
                    "use_symmetry": True,
                    "stage": "pre_librpa",
                },
            )

        self.assertEqual(profile["components"]["librpa"]["ref"], "master_ghj")
        self.assertEqual(intake["stack"], "abacus_librpa")
        self.assertEqual(plan["route"], "periodic_gw_symmetry")
        self.assertTrue(report["accepted"], report)

    async def test_planner_exposes_the_four_registered_routes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            (root / "INPUT_scf").write_text("INPUT_PARAMETERS\nrpa 1\n", encoding="utf-8")
            (root / "STRU").write_text("ATOMIC_SPECIES\n", encoding="utf-8")

            profile = await self.call("inspect_profile", {"profile_id": V2_PROFILE_ID})
            plan = await self.call(
                "plan_case",
                {
                    "path": str(root),
                    "task": "rpa",
                    "system_type": "molecule",
                    "response_method": "sternheimer",
                    "profile_id": V2_PROFILE_ID,
                },
            )

        self.assertEqual(profile["profile_id"], V2_PROFILE_ID)
        self.assertEqual(plan["route"], "molecular_delta_st_rpa")
        self.assertEqual(plan["stages"], ["ground_state", "sternheimer", "librpa"])
        self.assertEqual(plan["options"]["capability"]["status"], "TESTABLE")

    async def test_reader_v1_dispatches_by_artifact_kind(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = pathlib.Path(tmpdir) / "KS_eigenvector_0.dat"
            write_eigenvector_v1(path)
            info = await self.call(
                "inspect_reader_v1",
                {"path": str(path), "artifact_kind": "eigenvector"},
            )

        self.assertTrue(info["accepted"])
        self.assertEqual(info["format_version"], "v1")
        self.assertEqual(info["metadata"]["nstates"], 3)

    async def test_coulomb_matrix_tool_reports_psd_and_indefinite_blocks(self):
        from tests.test_stage_inspection import write_coulomb_block

        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            write_coulomb_block(
                root / "v1_coulomb_full_iq_1_rank0.dat",
                np.diag([4.0, 9.0]).astype(np.complex128),
            )
            clean = await self.call("inspect_coulomb_matrix", {"path": str(root)})

            write_coulomb_block(
                root / "v1_coulomb_full_iq_2_rank0.dat",
                np.diag([-1.0, 9.0]).astype(np.complex128),
            )
            indefinite = await self.call("inspect_coulomb_matrix", {"path": str(root)})

        self.assertEqual(clean["status"], "PASS")
        self.assertEqual(clean["counts"]["FAIL"], 0)
        self.assertEqual(indefinite["counts"]["FAIL"], 1)
        indefinite_gate = next(
            gate
            for gate in indefinite["gates"]
            if gate["gate_id"] == "coulomb.psd_hermitian.iq_2"
        )
        self.assertEqual(indefinite_gate["status"], "FAIL")
        self.assertIn("negative_eigenvalue_count=1", indefinite_gate["evidence"])

    async def test_diagnostic_battery_tool_scans_clean_and_empty_runs(self):
        from tests.test_diagnostic_canary import _write_full_clean_run

        with tempfile.TemporaryDirectory() as tmpdir:
            clean_root = pathlib.Path(tmpdir) / "clean"
            _write_full_clean_run(clean_root)
            clean = await self.call(
                "run_diagnostic_battery", {"run_path": str(clean_root)}
            )

            empty_root = pathlib.Path(tmpdir) / "empty"
            empty_root.mkdir()
            empty = await self.call(
                "run_diagnostic_battery", {"run_path": str(empty_root)}
            )

        self.assertEqual(clean["status"], "PASS")
        self.assertNotIn("promotion_evidence", clean)
        self.assertEqual(empty["remediation"]["matched_count"], 0)

    async def test_stdio_protocol_initializes_lists_and_calls_tools(self):
        repository = pathlib.Path(__file__).resolve().parents[1]
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "oml_mcp.server"],
            cwd=repository,
        )
        with open("/dev/null", "w", encoding="utf-8") as devnull:
            async with stdio_client(parameters, errlog=devnull) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    initialized = await session.initialize()
                    listed = await session.list_tools()
                    called = await session.call_tool("inspect_profile", {})

        self.assertEqual(initialized.server_info.name, "oh-my-librpa")
        self.assertEqual(len(listed.tools), 10)
        self.assertFalse(called.is_error)
        self.assertEqual(called.structured_content["components"]["librpa"]["ref"], "master_ghj")

    async def test_sternheimer_comparison_tool_returns_numerical_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            write_comparison_fixture(root)

            report = await self.call(
                "inspect_sternheimer_comparison",
                {"path": str(root), "iq": 21, "ifreq": 1},
            )

        self.assertTrue(report["ok"])
        self.assertEqual(report["status"], "EVALUATED")
        self.assertLess(
            report["measurements"]["component_reconstruction_relative_error"],
            1.0e-14,
        )

    async def test_grid_coulomb_tool_runs_without_response_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            write_comparison_fixture(root)
            for path in root.glob("v1_sternheimer_*.dat"):
                if not path.name.startswith("v1_sternheimer_coulomb_iq_"):
                    path.unlink()
            write_grid_coulomb(
                root / "STERNHEIMER_GRID_COULOMB.dat",
                np.diag([4.0, 9.0]).astype(np.complex128),
            )

            report = await self.call(
                "inspect_grid_coulomb_consistency",
                {"path": str(root), "iq": 21},
            )

        self.assertTrue(report["ok"])
        self.assertEqual(report["status"], "EVALUATED")

if __name__ == "__main__":
    unittest.main()
