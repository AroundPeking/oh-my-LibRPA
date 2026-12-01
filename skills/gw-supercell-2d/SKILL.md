---
name: gw-supercell-2d
description: "GW › 超胞 › 2D. Sub-route of `oh-my-librpa` (load that entry first) for GW on a large periodic sheet or slab with a sparse in-plane k-mesh: the strict-2D Ewald route with option_dielect_func = 3 (53 is refused with use_2d_dielectric = t), replace_w_head = t, native velocity, then the insulator or metal contract of the parent cell. Ordinary cells go to gw-solid-insulator-2d / gw-solid-metal-2d."
---

# GW › 超胞 › 2D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

A sheet, monolayer or slab — periodic in two directions, vacuum in the third — with a cell large enough that the in-plane k-mesh is sparse. First cut: supercell versus ordinary cell; then the PBE gap.

## What is fixed here

- `option_dielect_func = 3` with `replace_w_head = t`. The 53 correction of the 3D supercell leaf cannot be used here: LibRPA `master_ghj` refuses it with the strict-2D switch (`src/api/compute_g0w0.cpp`: "option_dielect_func=53 requires use_2d_dielectric=false"), and `audit_librpa_in` FAILs it for the 2D contract. If a sheet is instead run as a 3D-periodic slab with converged vacuum (`use_2d_dielectric = f`), 53 applies as in `gw-supercell-3d`; the two treatments are different routes and must not be mixed in one comparison.
- `option_velocity = native` when the producer wrote `H(R)`, `S(R)`, `r(R)`: no PyATB bundle and no full-grid rerun. Set `g0w0_fn_sr` explicitly (ABACUS writes `sr_nao.csr`, LibRPA's default points at `srs1_nao.csr`) and resolve the three names against `input_dir`.
- `nbands` = basis count, which is large here. MPI ranks must not exceed `nbands`: a 53-band cell crashed above 50 ranks, the same job passed with `nbands 100` written out.
- The strict-2D route of `gw-solid-insulator-2d` applies unchanged (`use_2d_dielectric = t`, `use_fullcoul_eps = t`, `use_fullcoul_wc = t`, `exx_ewald_dimension 2`, `librpa_2d_coulomb_head.dat` from the same producer, head/wing grid intact on the full regular grid). `audit_librpa_in` accepts 53 for the strict-2D contract.
- Then the parent cell's occupation contract: `gw-solid-insulator-2d` (gap > 0) or `gw-solid-metal-2d` (gap = 0).

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type 2D --leaf gw-supercell-2d` (`$S` = the entry's directory). The preset `presets/gw-supercell-2d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-supercell-2d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

`gw-solid-insulator-2d/references/strict-2d-protocol.md`, entry `gw-route.md`, card `gw-system-branches.yml` 302 / 304.
