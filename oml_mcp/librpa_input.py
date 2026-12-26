"""Audit a LibRPA ``librpa.in`` before staging or submitting it.

LibRPA silently ignores keys it does not recognise. That turns two common
mistakes into wrong physics instead of an error:

* rebuilding the input from the driver parameter dump uses the dump name
  ``cs_R_threshold`` while the input key is ``cs_threshold``; the line is
  dropped and ``cs_threshold`` falls back to its 1e-6 default;
* reusing a strict-2D input for a 3D system keeps
  ``option_dielect_func = 3`` with ``use_2d_dielectric = t`` and
  ``use_fullcoul_wc = t``.

This module rejects those inputs and checks that the 3D/2D dielectric switches
agree with the route. It is intentionally conservative: it fails on a
dump-shaped file, on duplicate keys, on a missing required threshold, and on a
2D/3D switch mismatch; it does not try to whitelist every valid LibRPA key.

``option_dielect_func`` values mean:

* ``3`` - analytic head **and** wing correction. This is the strict-2D route.
  The G0W0 driver passes ``need_wing = (option_dielect_func == 3)`` into
  ``initialize_ds_headwing``, so only 3 computes the wing
  (``src/api/compute_g0w0.cpp``).
* ``4`` - analytic head correction only. It enters the same head/wing block but
  with ``need_wing`` false, so the wing is never built.

``rpa_headwing_mode`` is **not** checked here. LibRPA consumes it only in the
RPA total-energy paths (``src/api/compute_rpa.cpp``, ``driver/tasks/rpa.cpp``,
``src/core/epsilon.cpp``); the ``g0w0`` path never reads it, so it cannot change
a GW band structure and demanding it on a GW input only invites a spurious
failure.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# Names that appear in the LibRPA driver parameter dump but are not input
# keys. cs_threshold is the input key (driver.cpp prints cs_R_threshold).
DUMP_ONLY_KEYS = frozenset({"cs_R_threshold", "regulation"})
DUMP_MARKERS = (
    "begin driver parameters",
    "begin control parameters",
    "end control parameters",
)


@dataclass(frozen=True)
class Finding:
    gate_id: str
    status: str
    message: str
    repair: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "status": self.status,
            "message": self.message,
            "repair": self.repair,
        }


@dataclass(frozen=True)
class Report:
    path: str
    keys: dict[str, str]
    duplicates: tuple[str, ...]
    findings: tuple[Finding, ...]

    @property
    def ok(self) -> bool:
        return all(finding.status != "FAIL" for finding in self.findings)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "keys": dict(sorted(self.keys.items())),
            "duplicates": list(self.duplicates),
            "findings": [finding.to_dict() for finding in self.findings],
            "ok": self.ok,
        }


def parse_librpa_in(path: str | Path) -> tuple[dict[str, str], tuple[str, ...], tuple[str, ...]]:
    """Return ``(key -> value, duplicate keys, raw lines)``."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    values: dict[str, str] = {}
    duplicates: list[str] = []
    lines = text.splitlines()
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        name, separator, value = stripped.partition("=")
        if not separator:
            continue
        key = name.strip()
        token = value.split("#", 1)[0].strip()
        if key in values:
            duplicates.append(key)
            continue
        values[key] = token
    return values, tuple(dict.fromkeys(duplicates)), tuple(lines)


def _as_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    token = value.strip().lower()
    if token in {"t", "true", ".true.", "1", "on", "yes"}:
        return True
    if token in {"f", "false", ".false.", "0", "off", "no"}:
        return False
    return None


