---
name: gw-supercell-3d
description: "GW › 超胞 › 3D. Sub-route of `oh-my-librpa` (load that entry first) for GW on a large periodic 3D cell with a sparse k-mesh (e.g. 64-atom Si, k 3x3x3): option_dielect_func = 53 (full-BZ analytic head/wing) with replace_w_head = t, native velocity, then the insulator or metal contract of the parent cell. Ordinary cells go to gw-solid-insulator-3d / gw-solid-metal-3d."
---

# GW › 超胞 › 3D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

A periodic 3D cell large enough that the k-mesh is sparse — "超胞"; the recorded case is the 64-atom Si k333 production series. The first cut of the GW tree is supercell versus ordinary cell; only then the PBE gap decides the occupation contract.

## What is fixed here

- `option_dielect_func = 53` with `replace_w_head = t`. User decision 2026-11-30: supercells do not run correctly with 3. 53 builds head AND wing like 3 and adds the full-BZ direct head/wing inputs (LibRPA `driver/read_data.cpp`; `need_wing = option == 3 || option == 53`; it requires `use_2d_dielectric = f` and is G0W0-only, not RPA); `audit_librpa_in` accepts it for 3D; the strict-2D route cannot use it (`gw-supercell-2d`).
- `option_velocity = native` when the producer wrote `H(R)`, `S(R)`, `r(R)`: no PyATB bundle and no full-grid rerun. Set `g0w0_fn_sr` explicitly (ABACUS writes `sr_nao.csr`, LibRPA's default points at `srs1_nao.csr`) and resolve the three names against `input_dir`.
- `nbands` = basis count, which is large here. MPI ranks must not exceed `nbands`: a 53-band cell crashed above 50 ranks, the same job passed with `nbands 100` written out.
- Everything else is the parent cell's contract: `gw-solid-insulator-3d` (gap > 0) or `gw-solid-metal-3d` (gap = 0; square BLACS grid for the thermal Wc).

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type solid --leaf gw-supercell-3d` (`$S` = the entry's directory). The preset `presets/gw-supercell-3d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-supercell-3d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

Entry `references/gw-route.md` (Solid branch), `run-protocol.md` (Velocity source), cards `gw-system-branches.yml` 302 / 303.
