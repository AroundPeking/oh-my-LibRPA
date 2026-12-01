---
name: qsgw
description: "QSGW (quasiparticle self-consistent GW). Sub-route of `oh-my-librpa` (load that entry first) for task = qsgw on top of the system's GW leaf: self-consistent Hamiltonian updates, the optional band-path channel, mixing for single-k supercells, checkpoints. OML sets only the task; the QSGW physics rules are LibRPA's own qsgw guide."
---

# QSGW

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

Quasiparticle self-consistent GW: the updated Hamiltonian is fed back until the eigenvalues stop changing. `task = qsgw` is the only QSGW task name. Everything before the LibRPA stage — producer, basis, symmetry, shrink, 2D, metal contract — is the system's GW leaf; this leaf changes only the LibRPA task and adds the QSGW block.

## What is fixed here

- `task = qsgw`, on top of the system's GW preset. OML's preset for this leaf (`presets/qsgw.yml`) sets exactly that one key.
- The QSGW block itself is LibRPA's: `qsgw_mixer` and `qsgw_mixing_beta` (a single-k supercell may use `linear`; other SCF meshes force `none`), the band-path channel through `fn_band_kpath_info` (only when the file exists; the driver never infers a path), the full Vxc inputs (`prefix_vxc_scf`, `prefix_vxc_band`, `qsgw_vxc_basis`), checkpoints and restart (`qsgw_checkpoint_file`, `qsgw_restart_file`), `qsgw_output_qp`. Read LibRPA `docs/user_guide/qsgw.md` at the target revision before writing any of them.
- Remove the obsolete `qsgw_system_type` key.

## Protocol

1. Load the system's GW leaf (`gw-solid-insulator-3d`, `gw-solid-metal-2d`, ...) and pass its six gates up to the LibRPA stage; materialize with that leaf's `--leaf`.
2. Set `task = qsgw` (preset `qsgw`), then write the QSGW block from the LibRPA guide.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`.

## Details

LibRPA `docs/user_guide/qsgw.md` and the QSGW parameter block of `runtime_parameters.yml`; reference inputs in LibRPA `regression_tests/testcases/qsgw_*` (five cases, FHI-aims and ABACUS producers); the FHI-aims producer specifics in the entry's `references/fhi-aims-qsgw.md`.