def _as_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _crpa_screening_finding(keys: dict[str, str], standalone: bool) -> Finding | None:
    # master_ghj, src/core/crpa_task.cpp, prepare_crpa_task_model.
    if "use_shrink_abfs" in keys or "use_shrink_chi" in keys:
        shrink = _as_bool(keys.get("use_shrink_abfs", "f"))
        chi = _as_bool(keys.get("use_shrink_chi", "t"))
        if shrink is None or shrink != chi:
            return Finding(
                "librpa.input.crpa", "FAIL",
                "cRPA screening requires matching use_shrink_abfs and use_shrink_chi.",
                "Match both switches to the producer and check the transforms when enabled.",
            )
    bands = _as_int(keys.get("n_bands_chi0", "-1"))
    if (
        keys.get("tfgrids_type", "minimax").lower() != "minimax"
        or bands is None or bands >= 0
        or _as_int(keys.get("n_bands_exclude_chi0", "0")) != 0
        or keys.get("chi0_method", "").lower() == "conventional"
        or (not standalone and _as_bool(keys.get("read_sigc_mat_rf")))
    ):
        return Finding(
            "librpa.input.crpa", "FAIL",
            "cRPA screening needs a live space-time response on native minimax with all loaded bands.",
            "Check the grid, band selection and response method before coupling U to GW.",
        )
    # Only standalone screening requires full Coulomb in both channels.
    if standalone and (
        _as_bool(keys.get("use_fullcoul_eps", "t")) is not True
        or _as_bool(keys.get("use_fullcoul_wc", "f")) is not True
    ):
        return Finding(
            "librpa.input.dielect", "FAIL",
            "Standalone cRPA screening requires full Coulomb for both epsilon and Wc.",
            "Set use_fullcoul_eps = t and use_fullcoul_wc = t.",
        )
    optical = _as_bool(keys.get("replace_w_head", "f"))
    option = _as_int(keys.get("option_dielect_func", "0"))
    strict_2d = _as_bool(keys.get("use_2d_dielectric"))
    if (optical, option) not in {(False, 0), (True, 3)} or (optical and strict_2d):
        return Finding(
            "librpa.input.dielect", "FAIL",
            "cRPA screening requires no correction or 3D analytic head and wings.",
            "Check replace_w_head and option_dielect_func together (f/0 or t/3 with use_2d_dielectric = f).",
        )
    return None


def _dielect_finding(dimension: str, keys: dict[str, str]) -> Finding | None:
    dielect = _as_int(keys.get("option_dielect_func"))
    fullcoul = _as_bool(keys.get("use_fullcoul_wc"))
    task = keys.get("task", "").lower()
    standalone = task == "crpa"
    coupled = _as_bool(keys.get("crpa_enabled"))
    if standalone or coupled:
        analysis = _as_bool(keys.get("crpa_analysis_only"))
        if coupled and (task not in {"g0w0", "g0w0_band", "qsgw"} or analysis):
            return Finding(
                "librpa.input.crpa", "FAIL",
                "crpa_enabled requires a GW task with screening.",
                "Choose standalone task = crpa without crpa_enabled, or enable screening alongside GW.",
            )
        if standalone and analysis:
            return None
        if standalone and "crpa_analysis_only" not in keys and keys.get("crpa_model_file", "none") != "none":
            return Finding(
                "librpa.input.dielect", "WARN",
                "Check crpa_analysis_only in the external model before deciding the screening requirements.",
                "Set the effective value explicitly in librpa.in to audit standalone screening.",
            )
        if dimension == "2d":
            return Finding(
                "librpa.input.dielect", "FAIL",
                "The OML strict-2D optical route is incompatible with cRPA screening.",
                "Review the screening model and supported driver routes before launch.",
            )
        finding = _crpa_screening_finding(keys, standalone)
        if finding or standalone:
            return finding
        # Coupled U must also satisfy the GW route's Coulomb checks.
    if dimension == "3d":
        # QSGW has a legitimate head-only prescription (LibRPA driver docs: option 4
        # uses the native velocity for the existing analytic head-only correction), and
        # LibRPA's own regression input qsgw_aims_Si_k333_headonly_libri carries it.
        if dielect == 4 and task != "qsgw":
            return Finding(
                "librpa.input.dielect",
                "FAIL",
                "option_dielect_func = 4 selects the analytic head only, and it is not a "
                "3D route value",
                "use option_dielect_func = 3 for the 3D route (53 for atoms, molecules and "
                "supercells, the full-BZ analytic head/wing); the strict-2D route also uses 3, "
                "with use_2d_dielectric = t",
            )
        if fullcoul is True:
            return Finding(
                "librpa.input.dielect",
                "FAIL",
                "use_fullcoul_wc = t on a 3D run makes Wc use the untruncated Coulomb",
                "use use_fullcoul_wc = f for the 3D route",
            )
        return None
    if dimension == "2d":
        # option_dielect_func = 3 is analytic head AND wing; = 4 is analytic head
        # ONLY. 53 is the full-BZ head/wing for atoms, molecules and 3D supercells,
        # but src/api/compute_g0w0.cpp (master_ghj) throws "option_dielect_func=53
        # requires use_2d_dielectric=false", so the strict-2D contract is 3 only.
        # The G0W0 driver passes need_wing = (option == 3 || option == 53)
        # (driver/tasks/g0w0.cpp); with 4 the wing is silently skipped while
        # every other switch still looks correct.
        # Writing 4 here downgrades the run to a head-only correction while the
        # gate reports the strict-2D contract satisfied.
        #
        # rpa_headwing_mode is deliberately not checked: it is consumed only by
        # the RPA-energy paths (src/api/compute_rpa.cpp, driver/tasks/rpa.cpp,
        # src/core/epsilon.cpp) and never by the g0w0 path, so it cannot affect
        # a GW band structure.
        problems = []
        if dielect == 53:
            problems.append(
                "option_dielect_func=53 requires use_2d_dielectric=false (LibRPA master_ghj, "
                "src/api/compute_g0w0.cpp); the strict-2D route uses 3"
            )
        elif dielect != 3:
            problems.append(
                f"option_dielect_func={keys.get('option_dielect_func')!r} expected 3 "
                "(=4 is head-only, not the strict-2D head+wing route)"
            )
        if fullcoul is not True:
            problems.append(f"use_fullcoul_wc={keys.get('use_fullcoul_wc')!r} expected t")
        if _as_bool(keys.get("use_2d_dielectric")) is not True:
            problems.append("use_2d_dielectric must be t")
        if problems:
            return Finding(
                "librpa.input.dielect",
                "FAIL",
                "librpa.in does not match the strict-2D dielectric contract: "
                + "; ".join(problems),
                "use the strict-2D input (option_dielect_func=3; 53 is 3D-only, "
                "use_fullcoul_wc=t, use_2d_dielectric=t); rpa_headwing_mode only affects RPA energies",
            )
        return None
    return Finding(
        "librpa.input.dielect",
        "FAIL",
        f"unknown dimension {dimension!r}; use 3d or 2d",
        "pass --dimension 3d/2d",
    )


