---
name: crpa
description: Prepare and interpret constrained RPA with oh-my-librpa. Use for orbital analysis, standalone screening, choosing A/B spaces, orbital weights, tracking and U evaluated during G0W0 or QSGW.
---

# Compute local interactions with cRPA

Read `oh-my-librpa` first. Choose the outcome before preparing a case.

| Goal | Driver choice | Result |
| --- | --- | --- |
| Inspect orbital character | `task = crpa`, `crpa_analysis_only = true` | AO weights and PDOS |
| Screen a specified local model | `task = crpa`, analysis only off | Bare V, partially screened U and fully screened W |
| Follow U in a GW run | Keep `task = g0w0` or `qsgw`, add `crpa_enabled = true` | V and U at selected electronic states |

Use replicated eigenvectors (`use_kpara_scf_eigvec = f`) in all three
cases. Verify per-rank memory. The standalone 3D preset sets full Coulomb
for both epsilon and Wc. Applying it to a coupled case would replace the
GW task and change its Coulomb treatment.

## Start with the orbital analysis

For a new 3D ABACUS case run the following from the OML root.

```bash
S="$PWD/skills/oh-my-librpa"
bash "$S/scripts/materialize_gw_template.sh" --case-dir "$CASE" --system-type solid --leaf crpa
```

Supply the actual structure, k mesh, split wavefunction basis, energies,
occupations, coefficients and matching overlap. Check the producer preset
against the file names. The driver reads ABACUS NAO overlap CSR relative
to `input_dir`. Confirm its AO order, dimension and Fourier convention.
A different producer needs a compatible overlap export. Verify the full
mesh and spin data before reusing any symmetry-reduced GW input. For a
full-mesh control export every k point and disable the inherited EXX, GW
and RPA symmetry switches. For SOC check `use_spinor_wfc = true` and
remove the legacy `use_soc = 0` assignment.

For a Ni/O example replace or add these fields once in `librpa.in`.
Match the species order in the structure. Run this pass in a separate
output directory. It skips RI, Coulomb and optical inputs.

```ini
task = crpa
use_kpara_scf_eigvec = f
crpa_species_labels = Ni O
crpa_overlap_file = srs1_nao.csr
crpa_output_analysis = true
crpa_analysis_only = true
```

Inspect `crpa_orbital_groups.dat`, `crpa_orbital_weights.dat` and
`crpa_pdos.dat`. Match spin, k point and band indices to the absolute
KS energies. The plotted PDOS zero can be VBM or Fermi energy. Never
copy relative eV edges into an absolute Hartree window. Mulliken and
Löwdin diagnostics sum radial channels. The interaction trials use the
first radial shell. A PDOS peak alone cannot define the local projectors.

## Specify the model and run screening

Choose the correlated and ligand sites, local orbitals and excluded
transitions with the user. The residual polarization is `Pr = P0 − Pd`.
Two independent selections determine what changes.

- **B** spans the KS states used to project and jointly orthonormalize
  the parent trials with the overlap metric. In `d|dp`, keep the d columns
  of that joint metal-d and ligand-p frame. Rebuilding a d-only parent can
  change U even for identical excluded transitions. Check rank and conditioning
  for every spin and k. The eg/t2g labels use global axes.
- **A** defines the excluded transitions. In `bands` mode both endpoints
  must lie in A to contribute to Pd. For each of A and B specify either
  inclusive lower/upper pairs in **absolute Ha** or a **zero-based** band
  list shared across k and spin. Use one selector form per space.

For example, this overlay illustrates zero-based lists. The indices are
illustrative only. Verify that B spans all trials in the actual cell.
Keep the species and overlap above. Change the analysis switch in place.

```ini
crpa_analysis_only = false
crpa_correlated_species = Ni
crpa_ligand_species = O
crpa_parent_orbitals = dp
crpa_output_orbitals = d
crpa_response_mode = bands
crpa_response_bands = 20 21 22
crpa_orbital_bands = 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25
```

