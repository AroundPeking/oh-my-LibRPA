"""Read-only MCP server for OML.

Ten inspection tools, nothing that writes, submits, or deletes. The controlled-execution,
admission, benchmark and evolution tools were retired on 2026-12-01 with the closed-loop
program they belonged to; the Python validators behind these tools are unchanged and are
what ``check_consistency.sh`` and the skills rely on.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .artifacts import inspect_eigenvector_v1, inspect_headwing_directory, inspect_velocity_v1
from .coulomb_diagnostics import inspect_coulomb_psd_hermitian
from .diagnostic_canary import run_diagnostic_battery as run_diagnostic_battery_data
from .intake import ingest_case as ingest_case_data
from .planner import plan_case as plan_case_data
from .profiles import load_profile
from .step_scorecard import score_run_steps as score_run_steps_data
from .sternheimer_diagnostics import (
    inspect_grid_coulomb_consistency as inspect_grid_coulomb_consistency_data,
    inspect_sternheimer_comparison as inspect_sternheimer_comparison_data,
)
from .validators import validate_case as validate_case_data

ArtifactKind = Literal["eigenvector", "velocity", "headwing"]
Stage = Literal["scf", "pyatb", "nscf", "preprocess", "librpa", "aims"]


def _read_only_annotations() -> ToolAnnotations:
    return ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def _external_read_annotations() -> ToolAnnotations:
    return ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)


def build_server() -> MCPServer:
    server = MCPServer(
        name="oh-my-librpa",
        title="Oh-My-LibRPA",
        description="Read-only validation of ABACUS, FHI-aims and LibRPA cases",
        instructions=(
            "Inspect and validate a case before anything is submitted. Every tool is read-only: "
            "no tool accepts shell, SSH, Slurm, cleanup, or retry commands."
        ),
        version="0.5.0",
    )
    annotations = _read_only_annotations()

    @server.tool(name="inspect_profile", description="Return a registered ABACUS, LibRPA and PyATB revision record and its workflow contract. Registered profiles serve reproduction only.", annotations=annotations, structured_output=True)
    def inspect_profile(profile_path: str | None = None, profile_id: str | None = None) -> dict[str, Any]:
        """Inspect a registered OML profile without changing it."""
        return load_profile(profile_path, profile_id=profile_id)

    @server.tool(name="ingest_case", description="Classify a local case and fingerprint every discovered input or artifact.", annotations=annotations, structured_output=True)
    def ingest_case(path: str) -> dict[str, Any]:
        """Inspect case ownership and immutable input fingerprints."""
        return ingest_case_data(Path(path)).to_dict()

    @server.tool(name="plan_case", description="Select the deterministic read-only GW or RPA stage graph for a case.", annotations=annotations, structured_output=True)
    def plan_case(
        path: str,
        task: Literal["gw", "rpa"],
        system_type: Literal["atom", "molecule", "solid", "2d"],
        use_symmetry: bool = False,
        soc: bool = False,
        headwing: bool | None = None,
        response_method: Literal["sos", "sternheimer"] = "sos",
        profile_id: str | None = None,
    ) -> dict[str, Any]:
        """Plan a supported ABACUS plus LibRPA route without writing files."""
        return plan_case_data(Path(path), task=task, system_type=system_type, use_symmetry=use_symmetry, soc=soc,
                              headwing=headwing, response_method=response_method, profile_id=profile_id).to_dict()

    @server.tool(name="validate_case", description="Run every static gate on an ABACUS plus LibRPA case: parameters, symmetry, shrink, dataset, reader-v1 handoff. Returns PASS/WARN/FAIL/SKIP per gate with evidence and repair.", annotations=annotations, structured_output=True)
    def validate_case(
        path: str,
        task: Literal["gw", "rpa"],
        system_type: Literal["atom", "molecule", "solid", "2d"],
        use_symmetry: bool = False,
        soc: bool = False,
        headwing: bool | None = None,
        stage: Literal["input", "pre_librpa"] = "pre_librpa",
        response_method: Literal["sos", "sternheimer"] = "sos",
        profile_id: str | None = None,
    ) -> dict[str, Any]:
        """Validate an ABACUS plus LibRPA case and return every gate."""
        return validate_case_data(Path(path), task=task, system_type=system_type, use_symmetry=use_symmetry, soc=soc,
                                  headwing=headwing, stage=stage, response_method=response_method, profile_id=profile_id).to_dict()

    @server.tool(name="inspect_reader_v1", description="Validate a LibRPA reader-v1 eigenvector, velocity, or head/wing directory.", annotations=annotations, structured_output=True)
    def inspect_reader_v1(path: str, artifact_kind: ArtifactKind) -> dict[str, Any]:
        """Inspect reader-v1 metadata and payload bounds without loading matrices."""
        artifact_path = Path(path)
        if artifact_kind == "eigenvector":
            return inspect_eigenvector_v1(artifact_path).to_dict()
        if artifact_kind == "velocity":
            return inspect_velocity_v1(artifact_path).to_dict()
        return inspect_headwing_directory(artifact_path).to_dict()

    @server.tool(name="run_diagnostic_battery", description=(
        "Run the fast reference-free diagnostic battery over a run directory: "
        "per-stage output gates, Coulomb PSD/Hermitian, nbands==nbasis, "
        "LibRPA scalar finiteness, and curated known-issue remediation."),
        annotations=_external_read_annotations(), structured_output=True)
    def run_diagnostic_battery(run_path: str, stages: list[Stage] | None = None, include_remediation: bool = True) -> dict[str, Any]:
        """Scan one run directory without changing it."""
        return run_diagnostic_battery_data(Path(run_path), stages=stages, include_remediation=include_remediation)

    @server.tool(name="score_run_steps", description=(
        "Score one complete run step by step (SCF, NSCF, PyATB, Coulomb dataset, preprocess, "
        "LibRPA, handoff) on the fixed 100-point table, with curated remediation for lost points."),
        annotations=_external_read_annotations(), structured_output=True)
    def score_run_steps(run_path: str) -> dict[str, Any]:
        """Attribute the diagnostic gates to the step where the work happened."""
        return score_run_steps_data(Path(run_path))

    @server.tool(name="inspect_coulomb_matrix", description=(
        "Check every reader-v1 full-Coulomb q block for Hermiticity and positive-semidefiniteness "
        "without any reference or clipping."),
        annotations=_external_read_annotations(), structured_output=True)
    def inspect_coulomb_matrix(path: str, hermitian_relative_tolerance: float = 1.0e-9,
                               negative_eigenvalue_relative_floor: float = 1.0e-8) -> dict[str, Any]:
        """Run the reference-free Coulomb PSD/Hermitian gate on one directory."""
        return inspect_coulomb_psd_hermitian(Path(path), hermitian_relative_tolerance=hermitian_relative_tolerance,
                                             negative_eigenvalue_relative_floor=negative_eigenvalue_relative_floor)

    @server.tool(name="inspect_grid_coulomb_consistency", description="Validate the dedicated Sternheimer Coulomb v1 metric and compare optional grid and ordinary reader metrics.", annotations=annotations, structured_output=True)
    def inspect_grid_coulomb_consistency(path: str, iq: int, sqrt_coulomb_threshold: float = 0.0,
                                         hermitian_tolerance: float = 1.0e-10, metric_relative_tolerance: float = 1.0e-6) -> dict[str, Any]:
        """Read pre-response Coulomb diagnostics without changing inputs or jobs."""
        return inspect_grid_coulomb_consistency_data(Path(path), iq=iq, sqrt_coulomb_threshold=sqrt_coulomb_threshold,
                                                     hermitian_tolerance=hermitian_tolerance, metric_relative_tolerance=metric_relative_tolerance)

    @server.tool(name="inspect_sternheimer_comparison", description="Evaluate one Delta-ST response family with its dedicated Coulomb v1 metric and same-state diagnostics.", annotations=annotations, structured_output=True)
    def inspect_sternheimer_comparison(path: str, iq: int, ifreq: int, sqrt_coulomb_threshold: float = 0.0,
                                       hermitian_tolerance: float = 1.0e-10, reconstruction_tolerance: float = 1.0e-8,
                                       metric_relative_tolerance: float = 1.0e-6) -> dict[str, Any]:
        """Read numerical diagnostics without changing inputs or jobs."""
        return inspect_sternheimer_comparison_data(Path(path), iq=iq, ifreq=ifreq, sqrt_coulomb_threshold=sqrt_coulomb_threshold,
                                                   hermitian_tolerance=hermitian_tolerance, reconstruction_tolerance=reconstruction_tolerance,
                                                   metric_relative_tolerance=metric_relative_tolerance)

    return server


def main() -> None:
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
