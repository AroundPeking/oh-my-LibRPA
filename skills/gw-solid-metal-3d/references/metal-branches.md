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
- **One-shot dense band-structure workflow (no two-pass recomputation)**:
  - Always prepare the dense high-symmetry k-path **before** running LibRPA:
    1. Converged SCF (`calculation = scf`, `smearing_method = fd`, matched `smearing_sigma`).
    2. SCF-mesh `rpa = 1` NSCF (`OUT.librpa/`) **and** dense-path band NSCF (`calculation = nscf`, `symmetry = -1`, `init_chg = file`, `out_band = 1`, `out_wfc_lcao = 1`, `out_mat_xc = 1`, `KPT` in `Line` mode).
    3. Run `preprocess_abacus_for_librpa_band.py` to populate `band_kpath_info`, `band_out`, `KS_eigenvector_band`, and `vxc_band_out` inside `OUT.librpa/`.
    4. Run LibRPA once with `task = g0w0` (whenever `band_kpath_info` is present in `input_dir`, `task = g0w0` computes SCF-mesh $\chi_0$/$W_c$ once and automatically emits both SCF-mesh `energy_qp` and dense-path `GW_band_spin_1.dat` + `KS_band_spin_1.dat`; no deprecated `g0w0_band` alias needed).
- **Verified `df_dcu` metal production benchmarks (`master_ghj`, `fd_matsubara`, `nfreq = 45`, `ntau = 89`)**:
  - 3D bcc Na (`8x8x8`, 42 AOs, 208 ABFs, 101 band kpts): `1 node x 4 DCU`, `02:04:30`, $W_{\text{occ}}: 3.364 \to 3.012\text{ eV}$ (`89.5%`).
  - 3D fcc Cu (`8x8x8`, 44 AOs, 263 ABFs, 101 band kpts): `4 nodes x 4 DCU` (`4x4` BLACS), `04:06:41`, $\Gamma_1: -9.376 \to -9.841\text{ eV}$, $X_5: -1.332 \to -1.132\text{ eV}$.
  - 2D In (`12x12x1`, 82 AOs, 414 ABFs, 61 band kpts, `use_2d_dielectric = t`): `1 node x 4 DCU`, `02:27:01`, $W_{\text{occ}}: 7.077 \to 7.259\text{ eV}$.
  - 2D Sn / stanene (`12x12x1`, 82 AOs, 414 ABFs, 61 band kpts, no SOC): `1 node x 4 DCU`, `02:34:43`, $K$ Dirac pinned at `0.000 eV`, $M$ gap `1.553 -> 1.762 eV`.
  - 2D 1T-$\text{TiSe}_2$ (`8x8x1`, 126 AOs, `use_2d_dielectric = t`, no SOC): `4 nodes x 4 DCU`, `02:59:48`, PBE semimetal (`-0.466 eV`, inverted at $\Gamma$) $\to$ $G_0W_0$ indirect semiconductor (`+0.734 eV`).
- **Post-processing & `LibRPA-database` archiving rules for metals**:
  - High-energy virtual states (`> 15–65 eV` above $E_F$) can exhibit Pade AC poles with `n_params_anacon = -1` that shoot back into the frontier plotting window. On `origin/master_ghj` (`b4bff190`+), `LIBRPA_TFGRID_FD_MATSUBARA` applies a state-adaptive Matsubara cutoff `omega_cut = max(20.0 Ha, 10.0 * |E_KS - E_F|)` before Padé-16 continuation, eliminating fcc Cu path spikes (`|d2| > 0.03 eV` count `73 -> 29`, 7-band RMSE `0.0889 -> 0.0789 eV`).
  - When rendering database frontier SVGs (`ks_frontier.svg`, `gw_frontier.svg`), select bands by **KS energy window only** (`ks_in_window`, never `ks_in_window OR gw_in_window`), match `scripts/plot_bands.py` (`METHOD_STYLE`, `plot_bands.grid_path_kpoints` for SCF-mesh overlay dots), and visually inspect rasterized SVGs before pushing.
  - Solve $\mu_{\text{QP}}$ on smooth physical bands only (or replay `self_energy_omega.dat` with all-frequency 2-pole SK rational fit `AnalyContTwoPole`).
  - Archive metal records under `material_class: "metal"` with `key: "metal_band_width"` (include both `"fermi"` and `"band"` in `definition`). Omit `EXX_band_spin_1.dat` from `record.json` `files` unless an EXX property is also reported. When updating figures on an already-externalized record, remove stale `tier: "referenced"` and `external_url` entries so GitHub Pages serves the regenerated local SVGs.
- **2D metal $k$-mesh convergence & 3d pseudopotential lessons (2026-12)**:
  - With 300 K `fd_matsubara` + full intraband/interband Drude head/wing (no tetrahedral interpolation), 2D In `12x12x1` vs `18x18x1` agrees to **`6.1 meV`** on $\Delta_{\text{GW}}$ (`+0.3924` vs `+0.3985 eV`) and `2.8 meV` on valence bandwidth (`6.5460` vs `6.5488 eV`).
  - Avoid NLCC (`core_correction = "T"`) pseudopotentials for 3d noble/transition-metal GW benchmarks: `Cu.upf` with NLCC introduces a `0.3–0.6 eV` core-valence $V_{xc}$ vs $\Sigma_x$ offset; prefer hard non-NLCC semicore ONCV pseudopotentials (e.g. `Cu_hard19`, $r_c = 1.25\text{ Bohr}$).
  - For **finite-T metallic / 2D QSGW** (including `1T-TiSe2` SOC Hartree feedback and `df_dcu` `use_gpu = t` + `use_gpu_replace_scalapack = f`), load `skills/qsgw/references/qsgw-metal-finite-t.md`.