def audit_librpa_in(
    path: str | Path,
    *,
    dimension: str,
    require_cs_threshold: bool = False,
    control_in: str | Path | None = None,
) -> Report:
    file_path = Path(path).expanduser().resolve()
    if not file_path.is_file():
        finding = Finding(
            "librpa.input.parse",
            "FAIL",
            f"librpa.in does not exist: {file_path}",
            "stage the original LibRPA input; do not rebuild it from the parameter dump",
        )
        return Report(str(file_path), {}, (), (finding,))
    keys, duplicates, lines = parse_librpa_in(file_path)
    findings: list[Finding] = []

    lowered = "\n".join(line.strip().lower() for line in lines)
    if any(marker in lowered for marker in DUMP_MARKERS):
        findings.append(
            Finding(
                "librpa.input.dump_shape",
                "FAIL",
                "the file contains a LibRPA driver parameter dump header",
                "use the original librpa.in; do not rebuild it from the dump",
            )
        )
    aliases = sorted(set(keys) & DUMP_ONLY_KEYS)
    if aliases:
        findings.append(
            Finding(
                "librpa.input.dump_alias",
                "FAIL",
                f"dump-only key(s) present: {aliases}; LibRPA ignores them, so the "
                "intended value silently falls back to the default",
                "replace cs_R_threshold with cs_threshold; keep the original input file",
            )
        )
    if duplicates:
        findings.append(
            Finding(
                "librpa.input.duplicates",
                "FAIL",
                f"duplicate keys: {list(duplicates)}",
                "keep one definition per key; the parser keeps the first one",
            )
        )
    if not keys:
        findings.append(
            Finding(
                "librpa.input.parse",
                "FAIL",
                "no `key = value` entries were found",
                "use a LibRPA input file, not a log or dump",
            )
        )

    task = keys.get("task", "").lower()
    needs_replicated = task in {"qsgw", "crpa"} or _as_bool(keys.get("crpa_enabled"))
    if needs_replicated and _as_bool(keys.get("use_kpara_scf_eigvec")):
        findings.append(Finding(
            "librpa.input.replicated", "FAIL",
            "QSGW and cRPA require replicated SCF eigenvectors, including coupled calculations.",
            "Set use_kpara_scf_eigvec = f and check per-rank memory.",
        ))
    if task == "qsgw":
        feedback = _as_bool(keys.get("qsgw_update_hartree", "t"))
        metric = keys.get("prefix_coul_hartree")
        coeff = keys.get("prefix_lri_coeff_hartree")
        if feedback and (
            (metric and metric in (keys.get("prefix_coul_full"), keys.get("prefix_coul_cut")))
            or (coeff and coeff in (keys.get("prefix_lri_coeff"), keys.get("prefix_lri_coeff_shrink")))
        ):
            findings.append(Finding(
                "librpa.input.hartree", "FAIL",
                "QSGW Hartree feedback reuses an ordinary GW prefix.",
                "Supply the dedicated bare metric and unwrapped Hartree coefficients in the active auxiliary basis.",
            ))
        elif feedback and not (metric and coeff):
            findings.append(Finding(
                "librpa.input.hartree", "WARN",
                "QSGW Hartree feedback defaults on and requires both dedicated prefixes before launch.",
                "Check prefix_coul_hartree and prefix_lri_coeff_hartree against the export.",
            ))
        if _as_bool(keys.get("replace_w_head")):
            option = _as_int(keys.get("option_dielect_func"))
            if option not in {3, 4}:
                findings.append(Finding(
                    "librpa.input.qsgw_optics", "FAIL",
                    "QSGW head replacement accepts option_dielect_func = 3 or 4.",
                    "Check the head and wing model and matching velocity files.",
                ))
            elif option == 3 and keys.get("qsgw_headwing_velocity") not in {"current_hr", "rotate_reference"}:
                findings.append(Finding(
                    "librpa.input.qsgw_optics", "FAIL" if "qsgw_headwing_velocity" in keys else "WARN",
                    "QSGW wings require an explicit velocity choice before launch.",
                    "Set qsgw_headwing_velocity to current_hr or rotate_reference with its matching inputs.",
                ))
        is_thermal = (
            keys.get("tfgrids_type", "").lower() == "fd_matsubara"
            or "fn_thermal_tau_grid" in keys
            or "fn_thermal_gw_grid" in keys
        )
        if is_thermal:
            routing = keys.get("parallel_routing", "").lower()
            if routing and routing != "libri":
                findings.append(Finding(
                    "librpa.input.qsgw_thermal", "FAIL",
                    f"Finite-T fd_matsubara QSGW requires parallel_routing = libri (got {routing!r}).",
                    "Set parallel_routing = libri (enable use_gpu = t for LibRI GPU contractions).",
                ))
            has_tau = bool(keys.get("fn_thermal_tau_grid"))
            has_gw = bool(keys.get("fn_thermal_gw_grid"))
            if has_tau != has_gw:
                findings.append(Finding(
                    "librpa.input.qsgw_thermal", "FAIL",
                    "Finite-T QSGW requires both fn_thermal_tau_grid and fn_thermal_gw_grid.",
                    "Specify both thermal grid files matched to the same temperature beta = 1/(kB*T).",
                ))
            if feedback is False:
                findings.append(Finding(
                    "librpa.input.qsgw_thermal", "WARN",
                    "Fixed Hartree (qsgw_update_hartree = f) on metals/semimetals can cause non-physical gap divergence.",
                    "Enable qsgw_update_hartree = t (with G=0 monopole stripping in 2D) unless fixed-Hartree is an intentional ablation.",
                ))
        if _as_bool(keys.get("qsgw_output_qp")) is False:
            findings.append(Finding(
                "librpa.input.qsgw_output_qp", "WARN",
                "qsgw_output_qp = f omits Iter-1 G0W0@starting_point output.",
                "Set qsgw_output_qp = t so one QSGW run produces both G0W0 (Iter 1) and converged QSGW.",
            ))

    if (
        _as_bool(keys.get("use_gpu_replace_scalapack")) is True
        and keys.get("linear_algorithm", "").lower() == "ddla"
        and keys.get("eigensolver_method", "").lower() != "scalapack"
    ):
        eigen = keys.get("eigensolver_method", "").lower()
        findings.append(Finding(
            "librpa.input.gpu_ddla_eigensolver",
            "FAIL" if eigen == "ddla" else "WARN",
            "use_gpu_replace_scalapack = t with linear_algorithm = ddla can SIGSEGV (ExitCode 11) in ddla::pheevd_two_stage on HIP/DCU builds without ELPA.",
            "Set use_gpu_replace_scalapack = f (keeping use_gpu = t for LibRI GPU) or pin eigensolver_method = scalapack.",
        ))

    if keys.get("fn_band_kpath_info", "").strip().upper() == "NONE_DISABLE_BAND_PATH":
        findings.append(Finding(
            "librpa.input.band_path_disabled", "WARN",
            "fn_band_kpath_info = NONE_DISABLE_BAND_PATH disables dense high-symmetry band output.",
            "Provide an explicit dense band_kpath_info for final or database band structures.",
        ))

    dielect = _dielect_finding(dimension, keys)
    if dielect is not None:
        findings.append(dielect)

    if require_cs_threshold and "cs_threshold" not in keys:
        findings.append(
            Finding(
                "librpa.input.cs_threshold",
                "FAIL",
                "cs_threshold is absent; LibRPA will silently use its 1e-6 default, "
                "which filters RI coefficients that the reference keeps",
                "write cs_threshold explicitly (the production 3D reference uses 0)",
            )
        )
    # The penalty is ``minimax_regulation``. ``regularization`` was never a key
    # this parser read - LibRPA drops unknown input silently, so a template that
    # wrote it used 0.0 while the gate reported 1e-12.
    penalty = keys.get("minimax_regulation")
    if penalty is not None:
        try:
            penalty_value = float(penalty)
        except ValueError:
            findings.append(
                Finding(
                    "librpa.input.penalty",
                    "FAIL",
                    f"minimax_regulation={penalty!r} is not a number",
                    "write the Tikhonov coefficient as a positive float (production 1e-12)",
                )
            )
        else:
            if penalty_value < 0:
                findings.append(
                    Finding(
                        "librpa.input.penalty",
                        "FAIL",
                        f"minimax_regulation={penalty_value} is negative",
                        "use a non-negative Tikhonov coefficient (production 1e-12)",
                    )
                )
            elif penalty_value != 1e-12:
                findings.append(
                    Finding(
                        "librpa.input.penalty",
                        "WARN",
                        f"minimax_regulation={penalty_value} differs from the production 1e-12",
                        "use 1e-12 unless a paired run shows that another value is needed",
                    )
                )
    nfreq = _as_int(keys.get("nfreq"))
    if nfreq is not None and not 1 <= nfreq <= 128:
        findings.append(
            Finding(
                "librpa.input.nfreq",
                "FAIL",
                f"nfreq={nfreq} is outside 1..128",
                "use a physically meaningful frequency count",
            )
        )

    if control_in is not None:
        control_path = Path(control_in).expanduser().resolve()
        if control_path.is_file():
            points = None
            for line in control_path.read_text(encoding="utf-8", errors="replace").splitlines():
                fields = line.split()
                if fields[:1] == ["frequency_points"] and len(fields) >= 2:
                    points = _as_int(fields[1])
            if points is not None and nfreq is not None and points != nfreq:
                findings.append(
                    Finding(
                        "librpa.input.frequency_pair",
                        "FAIL",
                        f"control.in frequency_points={points} but librpa.in nfreq={nfreq}",
                        "the FHI-aims Matsubara grid and the LibRPA frequency count must match",
                    )
                )

    if not findings:
        findings.append(
            Finding("librpa.input", "PASS", "librpa.in passes the input contract")
        )
    return Report(str(file_path), keys, duplicates, tuple(findings))


