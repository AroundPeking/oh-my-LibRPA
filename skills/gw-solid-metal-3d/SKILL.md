---
name: gw-solid-metal-3d
description: "GW › 固体 › 金属 › 3D. Sub-route of `oh-my-librpa` (load that entry first) for GW on an ordinary periodic 3D cell with PBE gap = 0 (bulk Na, Mg, Al, beta-Sn): fd smearing with matched sparse-IR beta, the intraband q->0 channel, rpa_out_vel 1, square BLACS grid, n_params_anacon = -1 with a regularized replay. Supercells go to gw-supercell-3d, gapped cells to gw-solid-insulator-3d, sheets to gw-solid-metal-2d."
---

# GW › 固体 › 金属 › 3D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

An ordinary periodic 3D cell whose PBE band structure has no gap. The solid chain still applies; this leaf adds only what a metal needs.

## What is fixed here

- `option_dielect_func = 3` and `replace_w_head = t` (53 on a supercell: `gw-supercell-3d` / `gw-supercell-2d`).
- `smearing_method fd` in SCF and NSCF, `smearing_sigma` from the chosen temperature (kB = 3.166811563455607e-6 Ha/K; 300 K -> 1.9000869380733278e-3 Ry), and the LibRPA sparse-IR `beta` from the same temperature (300 K -> 1052.5834160135762 Ha^-1). LibRPA enforces abs(beta * kBT - 1) <= 1e-10 and aborts otherwise.
- `rpa_out_vel 1` in the NSCF input: `replace_w_head` needs the velocity matrix ("Cannot find moment files for head/wing calculation" without it).
- Response grid with `wmax >= max(E) - min(E)` over the whole SCF grid (Hartree), `nfreq`/`ntau` equal to the grid header, and response `rpa_wmax` equal to GW `w_wmax`.
- Square MPI/BLACS grid (4, 9, 16, 25, ...): 8 factors to 2x4 and aborts at the thermal Wc stage after chi0 is already paid for.
- PP/NAO/ABFS from the LibRPA database; record the set id and payload SHA-256.
- `n_params_anacon = -1` so the driver writes all continuation data; report the band from the separate regularized replay, never from the native table.
- Acceptance: `Wing_lambda diagnostics` exactly once in the rank-0 log; both `v1_coulomb_full_iq_*` and `v1_coulomb_cut_iq_*` present; adjacent-k QP-correction steps below 0.05 eV within +/-1 eV of the Fermi level on the replayed band; frontier-bandwidth GW/PBE ratio inside 1.0-1.3; native and replayed outputs labelled separately, neither smoothed nor re-rooted.

- Leave `use_2d_dielectric = f`, and never set `out_librpa_3d_coulomb_method direct_reciprocal` (early return, cut prefix only).
- On `df_dcu` (HIP/DCU builds without ELPA): enable GPU acceleration with `use_gpu_replace_scalapack = t`, `linear_algorithm = ddla`, and `eigensolver_method = scalapack` (mandatory because `ddla::pheevd` SIGSEGVs on DCU; `resolve_linear_algebra_options` in `master_ghj` enforces this). Run with `MKL_NUM_THREADS=1`, `OMP_NUM_THREADS=7`, `ulimit -c 0`, `LIBRI_CHI0_LAYOUT=original`, `LIBRI_EXX_LAYOUT=original`, and `libri_chi0_collect_max_bytes = 2147483648`. For memory-heavy 3D d-band metals (e.g., fcc Cu), scale out while preserving a square BLACS grid (4 nodes x 4 DCU = 16 ranks, never 8). See `references/metal-branches.md` (DCU GPU production recipe).

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type solid --leaf gw-solid-metal-3d` (`$S` = the entry's directory). The preset `presets/gw-solid-metal-3d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-solid-metal-3d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

`references/metal-branches.md`, entry cards `metal-gw.yml` (failure signatures, acceptance gates) and `metal-headwing-velocity.yml` (where the intraband term enters, symmetry requirements, native velocity boundary), `gw-system-branches.yml` 303.
