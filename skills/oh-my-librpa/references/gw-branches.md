# ABACUS+LibRPA GW: branches

The NBANDS worked example, the spin/SOC alignment table, the molecule and solid branches, the periodic symmetry safeguard, and the shrink strategy.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## NBANDS Counting Rule

Use the `.orb` filenames to determine basis count:

- degeneracy by angular momentum: `s=1`, `p=3`, `d=5`, `f=7`, ...
- multiply each channel by its radial multiplicity in the filename
- sum over all atoms in the primitive cell
- if SOC is enabled, multiply the final total by `2`
- set the result as `nbands` in both `INPUT_scf` and `INPUT_nscf`
- verify the result against ABACUS `NBASE`

Example:

- `Ni_gga_10au_100Ry_6s3p3d2f.orb` -> `6*1 + 3*3 + 3*5 + 2*7 = 44` per Ni
- `3 Ni` atoms -> `3 * 44 = 132`
- for the full NiI2 primitive cell the total is `264` without SOC
- with SOC -> `264 * 2 = 528`
- therefore set `nbands = 528` for the SOC NiI2 case

## Spin and SOC Branches

Use the following alignment for spin-sensitive GW workflows:

- Collinear spin, no SOC:
  - `INPUT`: `nspin = 2`, `lspinorb = 0`
  - `get_diel.py`: set matching `nspin` and `use_soc = False`
  - `preprocess_abacus_for_librpa_band.py`: set `use_soc = False`
  - `librpa.in`: set `use_soc = 0`

- Noncollinear with SOC:
  - `INPUT`: `nspin = 4`, `lspinorb = 1`
  - `get_diel.py`: set matching `nspin` and `use_soc = True`
  - `preprocess_abacus_for_librpa_band.py`: set `use_soc = True`
  - `librpa.in`: set `use_soc = 1`

## System-Type Branches for GW

### Molecule

- Set `KPT` to `1 1 1`
- Treat `gamma_only` as route-aware rather than a universal hard rule
- Use official ABACUS input names from the ABACUS input reference
- Do not run `pyatb`, `NSCF`, or `preprocess_abacus_for_librpa_band.py`; the short molecular GW route is `SCF -> LibRPA`.
- Set `option_dielect_func = 53` and `replace_w_head = t` (user decision 2026-11-30: atoms, molecules and 3D supercells do not run correctly with 3; 53 is the full-BZ analytic head/wing, every recorded 53 run used `replace_w_head = t`)
- Set `use_symmetry_exx = f` and `use_symmetry_gw = f` in `librpa.in`; reject old OML symmetry spellings and do not require sidecar files such as `irreducible_sector.txt`, `symrot_R.txt`, `symrot_k.txt`, or `symrot_abf_k.txt`.
- Keep `output_gw_sigc_mat_rf = f`
- For the tested smoke path `molecule + GW + no NSCF + no pyatb + no shrink`, materialize the dedicated route with `oh-my-librpa/scripts/materialize_gw_template.sh --case-dir <case_dir> --system-type molecule --needs-nscf false --needs-pyatb false --use-shrink-abfs false`
- Keep `out_mat_xc 1`, `out_librpa_reader_version 1`, `exx_singularity_correction = massidda`, `exx_pca_threshold 1e-6`, and `exx_cs_inv_thr 1e-5`
- Keep LibRPA reader-v1 prefixes and selectors: `prefix_coul_full = v1_coulomb_full_iq_`, `prefix_coul_cut = v1_coulomb_cut_iq_`, `prefix_eigvecs_scf = KS_eigenvector`, `prefix_lri_coeff = v1_Cs_data_`, `fn_eigocc_scf = band_out`, `fn_vxc_scf = vxc_out`, `version_coul_reader = 1`, and `version_lri_reader = 1`
- Set `exx_ccp_rmesh_times` equal to `rpa_ccp_rmesh_times` for molecular GW; using a smaller EXX mesh can leave the Coulomb/EXX matrix coverage inconsistent for LibRPA.
- Do not enable `out_chg`, `out_mat_r`, or `out_mat_hs2` for that short route
- Copy `OUT.ABACUS/vxc_out.dat` into the working directory as `vxc_out` before LibRPA
- Stop before LibRPA unless `v1_coulomb_full_iq_*`, `v1_coulomb_cut_iq_*`, `v1_Cs_data_*`, and `KS_eigenvector_*.dat` exist

### Solid