def check_regularization_echo(
    librpa_path: str | Path,
    log_paths: tuple[str | Path, ...],
) -> Finding | None:
    """Require the LibRPA driver dump to echo the declared regularization.

    LibRPA ignores unknown input keys. If the build does not know
    ``minimax_regulation``, the run silently uses 0 and nothing in the output
    looks wrong. The driver parameter dump is written by the build itself, so the
    declared value must appear there.
    """
    try:
        keys, _, _ = parse_librpa_in(librpa_path)
    except OSError:
        return None
    if "minimax_regulation" not in keys:
        return None
    try:
        target = float(keys["minimax_regulation"])
    except ValueError:
        return None
    pattern = re.compile(
        r"(?i)\b(minimax_regulation)\s*=\s*([0-9eE+.+-]+)"
    )
    seen: list[float] = []
    dump_seen = False
    for log in log_paths:
        try:
            text = Path(log).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "Begin driver parameters" in text:
            dump_seen = True
        for match in pattern.finditer(text):
            try:
                seen.append(float(match.group(2)))
            except ValueError:
                continue
    if seen:
        tolerance = max(1e-30, abs(target) * 1e-12)
        mismatched = [value for value in seen if abs(value - target) > tolerance]
        if mismatched:
            return Finding(
                "librpa.input.penalty_echo",
                "FAIL",
                f"the driver dump reports minimax_regulation={mismatched[0]!r} but the input declares {target!r}",
                "stage the input that matches the submitted run; do not mix librpa.in files",
            )
        return Finding(
            "librpa.input.penalty_echo",
            "PASS",
            f"the driver dump echoes minimax_regulation={target:g}",
        )
    if dump_seen:
        return Finding(
            "librpa.input.penalty_echo",
            "FAIL",
            "the driver parameter dump does not contain minimax_regulation; the build may ignore the key",
            "confirm the LibRPA build exposes minimax_regulation, or do not claim the penalty was applied",
        )
    return Finding(
        "librpa.input.penalty_echo",
        "WARN",
        "no LibRPA driver parameter dump was found to confirm the minimax_regulation",
        "keep the LibRPA rank-0 output in the run directory",
    )
