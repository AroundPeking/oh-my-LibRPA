---
name: bse
description: "BSE. Sub-route of `oh-my-librpa` (load that entry first) for excitons on top of a GW screened interaction: spectra, binding energies, envelope densities. Route A (in-ABACUS ESolver_BSE) or route B (standalone LibBSE) is decided before any input; Q = 0 only; 2D needs the Gamma-averaged Wc. The GW that feeds it is chosen from the gw-* leaves."
---

# BSE

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

Exciton spectra, binding energies or envelope densities. BSE sits on a GW screened interaction: pick the GW leaf from the tree first (`gw-solid-insulator-3d`, `gw-solid-insulator-2d`, ...) and run it to a accepted result.

## What is fixed here

- Decide route A (in-ABACUS `ESolver_BSE`) or route B (standalone `LibBSE`) before writing any input: different sidecars and a different stage 3.
- Only zero-exciton-momentum states are reachable (electron and hole share one k; there is no centre-of-mass momentum keyword). Exciton dispersion is out of scope; the Q = 0 spectrum and its spin channels (`singlet`, `triplet`, `rpa`, `ipa`) are in scope.
- The grid-based Hartree kernel supports one spin channel; validate what `OUT.bse/trans_dipole_*` actually emitted before interpreting a spin-resolved block.
- 2D: the exported `Wc` must carry the 2D Gamma-averaged head and wing — `option_dielect_func = 3`, `replace_w_head = t`, `use_2d_dielectric = t` together (4 is head-only).
- Stage 1 needs `rpa 1`, `rpa_out_vel 1`, `rpa_outdir OUT.librpa`, `out_mat_xc 1`, `exx_singularity_correction massidda`, `exx_pca_threshold 10` with the preset `ABFS_ORBITAL`, `out_unshrinked_v 1`, `shrink_abfs_pca_thr 1e-6`, `shrink_lu_inv_thr 1e-3`; copy `OUT.scf/vxc_out.dat` to `OUT.librpa/vxc_out.txt` afterwards.

## Protocol

The four stages and the stage-3/4 sidecar contract are in the entry's `references/bse-route.md`; success criteria in card `bse-stage-success-criteria.yml`; plotting in `references/bse-plotting.md` with the bundled `exciton_*` / `plot_exciton_slice.py` helpers of the entry's `scripts/`.