- Ask the user how many k-points to use in `KPT`; default to `8 8 8`
- Only enable `output_gw_sigc_mat_rf = t` when the user explicitly asks to open NSCF band continuation; for a materialized case, pass `--enable-nscf-band-continuation true`
- `KPT_nscf` must be provided by the user
- Materialize `env.sh` from a host profile before batch submission so `python3_exec`, `abacus_work`, `librpa_work`, and the MPI launcher are explicit
- If launcher or python behavior is uncertain on compute nodes, materialize and run a batch-node probe before the real job
- Prefer the updated `get_diel.py` and `preprocess_abacus_for_librpa_band.py` copies that match the merged ABACUS branch; do not fall back to stale helpers that assume only legacy `EFERMI` parsing or one fixed wavefunction filename pattern
- Do not mix up `get_diel.py` and `output_librpa.py`: keep parser/fallback fixes in `get_diel.py`, but do not turn its `__main__` into an IBZ-only exporter for the current `head/wing` route
- After SCF, run `pyatb` to generate the `pyatb_librpa_df` directory
- Then run NSCF
- Then run `preprocess_abacus_for_librpa_band.py`
- Then run `LibRPA`

### Periodic symmetry + head/wing safeguard

- When `replace_w_head = t`, do not generate `pyatb_librpa_df` from IBZ k-points or star weights from legacy symmetry sidecars
- For this lane, `pyatb_librpa_df` must stay on the full regular k-grid
- Current LibRPA maps `pyatb_librpa_df/k_path_info` onto its active k-list; keep `pyatb_librpa_df` internally consistent and do not rewrite it into an IBZ/star-weighted payload by default
- Keep root `stru_out`, `band_out`, `k_path_info`, `velocity_matrix`, and `KS_eigenvector_*.dat` consistent with the same ABACUS run; current LibRPA rebuilds symmetry rotations from `stru_out`
- Never overwrite those root files with the full-BZ `pyatb_librpa_df/*` copies unless the user explicitly asks for a root-level replacement and understands the symmetry mismatch risk
- Enforce the producer-local symmetry contract: `stru_out`, IBZ eigenvectors,
  Coulomb/LRI/shrink files, symmetry sidecars, and PyATB must all come from the
  same producer.  The PyATB validation record must name that exact producer.
- Check the symmetry-operation rows in `stru_out`; reject a symmetry case whose
  `stru_out` was replaced by a full-q file without those rows.
- For an older ABACUS writer, a unit-corrected `stru_out` is acceptable only
  when it is derived from the same producer and accompanied by an immutable
  receipt containing original/corrected SHA256 values and a passed validation.
  A file copied from another producer is never an acceptable correction.
- Before accepting symmetry for a new material or PP/NAO/ABFS chain, compare
  one matched symmetry calculation against a full-q control using identical
  raw/compressed auxiliary dimensions, band source, LibRPA binary, frequency
  grid, continuation, and all non-symmetry settings.  Compare occupied bands
  plus the first PBE-indexed conduction branch over the full path.  Ignore
  unstable high-unoccupied Padé roots for this gate, but report them separately.
- A successful solver or agreement in another material is not a symmetry
  validation for the current producer chain.

## Default Shrink Strategy

Use shrink by default for the generic periodic GW lane.

Do not force shrink onto the tested short molecular GW smoke route; that route uses `use_shrink_abfs = f` with `exx_pca_threshold 1e-6`.

The following settings apply to prebuilt ABFs. For
[OTF generation](../../abacus-librpa-abfs-orbital/SKILL.md#crystal-adaptive-2c-lri)
omit `ABFS_ORBITAL` and select shrink separately.

- `use_shrink_abfs = t`
- `rpa 1`
- `exx_pca_threshold 10`
- `shrink_abfs_pca_thr 1e-4`
- `shrink_lu_inv_thr 1e-3`
- `exx_cs_inv_thr 1e-5`

Interpretation:

- `shrink_abfs_pca_thr` controls the size of the compressed auxiliary basis; default to `1e-4`.
- `shrink_lu_inv_thr` is used to control inversion-error handling for the output `sinvS`; default to `1e-3`.
- `exx_pca_threshold = 10` means the large-basis path expects external input when shrink is enabled.
- For prebuilt ABFs the user specifies `ABFS_ORBITAL` in `STRU`.
- If the user asks how to obtain or generate those files, load `skills/abacus-librpa-abfs-orbital/`.
- If the user provides `.abfs` files, use those filenames directly in `ABFS_ORBITAL` entries.
- Server examples include names such as `Ga_str_4s4p3d2f2g_1e-4.abfs` and `As_str_4s4p3d2f2g_1e-4.abfs`.
