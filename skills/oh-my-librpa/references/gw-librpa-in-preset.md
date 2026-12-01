# ABACUS+LibRPA GW: default librpa.in preset for GW

Every preset entry with its conditions.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Default `librpa.in` Preset for GW

For GW requests, set:

- `task = g0w0`
- `nfreq = 16`
- `option_dielect_func = 3`
- `replace_w_head = t`
- For the tested molecular short route, override with `replace_w_head = f`
- `prefix_coul_full = v1_coulomb_full_iq_`
- `prefix_coul_cut = v1_coulomb_cut_iq_`
- `prefix_eigvecs_scf = KS_eigenvector`
- `prefix_lri_coeff = v1_Cs_data_`
- `prefix_lri_coeff_shrink = v1_Cs_shrinked_data_` when `use_shrink_abfs = t`
- `prefix_shrink_sinvS = v1_shrink_sinvS_` when `use_shrink_abfs = t`
- `fn_basis_wfc = basis_wfc_out` when `use_shrink_abfs = t`
- `fn_basis_aux = basis_aux_out` when `use_shrink_abfs = t`
- `fn_basis_aux_shrink = basis_aux_shrink_out` when `use_shrink_abfs = t`
- `fn_eigocc_scf = band_out`
- `fn_vxc_scf = vxc_out`
- `version_coul_reader = 1`
- `version_lri_reader = 1`
- `input_preset = abacus-legacy` (the fork's ABACUS reader-v1 name set; see `producer-abacus.md`)
- `eigensolver_method = elpa` (the replacement for the removed `use_elpa_sqrt_coulomb`). Do not carry `use_scalapack_gw_wc`, `use_scalapack_ecrpa` or `use_elpa_sqrt_coulomb` (removed; the master_ghj driver aborts at parse time), `g0w0_headwing_velocity` or `use_pyatb` (removed; their replacement is `option_velocity`), or `use_cholesky_gw_wc` (not read; matrix routing is automatic).
- `parallel_routing = libri`
- `vq_threshold = 0`
- `sqrt_coulomb_threshold = 0`
- `use_fullcoul_exx = t`
- `t` is the oml default (user decision 2026-10-23). Use `use_fullcoul_exx = f` only for an explicitly requested cut-Coulomb EXX definition, and compare it only with a definition-matched benchmark.
- `use_kpara_scf_eigvec = t`
- `libri_chi0_collect_max_bytes = 2147483648`
- `output_gw_sigc_mat_rf = f`
- Only set `output_gw_sigc_mat_rf = t` when the user explicitly asks to open NSCF band continuation
- `libri_chi0_threshold_C = 1e-4`
- `libri_chi0_threshold_G = 1e-5`
- `libri_exx_threshold_V = 1e-1`
- `libri_exx_threshold_C = 1e-4`
- `libri_exx_threshold_D = 1e-4`
- `libri_g0w0_threshold_C = 1e-5`
- `libri_g0w0_threshold_G = 1e-5`
- `libri_g0w0_threshold_Wc = 1e-6`