For energy selections replace the lists with `crpa_response_windows_ha`
and `crpa_orbital_windows_ha`. For `crpa_response_mode = orbital_weights`
keep B and remove **both** A selectors. Pd uses the product of the two
endpoint probabilities in the actual output frame. Review
`crpa_response_weights.dat` and `crpa_windows.dat` before interpreting U.

**Screening checks.** Stage RI and Coulomb inputs for a replicated full-grid
LibRI calculation. Use native minimax, all loaded bands (`n_bands_chi0 = -1`,
`n_bands_exclude_chi0 = 0`) and the space-time response. For standalone
screening set `use_fullcoul_eps = t` and `use_fullcoul_wc = t`. Match
`use_shrink_chi` to `use_shrink_abfs` and verify the shrink maps when enabled.
For 3D optical correction use `replace_w_head = t`, option 3 and the
chosen velocity inputs. A deliberate no-correction control uses
`replace_w_head = f`, `option_dielect_func = 0` without native optical
selection. Neither a head-only option nor a strict-2D GW preset supplies
the required 3D wings.

For [OTF](../abacus-librpa-abfs-orbital/SKILL.md#crystal-adaptive-2c-lri)
add `--otf-input "$CASE/INPUT_scf"` to the audit.
Run `python3 scripts/verify_librpa_input.py --librpa-in "$CASE/librpa.in" --dimension 3d`
for this example. The generic GW/RPA case validators cannot certify this
model. If using an external model, check its analysis flag and selectors
separately. Follow the entry's
resource and duplicate-job checks. Launch each authorized stage from its
case directory with the selected LibRPA executable and verified MPI layout.

## Evaluate U alongside GW

Use a working G0W0 or [QSGW](../qsgw/SKILL.md) case. Keep the GW Coulomb
settings. Supply full Coulomb for cRPA, a replicated KS frame, the same
response controls and a live P0 (`read_sigc_mat_rf = f`). Coupled U
requires minimax. Avoid `fd_matsubara` QSGW here. G0W0 optical
expansion alone leaves the KS frame incomplete on IBZ-only inputs. Add

```ini
crpa_enabled = true
crpa_model_file = crpa-model.in
crpa_interval = 2
```

Put the species, overlap, model and selectors in that file with analysis
only off. Its path is relative to the main input. Data paths use the main
`input_dir`. Main-input cRPA fields override the model. G0W0 evaluates U
once at state 0. QSGW samples entering states 0, 2, … and the final state
even off interval. Check `output_dir/crpa/state_NNNN` and its metadata.
A final response evaluation adds no self-energy update.

By default QSGW rebuilds the frame. In weighted mode only,
`crpa_track_orbitals = true` transports the previous parent after every
update. Inspect `crpa_tracking.dat` and the minimum capture. If capture
fails, review B before widening it. Keep the `.crpa` checkpoint companion.

## Report the observable

Check `crpa_tensors.dat` and `crpa_summary.dat` by atom, spin pair, orbital
labels and imaginary frequency. For a fixed spin pair report the ordered
column means in eV. Distinguish intraorbital `U_mm,mm`, direct `U_mm,nn`
and exchange `U_mn,nm` (last two over distinct columns). A fitted Slater J
would need an additional model. Keep `crpa_static.npz` with state files
`crpa_model.npz` when using NPZ. To estimate U(0) the driver continues
`U(iν) − v` to zero and restores v. Never label the first positive node U(0).
Check `crpa_continuation_summary.dat` for status, spread and residuals.
Report failed fits and test window, k and frequency convergence separately.

See the [model guide](https://github.com/AroundPeking/LibRPA/blob/369a5f21c543fa0cc8898a8480ef7a748936a6a5/docs/user_guide/crpa.md)
and [screening checks](https://github.com/AroundPeking/LibRPA/blob/369a5f21c543fa0cc8898a8480ef7a748936a6a5/src/core/crpa_task.cpp#L87-L128)
at `369a5f21`. Recheck the target revision for a replay.
