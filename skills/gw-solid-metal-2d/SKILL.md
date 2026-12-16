---
name: gw-solid-metal-2d
description: "GW › 固体 › 金属 › 2D. Sub-route of `oh-my-librpa` (load that entry first) for GW on a gapless sheet or slab (doped graphene, monolayer Ga): the strict-2D Ewald route plus the whole 3D metal contract, use_2d_dielectric = t, spacer fixed, the Gamma Schur 1/q realness diagnostic. Supercells go to gw-supercell-2d, gapped sheets to gw-solid-insulator-2d, bulk metals to gw-solid-metal-3d."
---

# GW › 固体 › 金属 › 2D

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

Periodic in two directions, vacuum in the third, PBE gap = 0. A 2D metal is the strict-2D route plus the metal contract — not a third workflow.

## What is fixed here

- Everything of `gw-solid-metal-3d` (fd smearing, matched beta, `option_dielect_func = 3` with `replace_w_head = t`, `rpa_out_vel 1`, square MPI grid, database basis, regularized replay).
- The strict-2D Ewald route of `gw-solid-insulator-2d`: `out_librpa_2d_coulomb_method ewald`, `exx_ewald_lambda .25`, full regular head/wing grid (144 points or the converged count, never an IBZ subset), plus `use_2d_dielectric = t`.
- Keep the spacer at its converged value; do not trade it for a different k mesh inside one comparison.
- "metallic static 2D Schur 1/q coefficient is not positive real": the 1/q coefficient at Gamma is real by construction; a relative imaginary part near 1e-8 under a real part of order 1e2 is numerical, and whatever imaginary part survives comes from the input chi0. Read the diagnostic it prints before changing anything.
- Doped 2D systems inherit the whole contract; neutral 2D metals need no `nelec_delta` but keep every other item.
- On `df_dcu` (HIP/DCU): apply the same `use_gpu_replace_scalapack = t`, `linear_algorithm = ddla`, `eigensolver_method = scalapack` + `MKL_NUM_THREADS=1`, `ulimit -c 0` recipe documented in `gw-solid-metal-3d/references/metal-branches.md`.

## Protocol

1. Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type 2D --leaf gw-solid-metal-2d` (`$S` = the entry's directory). The preset `presets/gw-solid-metal-2d.yml` applies exactly the keys above, each with its reason; `python -m oml_mcp.presets show gw-solid-metal-2d` prints the result.
2. Producer: the entry's `references/producer-abacus.md`, or `producer-fhi-aims.md` when FHI-aims produces the mean field. Nothing below this line differs between the two.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`, then the entry's gates 4 to 6.

## Details

`gw-solid-metal-3d/references/metal-branches.md`, entry cards `metal-gw.yml`, `metal-headwing-velocity.yml`, `gw-system-branches.yml` 304; `gw-solid-insulator-2d/references/strict-2d-protocol.md`.
