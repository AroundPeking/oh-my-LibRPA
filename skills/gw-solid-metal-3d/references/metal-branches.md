# GW on metals: the 3D contract and what 2D adds

Moved verbatim from `oh-my-librpa/references/run-protocol.md` (Metals) on 2026-12-01. The enumerated failure signatures and acceptance gates are the entry's cards `metal-gw.yml` and `metal-headwing-velocity.yml`; the per-branch contract is `gw-system-branches.yml` (`gw-metal-solid-branch-303`, `gw-metal-2d-branch-304`). Supercells of either dimension add `option_dielect_func = 53` (`gw-supercell-3d`, `gw-supercell-2d`).

## Metals

A metal is not a separate lane. It is a modifier on the solid branch:
`gw-solid-branch-302` still governs the SCF -> NSCF -> LibRPA chain, and
`gw-metal-solid-branch-303` (3D) or `gw-metal-2d-branch-304` (2D) adds only what
differs — fractional occupations carried end to end, `option_dielect_func = 3`
with `replace_w_head = t`, the velocity matrix that head/wing needs, the
square-BLACS rank constraint, the sparse-IR grid sizing rules, and the
regularized replay that separates a reportable band from the native table.
Both metal cards deploy the existing 2D strict-Ewald and 3D full-Coulomb
treatment rather than replacing them; a 2D metal is the 2D route plus the metal
contract, not a third workflow.

Read `rules/cards/metal-gw.yml` for the enumerated failure signatures
(`metal-gw-failures-401`) and the acceptance gates
(`metal-gw-acceptance-402`) before interpreting any metal band. Read
`rules/cards/metal-headwing-velocity.yml` for where the intraband term enters in
each of the four dimensionality/occupation cases (`metal-headwing-spaces-502`),
what the metal-specific symmetry requirements are (`metal-symmetry-requirements-503`),
and when LibRPA can compute the head/wing velocity itself instead of reading an
external file (`native-velocity-boundary-501`).

## DCU GPU Production Recipe (`df_dcu`, `master_ghj`)

Verified on bcc Na (`8x8x8`, QZTP 42 AOs, `n_abf = 208`, `nfreq = 45`, `ntau = 89`,
1 node x 4 DCU, `02:04:30`, $W_{\text{occ}}$ narrowed from `3.364 eV` PBE to
`3.012 eV` $G_0W_0$ = `89.5%`):

- **Required `librpa.in` linear-algebra keys**:
  ```ini
  use_gpu_replace_scalapack = t
  linear_algorithm = ddla
  eigensolver_method = scalapack
  libri_chi0_collect_max_bytes = 2147483648
  ```
  Do **not** switch `use_gpu_replace_scalapack = f` just to avoid `ddla::pheevd`
  crashes on HIP/DCU builds without ELPA; keep DDLA GPU acceleration enabled and
  pin `eigensolver_method = scalapack` (enforced automatically by
  `resolve_linear_algebra_options` in `master_ghj`).
- **Slurm & threading hygiene (`df_dcu` `normal` partition, 4 DCU / 30 eff CPUs / ~123 GiB RAM per node)**:
  - `export OMP_NUM_THREADS=7`, `export MKL_NUM_THREADS=1` (prevents MKL thread
    oversubscription inside OpenMP regions), `ulimit -c 0` (prevents 40+ GB core dumps).
  - `export LIBRI_CHI0_LAYOUT=original LIBRI_EXX_LAYOUT=original`.
  - **Square BLACS grid when scaling out for memory**: 3D d-band metals (e.g., fcc Cu,
    411 non-zero `Cs` R-pairs, `n_abf = 263`) exceed 100 GiB on 1 node during
    `Thermal Wc q->R` / `Build real-space correlation self-energy`. Scale to
    **4 nodes x 4 DCU = 16 MPI ranks** (`4x4` square grid, 400 GiB total host RAM),
    never 2 nodes x 4 DCU = 8 ranks (`2x4` aborts at thermal `Wc`).
- **Post-processing & database archiving**:
  - High-energy virtual states (`> 65 eV` above $E_F$) can show Pade AC outliers
    with `n_params_anacon = -1`; solve $\mu_{\text{QP}}$ on smooth physical bands
    only (or replay `self_energy_omega.dat` with all-frequency 2-pole SK rational
    fit `AnalyContTwoPole`).
  - Archive metal records under `material_class: "metal"` reporting `metal_band_width`
    (path span of Fermi-crossing bands) and per-method database-style frontier SVGs
    (`ks_frontier.svg`, `gw_frontier.svg`) referenced to the PBE Fermi level.


