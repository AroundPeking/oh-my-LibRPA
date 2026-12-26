---
name: qsgw
description: Prepare and interpret fixed-basis QSGW (insulator, finite-T metal/2D, or hybrid starting point) with oh-my-librpa. Use for full Vxc, Hartree feedback, optics velocity, dense band paths, checkpoints, and single-run G0W0+QSGW.
---

# Run fixed-basis QSGW

Read `oh-my-librpa` first, then choose the system's GW leaf for producer,
structure, basis, and k-mesh. QSGW updates eigenpairs in the initial KS basis
and requires the **full** Hermitian starting $V_{xc}$ matrix.

## Hard rules (every QSGW run)

1. **One run covers both $G_0W_0$ and QSGW.** Never submit a separate
   standalone $G_0W_0$ job for the same starting point. Set
   `qsgw_output_qp = true` (and `output_energy_qp = true`) so Iter 1 directly
   writes `G0W0@starting_point` (`GW_band_spin_*_1.dat` / `qsgw_qp.csv`).
2. **Always compute dense `band_kpath_info` bands.** Never set
   `fn_band_kpath_info = NONE_DISABLE_BAND_PATH` or connect coarse SCF grid
   k-points as a final or database band structure.
3. **Replicated SCF eigenvectors.** Always set `use_kpara_scf_eigvec = f` and
   budget per-rank RAM accordingly. Remove obsolete `qsgw_band` /
   `qsgw_system_type`.
4. **Full Hermitian $V_{xc}$.** For ABACUS `out_mat_xc`, use
   `constants_choice = internal`, `qsgw_vxc_basis = state` (complex Ry, even
   for `vxck1_nao.txt`). For FHI-aims use `constants_choice = aims`, state-basis
   ELSI CSC in Ha.
5. **DCU/HIP linear-algebra guard.** On `df_dcu` HIP/DDLA builds without ELPA,
   keep `use_gpu = t` (for `LibRI_GPU`) and set `use_gpu_replace_scalapack = f`
   (or pin `eigensolver_method = scalapack`) to prevent `ExitCode 11:0`
   SIGSEGV in `ddla::pheevd_two_stage` at `q=(0,0,0)`.
6. **Audit before launch.** Run:
   ```bash
   python3 scripts/verify_librpa_input.py --librpa-in "$CASE/librpa.in" --dimension 3d|2d
   ```

## Load the matching reference (on demand)

| Regime / Situation | Load this reference |
| --- | --- |
| Standard 3D/2D insulator QSGW: full $V_{xc}$, Hartree prefixes, optics (`current_hr`/`rotate_reference`), multi-k `effective_mixer = none` diagnostics, checkpoint restart | `references/qsgw-setup-and-diagnostics.md` |
| **Metallic / semimetallic / 2D finite-T QSGW** (`fd_matsubara`, 300 K FD occupation & $\mu$ update, mandatory Hartree feedback for 1T-$\mathrm{TiSe}_2$-type transitions, `LibRI_GPU`, square BLACS, checkpoint $\mu$ sync) | `references/qsgw-metal-finite-t.md` |
| **Hybrid starting point** (`QSGW@HSE06`, `QSGW@PBE0`): `abacus_libxc`, `out_mat_hs2`/`out_mat_xc2` Bloch band-k interpolation, reusing PBE bare Coulomb/LRI (`rpa = 0`) | `references/qsgw-hybrid-starting-point.md` |
| Tracked $U$ along a QSGW trajectory | `../crpa/SKILL.md#evaluate-u-alongside-gw` |

## Minimal starting template

```bash
S="$PWD/skills/oh-my-librpa"
bash "$S/scripts/materialize_gw_template.sh" --case-dir "$CASE" --system-type solid --leaf qsgw
```

For [OTF 2c-LRI](../abacus-librpa-abfs-orbital/SKILL.md#crystal-adaptive-2c-lri)
apply the generation option to the RI producer and check its inputs with
`--otf-input`. Hartree feedback needs a separate capability check. Confirm
the build can export the dedicated bare metric and unwrapped coefficients
in the same auxiliary space. Compare functions and ordering as well as
dimensions. The audit rejects shared GW and Hartree prefixes. Distinct
names still require checking the exported data.

Verify `qsgw_iterations.dat` (`max_delta`, pre-mixing residual, charge) and
frontier VBM/CBM stability on the first 2 iterations before scaling to full
production iterations.
