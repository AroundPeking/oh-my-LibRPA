---
name: qsgw
description: Prepare and interpret fixed-basis QSGW with oh-my-librpa. Use for full Vxc, Hartree feedback, current or rotated velocity, band paths, mixing, checkpoints and iteration diagnostics. Use crpa too for interactions along a QSGW trajectory.
---

# Run fixed-basis QSGW

Read `oh-my-librpa` first. Choose the system's GW leaf for the producer,
structure, basis and mesh. The QSGW driver updates eigenpairs while representing
operators in the initial KS basis. It needs the **full** starting exchange-
correlation matrix and a decision about Hartree feedback and optical velocity.

## Prepare the reference

Start in a fresh case. For an ordinary 3D solid, from the OML checkout use

```bash
S="$PWD/skills/oh-my-librpa"
bash "$S/scripts/materialize_gw_template.sh" --case-dir "$CASE" --system-type solid --leaf qsgw
```

The preset selects `task = qsgw` and `use_kpara_scf_eigvec = f`. Budget
memory for replicated SCF eigenvectors. Customize the template before use.
For a different base, edit these keys in the appropriate producer case.
Replace keys in place. Never append conflicting definitions. Check the
reader preset, spinor storage, symmetry, mesh and shrink files from the
actual export. A G0W0 preset with option 53 cannot be carried over unchanged.
For a full-grid control disable symmetry in the producer and in EXX, GW
and RPA. For a reduced input verify the expansion data at each stage.

- Supply full Hermitian Vxc for every spin/k in the original KS order.
  The G0W0 diagonal table lacks off-diagonal elements. For ABACUS
  `out_mat_xc`, use `constants_choice = internal`, `qsgw_vxc_basis = state`
  and complex Ry values, even for `vxck1_nao.txt`. Only genuine AO matrices
  take `nao`. For FHI-aims use `constants_choice = aims`, state-basis ELSI
  CSC in Ha, e.g. `xc_matr_spin_1_kpt_000001.csc`.
- For direct bands put `band_kpath_info` (or `fn_band_kpath_info`) under
  `input_dir` with matching energies, occupations, coefficients and full
  path Vxc from the same reference. Check `prefix_vxc_scf` and
  `prefix_vxc_band`, e.g. `vxc` and `band_vxc` for staged ABACUS files.
  Without path metadata the driver runs only the SCF grid. Remove the
  obsolete task name `qsgw_band` and keyword `qsgw_system_type`.

## Choose feedback before launching

This **example overlay** assumes a 3D ABACUS reference, compressed auxiliary
basis, complete unshifted Gamma-containing mesh, native CSR operators and
dedicated Hartree files. Adapt filenames and confirm these choices first.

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

- **Hartree** defaults on. The target is
  `H_DFT − Vxc_DFT + V_H[D_in − D_DFT] + Σx + Vc`.
  The first update sees zero density difference. This is why the second
  update matters for a feedback check. Use the bare 3D q=0 metric with
  G=0 removed and both directed fitting endpoints with unwrapped lattice
  translations. Match the selected auxiliary basis. Ordinary GW full/cut
  files and folded coefficients cannot substitute. Missing inputs require
  a matched export or an explicitly chosen fixed-Hartree calculation
  (`qsgw_update_hartree = false`). The 3D feedback path rejects strict 2D.
- **Optics** with head replacement accepts 3 (head and wings) or 4 (head
  only). For 3 choose `current_hr` or `rotate_reference`. The latter rotates
  the original same-grid velocity. Fixed `reference` works only for 4.
  The parser rejects the historical preset 6. Check the current driver
  even if older examples still mention it.
- **Native operators** are required for `current_hr` or Hamiltonian export
  (export defaults on). Check `hrs1_nao.csr` and, for two collinear channels,
  `hrs2_nao.csr`, dimensionless S and r in Bohr. Current-HR needs complete
  AO/state frames and the full mesh after any supported symmetry expansion.
  Without native operators, disable export explicitly and use a compatible
  velocity prescription only if that is the intended calculation.

## Check the first two updates

From the OML root run `python3 scripts/verify_librpa_input.py --librpa-in "$CASE/librpa.in" --dimension 3d`
for this example. The generic GW case checker expects G0W0. Keep the actual
task. Resolve warnings about missing Hartree prefixes or velocity **before
launch**. Check the above inputs separately. A clean input audit cannot
establish matrix coverage. Follow the entry's resource and duplicate-job
checks. For an authorized run launch the selected LibRPA executable in the
case directory with the verified MPI/thread layout. Check rank-zero startup
for the path, velocity and effective mixer. Two updates exercise feedback
and serve as a smoke test.

| Observation | What to check |
| --- | --- |
| Mixing appears ineffective | Linear mixing requires both one SCF k point and full mesh product one. Other grids force direct updates with beta 1, even with one IBZ representative. Read the effective fraction. |
| Gap looks stationary | Inspect `qsgw_iterations.dat` for maximum eigenvalue change in eV, pre-mixing Hamiltonian residuals in Ha and charge. The stopping test uses `qsgw_convergence_tolerance_ev` (default 1e-4) and `qsgw_min_iter`. Check the residual and full spectrum independently. |
| Two spectra disagree | `qsgw_eigenvalues.dat` and `QSGW_band_spin_S_N.dat` describe static states. Update N in `qsgw_qp.csv` and `GW_band_spin_S_N.dat` probes entering state N−1. Require `solver_info = 0` even for finite QP energies. No extra GW solve is implied for the final state. |
| Missing bands | Check discovery of the path and its full Vxc, then count every expected k point, spin and completed update under `output_dir`. |

For example, compare the update-1 QP column with a matched G0W0 solve on
the initial state. Compare update-2 QP rows against their entering state 1.
Align k, spin, band indices and energy zero before taking differences.
For production set a suitable maximum, verify the convergence flag, and
vary mesh, basis, empty-state coverage and frequency resolution separately.

## Continue from a checkpoint

Keep the original data, feedback, path, basis and numerical conventions.
Save the last complete `output_dir/qsgw_checkpoint.bin`. Use a fresh output
directory and set `qsgw_restart_file` explicitly (absolute or relative to the
working directory). Set `qsgw_max_iter` above the saved index. A restart at 2
with maximum 4 can run updates 3 and 4. Check the restored boundary and
compare with a continuous run. For tracked U keep the `.crpa` companion and
read [cRPA coupling](../crpa/SKILL.md#evaluate-u-alongside-gw).

Checked against AroundPeking/LibRPA at `369a5f21`. See the
[driver checks](https://github.com/AroundPeking/LibRPA/blob/369a5f21c543fa0cc8898a8480ef7a748936a6a5/driver/inputfile.cpp#L398-L451),
[operator reader](https://github.com/AroundPeking/LibRPA/blob/369a5f21c543fa0cc8898a8480ef7a748936a6a5/driver/tasks/qsgw.cpp#L311-L326)
and [iteration guide](https://github.com/AroundPeking/LibRPA/blob/369a5f21c543fa0cc8898a8480ef7a748936a6a5/docs/user_guide/qsgw.md).
Recheck the target revision for a replay.
