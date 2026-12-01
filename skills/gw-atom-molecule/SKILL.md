---
name: gw-atom-molecule
description: "GW › 原子 / 分子. Sub-route of `oh-my-librpa` (load that entry first) for GW on an isolated atom or molecule in a vacuum box: KPT 1 1 1, the short SCF -> LibRPA route (no NSCF, no PyATB, no preprocess), option_dielect_func = 53 with replace_w_head = t, no symmetry flags. Not for periodic cells (the supercell and solid leaves) and not for RPA (rpa-delta-st-*)."
---

# GW › 原子 / 分子

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

No periodicity in any direction: an atom or a molecule in a vacuum box. For the checks this is `system_type = molecule` (`atom|molecule` in `validate_case`). Atoms and molecules share this leaf; they split only in Delta-Sternheimer RPA (`rpa-delta-st-atom`, `rpa-delta-st-molecule`).

## What is fixed here

- `KPT 1 1 1`; `gamma_only` is route-aware, not a rule.
- Route is `SCF -> LibRPA`. No `pyatb`, no NSCF, no `preprocess_abacus_for_librpa_band.py`.
- `librpa.in`: `option_dielect_func = 53` and `replace_w_head = t`. User decision 2026-11-30: atoms, molecules and supercells do not run correctly with 3; `check_consistency.sh` FAILs anything else on this route. Also `use_symmetry_exx = f`, `use_symmetry_gw = f`, `use_shrink_abfs = f`, `output_gw_sigc_mat_rf = f`.
- `exx_ccp_rmesh_times` equals `rpa_ccp_rmesh_times`; do not enable `out_chg`, `out_mat_r`, `out_mat_hs2`.
- After SCF copy `OUT.ABACUS/vxc_out.dat` to `./vxc_out`; stop before LibRPA unless `v1_coulomb_full_iq_*`, `v1_coulomb_cut_iq_*`, `v1_Cs_data_*` and `KS_eigenvector_*.dat` exist.

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type molecule --leaf gw-atom-molecule` (`$S` = the entry's directory). The preset `presets/gw-atom-molecule.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-atom-molecule` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

Entry `references/gw-branches.md` (Molecule), card `molecular-gw-short-route.yml`, `gw-route.md` (Molecule branch).
