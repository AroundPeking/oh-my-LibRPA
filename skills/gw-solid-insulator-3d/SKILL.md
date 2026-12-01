---
name: gw-solid-insulator-3d
description: "GW › 固体 › 绝缘体 › 3D. Sub-route of `oh-my-librpa` (load that entry first) for GW on an ordinary periodic 3D cell with a PBE gap > 0: SCF -> NSCF (reader-v1) -> preprocess -> LibRPA, full Coulomb, option_dielect_func = 3, replace_w_head = t, shrink by default, the optional symmetry lane. Supercells go to gw-supercell-3d, gapless cells to gw-solid-metal-3d, sheets to gw-solid-insulator-2d."
---

# GW › 固体 › 绝缘体 › 3D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

An ordinary periodic 3D cell (not a supercell) whose PBE band structure has a gap. Insulator versus metal is decided by that gap alone.

## What is fixed here

- Route `SCF -> NSCF (reader-v1) -> preprocess -> LibRPA`. PyATB only when the velocity is not native: prefer `option_velocity = native` whenever the producer wrote `H(R)`, `S(R)`, `r(R)`.
- `librpa.in`: `option_dielect_func = 3`, `replace_w_head = t`, `use_fullcoul_wc = f`, `use_2d_dielectric = f`, `vq_threshold = 0`; `n_params_anacon = 6` stays fixed while `nfreq` climbs the ladder (OML default 16).
- `KPT`: ask; default `8 8 8`. Explicit `KPT_nscf`; about 20 band-path points per segment.
- Shrink on by default: `use_shrink_abfs = t`, `exx_pca_threshold 10`, `shrink_abfs_pca_thr 1e-4`, `shrink_lu_inv_thr 1e-3`, `exx_cs_inv_thr 1e-5`, `ABFS_ORBITAL` required. ABACUS-side and LibRPA-side shrink stay synchronized; never turn shrink off only in `librpa.in` over a shrink-produced bundle.
- Symmetry lane only when asked for, or when `stru_out` is symmetry-enabled; never with SOC. `symmetry 1` in `INPUT_scf`, `-1` in `INPUT_nscf` and a band `INPUT`; `use_symmetry_exx = t`, `use_symmetry_gw = t`; no legacy symmetry sidecars.
- The helper quartet `perform.sh`, `get_diel.py`, `output_librpa.py`, `preprocess_abacus_for_librpa_band.py` moves together.

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type solid --leaf gw-solid-insulator-3d` (`$S` = the entry's directory). The preset `presets/gw-solid-insulator-3d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-solid-insulator-3d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

Entry `references/gw-branches.md` (Solid, Periodic symmetry + head/wing safeguard), `gw-route.md` (Solid branch, Periodic symmetry lane, Shrink strategy), card `gw-system-branches.yml` 302.
