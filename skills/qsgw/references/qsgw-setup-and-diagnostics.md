# QSGW Setup, Feedback, Diagnostics, and Checkpoints

Loaded on demand from `skills/qsgw/SKILL.md`.

## Example 3D ABACUS overlay

Assumes a 3D ABACUS reference, compressed auxiliary basis, complete unshifted
Gamma-containing mesh, native CSR operators, and dedicated Hartree files.
Replace keys in place; never append conflicting definitions.

```ini
task = qsgw
parallel_routing = libri
use_kpara_scf_eigvec = f
use_shrink_abfs = t
qsgw_vxc_basis = state
qsgw_update_hartree = true
prefix_coul_hartree = v1_coulomb_hartree_
prefix_lri_coeff_hartree = v1_Cs_hartree_shrinked_data
replace_w_head = t
option_dielect_func = 3
qsgw_headwing_velocity = current_hr
qsgw_fn_sr = srs1_nao.csr
qsgw_fn_rr = rr.csr
qsgw_export_hamiltonian_for_pyatb = true
qsgw_output_qp = true
qsgw_min_iter = 2
qsgw_max_iter = 2
```

- **Hartree feedback** defaults on:
  `H_DFT - Vxc_DFT + V_H[D_in - D_DFT] + Sigma_x + Vc`.
  Iter 1 sees zero density difference, so at least 2 iterations are needed to
  verify Hartree feedback. Use the bare q=0 metric with G=0 removed and
  unwrapped lattice translations; ordinary GW full/cut files and folded
  coefficients cannot substitute. Missing Hartree files require a matched
  export or an explicit `qsgw_update_hartree = false`.
- **Optics with head replacement** accepts `option_dielect_func = 3` (head and
  wings) or `4` (head only). Option 3 requires `qsgw_headwing_velocity =
  current_hr` or `rotate_reference`; fixed `reference` works only for option 4.
  Historical option `6` is rejected by the parser.
- **Native operators** are required for `current_hr` or PyATB Hamiltonian
  export (export defaults on): `hrs1_nao.csr` (and `hrs2_nao.csr` for
  `nspin = 2`), dimensionless `srs1_nao.csr`, and `rr.csr` in Bohr.
- **Dense band paths**: place `band_kpath_info` under `input_dir` with matching
  energies, occupations, eigenvectors, and full path $V_{xc}$
  (`prefix_vxc_scf` / `prefix_vxc_band`, e.g. `vxc` / `band_vxc`).

## Iteration diagnostics (verified on α-MnTe & MnF2)

| Observation | Root cause & action |
| --- | --- |
| Mixing appears ineffective (`beta = 1.0`) | Multi-k periodic meshes force `effective_mixer = "none"` in `src/core/qsgw/task.cpp` (linear mixing only activates for single-k). High-energy virtual states may oscillate (`max_delta ~0.22–0.26 eV`) and trigger `reached qsgw_max_iter without convergence` even when frontier VBM/CBM and band gap are converged to `< 1–12 meV` (`GW@QSGW` vs `QSGW`). Always check frontier band stability and `GW@QSGW` gap alongside global `max_delta`. |
| `G0W0@PBE` bands show severe kinks/spikes while `QSGW` is smooth | Expected in 3d magnetic systems with strong p-d/s-d over-hybridization (e.g. MnF2 `2.47 eV` G0W0 spikes, α-MnTe `0.90 eV` kinks): diagonal G0W0 cannot rotate eigenstates, whereas off-diagonal QSGW re-diagonalization restores smooth dispersion. |
| Two spectra disagree | `qsgw_eigenvalues.dat` / `QSGW_band_spin_S_N.dat` are static QSGW eigenvalues; `qsgw_qp.csv` / `GW_band_spin_S_N.dat` at step `N` are one-shot `GW` on entering state `N-1` (so `N=1` is `G0W0@starting_point`). Require `solver_info = 0`. |
| Missing bands | Verify `band_kpath_info` discovery and full path $V_{xc}$ files, then count every expected k-point, spin, and completed update under `output_dir`. |

## Checkpoint restart

1. Preserve original data, feedback, path, basis, and numerical conventions.
2. Save the last completed `output_dir/qsgw_checkpoint.bin`.
3. Use a fresh `output_dir`, set `qsgw_restart_file` explicitly, and set
   `qsgw_max_iter` above the restored iteration index.
4. Confirm rank-0 prints `QSGW restored completed iteration N from ...`.
5. For finite-T restarts, see `qsgw-metal-finite-t.md` (requires the
   `fermi_dirac_reference.chemical_potential_ha` sync fix).
