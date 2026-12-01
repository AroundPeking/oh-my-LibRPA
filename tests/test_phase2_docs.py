import json
import pathlib
import unittest


REPOSITORY = pathlib.Path(__file__).resolve().parents[1]


class PhaseTwoDocumentationTest(unittest.TestCase):
    def test_stable_skill_does_not_force_historical_routes_through_mcp(self):
        text = (REPOSITORY / "skills" / "oh-my-librpa" / "SKILL.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("stable compatibility lane", text.lower())
        self.assertIn("nspin = 2", text)
        self.assertNotIn("Use OML MCP first", text)
        self.assertNotIn("Never bypass MCP", text)

    def test_plugin_registers_only_the_experimental_mcp_name(self):
        manifest = json.loads((REPOSITORY / ".mcp.json").read_text(encoding="utf-8"))

        self.assertEqual(set(manifest["mcpServers"]), {"oh-my-librpa-mcp-test"})
        self.assertEqual(
            manifest["mcpServers"]["oh-my-librpa-mcp-test"]["command"],
            "./bin/oh-my-librpa-mcp",
        )

    def test_installation_guide_separates_production_and_admission_profiles(self):
        text = (REPOSITORY / "docs" / "guide" / "installation.md").read_text(
            encoding="utf-8"
        )

        for phrase in (
            "oh-my-librpa-mcp-test",
            "stable skills lane",
            "nspin=2",
            "19 MCP tools",
            "inspect_admission_manifest",
            "inspect_route_benchmark",
            "evaluate_route_benchmark",
            "evaluate_route_benchmark_suite",
            "inspect_grid_coulomb_consistency",
            "inspect_sternheimer_comparison",
            "evaluate_admission",
            "propose_evolution_candidate",
            "abacus-master-ghj-librpa-0.7.0-pyatb-headwing-2026-08",
            "abacus-librpa-2026-08-30-v2",
            "abacus-librpa-2026-08-30-v3",
            "abacus-librpa-2026-09-03-v4",
            "1648a8a344427ae1b6394912bf677c4a20e053f2",
            "v1_sternheimer_coulomb_iq_",
            "TESTABLE",
            "not promoted automatically",
        ):
            self.assertIn(phrase, text)

    def test_version_metadata_is_consistent(self):
        plugin = json.loads((REPOSITORY / ".codex-plugin" / "plugin.json").read_text())
        pyproject = (REPOSITORY / "pyproject.toml").read_text(encoding="utf-8")
        package = (REPOSITORY / "oml_mcp" / "__init__.py").read_text(encoding="utf-8")
        server = (REPOSITORY / "oml_mcp" / "server.py").read_text(encoding="utf-8")

        self.assertEqual(plugin["version"], "0.5.0")
        self.assertIn('version = "0.5.0"', pyproject)
        self.assertIn('"known_issues/*.json"', pyproject)
        self.assertIn('"parameter_prescriptions/*.json"', pyproject)
        self.assertNotIn('"benchmark_suites/*.json"', pyproject)
        self.assertIn('__version__ = "0.5.0"', package)
        self.assertIn('version="0.5.0"', server)

    def test_siab_first_order_wavefunction_plan_is_preserved(self):
        text = (
            REPOSITORY / "docs" / "research-siab-first-order-wavefunction-plan.md"
        ).read_text(encoding="utf-8")

        for phrase in (
            "uniform real-space grid",
            "plane-wave `Ecut`",
            "delta-Sternheimer",
            "first-order atomic and molecular wavefunctions",
            "SIAB `DPSI`",
        ):
            self.assertIn(phrase, text)

if __name__ == "__main__":
    unittest.main()
