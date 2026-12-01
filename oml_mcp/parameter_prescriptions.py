"""Route and system-family parameter prescriptions.

Only the loader is kept (``load_prescription``, ``list_system_families``): the
``apply`` / ``tune`` / ``propose`` half belonged to the retired evolution loop
(2026-12-01) and now lives in the git history.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

PRESCRIPTION_SCHEMA = "oml.parameter-prescription.v1"
PACKAGED_PRESCRIPTION_ROOT = Path(__file__).with_name("parameter_prescriptions")

# Parameter names a prescription may set per route (ROUTE_MUTATION_AXES of the
# retired evolution module, copied verbatim). The packaged JSON files hold the values.
ROUTE_RULE_AXES: dict[str, frozenset[str]] = {
    "periodic_3d_gw": frozenset(
        {"nfreq", "nbands", "screening_kgrid", "scf_kgrid", "nscf_kgrid", "nao_family", "abfs_family",
         "shrink_threshold", "exx_cs_inv_thr", "basis_family", "scf_thr", "scf_nmax"}
    ),
    "strict_2d_gw": frozenset(
        {"nfreq", "nbands", "in_plane_kgrid", "scf_kgrid", "nscf_kgrid", "vacuum", "ewald_precision"}
    ),
    "molecular_delta_st_rpa": frozenset({"box_size", "nfreq", "grid_cutoff", "pca_threshold", "occupied_basis"}),
    "solid_delta_st_rpa": frozenset({"grid_cutoff", "nfreq", "pca_threshold", "coulomb_metric", "kq_sampling"}),
    "strict_2d_sos_rpa": frozenset({"in_plane_kgrid", "scf_kgrid", "nscf_kgrid", "vacuum"}),
}


PACKAGED_PRESCRIPTION_ROOT = Path(__file__).with_name("parameter_prescriptions")


# System families are the lightweight, physics-level classification used for
# per-system INPUT PARAMETER selection. They are deliberately separate from the
# heavy material-class identity registry (which freezes PP/NAO hashes and a
# numerical reference): choosing parameters needs the physics of the system,
# not the frozen identity of one benchmark case.
#
# A prescription may therefore be keyed by a registered material class OR by a
# system family; material classes stay valid so existing identities keep working.
SYSTEM_FAMILIES: dict[str, str] = {
    "bulk_bn_gw": "Light-element wide-gap 3D insulator (hexagonal BN); no magnetic order.",
    "bulk_bn_soc_gw": "Light-element wide-gap 3D insulator with spin-orbit coupling (BN SOC variants).",
    "transition_metal_oxide_gw": "Correlated 3d transition-metal oxide (MnO2, NiO), spin-polarised.",
    "simple_semiconductor_gw": "Conventional sp semiconductor (Si, GaAs), no magnetic order.",
    "wide_gap_oxide_gw": "Closed-shell ionic wide-gap oxide (MgO).",
    "soc_semiconductor_gw": "Zinc-blende semiconductor with spin-orbit coupling (GaAs).",
    "isolated_molecule_rpa": "Isolated molecule in a box (H2O, H2, Li atom), molecular RPA/G0W0.",
}


class ParameterPrescriptionError(ValueError):
    """Raised when a parameter prescription is malformed or cannot be applied."""


@dataclass(frozen=True)
class ParameterRule:
    """A single tunable input parameter and how to pick a value for a system."""

    name: str
    default: Any
    allowed_range: tuple[Any, ...]
    target: Any
    per_system_override_rule: str
    rationale: str
    gate_id: str | None = None
    confidence: str = "established"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "default": self.default,
            "allowed_range": list(self.allowed_range),
            "target": self.target,
            "per_system_override_rule": self.per_system_override_rule,
            "rationale": self.rationale,
            "gate_id": self.gate_id,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class ParameterPrescription:
    route_id: str
    material_class: str
    description: str
    parameters: dict[str, ParameterRule]
    extends: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": PRESCRIPTION_SCHEMA,
            "route_id": self.route_id,
            "material_class": self.material_class,
            "description": self.description,
            "extends": self.extends,
            "parameters": {name: rule.to_dict() for name, rule in self.parameters.items()},
        }


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ParameterPrescriptionError(f"cannot read prescription {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ParameterPrescriptionError(f"prescription root must be an object: {path}")
    return value


def _validate_parameter_rule(name: str, raw: Any) -> ParameterRule:
    if not isinstance(raw, dict):
        raise ParameterPrescriptionError(f"prescription parameter {name} must be an object")
    rule = raw.get("per_system_override_rule")
    if not isinstance(rule, str) or not rule:
        raise ParameterPrescriptionError(f"prescription parameter {name} lacks an override rule")
    rationale = raw.get("rationale")
    if not isinstance(rationale, str) or not rationale:
        raise ParameterPrescriptionError(f"prescription parameter {name} lacks a rationale")
    allowed_range = raw.get("allowed_range")
    if not isinstance(allowed_range, list) or not allowed_range:
        raise ParameterPrescriptionError(
            f"prescription parameter {name} must declare a non-empty allowed_range"
        )
    return ParameterRule(
        name=name,
        default=raw.get("default"),
        allowed_range=tuple(allowed_range),
        target=raw.get("target"),
        per_system_override_rule=rule,
        rationale=rationale,
        gate_id=raw.get("gate_id"),
        confidence=raw.get("confidence", "established"),
    )



def _validate_prescription(value: dict[str, Any]) -> None:
    if value.get("schema") != PRESCRIPTION_SCHEMA:
        raise ParameterPrescriptionError(
            f"prescription schema must be {PRESCRIPTION_SCHEMA}"
        )
    route_id = value.get("route_id")
    if not isinstance(route_id, str) or not route_id:
        raise ParameterPrescriptionError("prescription route_id must be a non-empty string")
    if route_id not in ROUTE_RULE_AXES:
        raise ParameterPrescriptionError(
            f"route has no prescription: {route_id}"
        )
    material_class = value.get("material_class")
    if not isinstance(material_class, str) or not material_class:
        raise ParameterPrescriptionError(
            "prescription material_class must be a non-empty string"
        )
    if material_class != "default" and material_class not in SYSTEM_FAMILIES:
        raise ParameterPrescriptionError(
            f"prescription material_class is not a registered system family: "
            f"{material_class}"
        )
    parameters = value.get("parameters")
    if not isinstance(parameters, dict) or not parameters:
        raise ParameterPrescriptionError("prescription parameters must be a non-empty object")
    for name, raw in parameters.items():
        rule = _validate_parameter_rule(name, raw)
        if rule.name not in ROUTE_RULE_AXES[route_id]:
            raise ParameterPrescriptionError(
                f"prescription parameter {name} is not a prescribed parameter of {route_id}"
            )



def _prescription_path(route_id: str, material_class: str) -> Path:
    return PACKAGED_PRESCRIPTION_ROOT / f"{route_id}__{material_class}.json"


def _find_entries(route_id: str, material_class: str) -> list[dict[str, Any]]:
    """Return the prescription chain for (route_id, material_class) in resolution order.

    The chain walks from the most specific entry (material-class override) up to
    the route's 'default' entry, following the 'extends' pointer so a material
    entry can extend the route baseline. Returns entries most-specific-first.
    """
    if route_id not in ROUTE_RULE_AXES:
        raise ParameterPrescriptionError(
            f"route has no prescription: {route_id}"
        )
    if material_class != "default" and material_class not in SYSTEM_FAMILIES:
        raise ParameterPrescriptionError(
            f"no prescription for route {route_id}, material_class {material_class}"
        )
    chain: list[dict[str, Any]] = []
    seen: set[str] = set()
    current_class = material_class
    while current_class is not None:
        path = _prescription_path(route_id, current_class)
        if not path.is_file():
            if current_class == "default":
                raise ParameterPrescriptionError(
                    f"no prescription for route {route_id}, material_class {material_class}"
                )
            # One 3D default: a registered material class without its own file
            # resolves to the route default instead of a second value set.
            current_class = "default"
            continue
        entry = _load_json(path)
        _validate_prescription(entry)
        if entry["route_id"] != route_id:
            raise ParameterPrescriptionError(
                f"prescription {path} is for route {entry['route_id']}, not {route_id}"
            )
        chain.append(entry)
        extends = entry.get("extends")
        if extends is None:
            break
        if extends in seen:
            raise ParameterPrescriptionError(
                f"prescription extends cycle detected at {current_class}"
            )
        seen.add(current_class)
        current_class = extends
    return chain


def load_prescription(route_id: str, material_class: str = "default") -> ParameterPrescription:
    """Load and merge the prescription chain for a (route_id, material_class) pair.

    The most specific entry wins; parameters not overridden by a material entry
    fall back to the 'default' entry for that route.
    """
    chain = _find_entries(route_id, material_class)
    merged: dict[str, ParameterRule] = {}
    # chain is most-specific-first, so iterate reversed so base entries load first.
    for entry in reversed(chain):
        for name, raw in entry["parameters"].items():
            merged[name] = _validate_parameter_rule(name, raw)
    description = chain[0].get("description", "")
    return ParameterPrescription(
        route_id=route_id,
        material_class=material_class,
        description=description,
        parameters=merged,
        extends=chain[0].get("extends"),
    )

def list_system_families() -> tuple[str, ...]:
    """Return every registered system family used for parameter selection."""
    return tuple(SYSTEM_FAMILIES)
