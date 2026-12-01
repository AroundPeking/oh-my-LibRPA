---
name: gw-solid-insulator-2d
description: "GW › 固体 › 绝缘体 › 2D. Sub-route of `oh-my-librpa` (load that entry first) for GW on a sheet, monolayer or slab with a PBE gap > 0: the strict-2D Ewald route with option_dielect_func = 3, replace_w_head = t, use_2d_dielectric = t, full-Coulomb epsilon and Wc, Gamma-averaged Wc, head/wing on the full grid, and the direct complete-Wc repair for an indefinite Coulomb matrix. Supercells go to gw-supercell-2d, gapless sheets to gw-solid-metal-2d."
---

# GW › 固体 › 绝缘体 › 2D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

Periodic in two directions, vacuum in the third, ordinary cell, PBE gap > 0.

## What is fixed here

- `librpa.in`: `option_dielect_func = 3`, `replace_w_head = t`, `option_velocity = native`, `use_2d_dielectric = t`, `use_fullcoul_eps = t`, `use_fullcoul_wc = t`, `vq_threshold = 0`.
- ABACUS: `out_librpa_reader_version 1`, `rpa 1`, `exx_singularity_correction massidda`, `exx_ewald_dimension 2`, `out_librpa_2d_coulomb_method ewald`, `exx_ewald_lambda .25`. ABACUS writes `librpa_2d_coulomb_head.dat` from the in-plane area and the auxiliary monopole normalization — never edit, fit or copy it.
- Physics: full 2D Ewald Coulomb at every finite q; at Gamma average the complete `Wc` over the actual Gamma cell; no Spencer truncation, no projected cut Coulomb, no `vq_cut`. Response in the plane-wave representation, result in the auxiliary-basis representation.
- One inseparable producer bundle: `stru_out`, `bz_sampling_out`, Coulomb / LRI / shrink / eigenvector files, the head file, symmetry files, full regular-grid velocity data — all from the same run. Never mix a symmetry producer's files with a full-q `stru_out`.
- Head/wing data on the full regular k grid; `option_velocity = native` removes the PyATB bundle when the three CSR blocks exist.
- Auxiliary Coulomb matrix indefinite or cutoff-sensitive: `references/direct-coulomb.md`.

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type 2D --leaf gw-solid-insulator-2d` (`$S` = the entry's directory). The preset `presets/gw-solid-insulator-2d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-solid-insulator-2d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

`references/strict-2d-protocol.md`, `references/parameters-and-gates.md`, `references/libri-thresholds-and-series.md` (the five LibRI thresholds and the series rule).
