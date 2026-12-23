# Hybrid-Functional Starting Point (`QSGW@HSE06`, `QSGW@PBE0`)

Loaded on demand from `skills/qsgw/SKILL.md`. Verified on `df_dcu` for 3D
altermagnets (`α-MnTe`, `MnF2`).

## Key differences from PBE-started QSGW

1. **LibXC-linked ABACUS binary required for HSE06.**
   - Standard ABACUS builds without LibXC fail immediately with
     `Unrecognized exchange-correlation functional 'HSE'`.
   - On `df_dcu`, use the LibXC-linked build
     (`/work1/ghj/ml_2d_gw_20261214/soft/bin/abacus_libxc`, linked against
     `libxc.so.9` v5.2.3) that also includes `out_mat_xc2` and `otf_2c_lri`.
   - Always set `ks_solver scalapack_gvx` (not `genelpa`) on no-ELPA builds.
2. **Full hybrid $V_{xc}$ includes EXX.**
   - In ABACUS `master_ghj`, `out_mat_xc = 1`, `out_mat_xc2 = 1 16`, and
     `out_mat_hs2 = 1 16` under `dft_functional = hse` or `pbe0` already include
     exact exchange (`Hexx`).
3. **Never run `calculation = nscf` for hybrid dense bands.**
   - ABACUS `nscf` skips EXX initialization and cannot produce hybrid bands.
   - Instead, enable `out_mat_hs2 1 16` and `out_mat_xc2 1 16` during the
     converged hybrid **SCF**, then perform exact Bloch Fourier interpolation
     from real-space `hrs1/2_nao.csr`, `sr_nao.csr`, and `Vxc_R_spin{0,1}.csr`
     to generate `band_kpath_info`, `KS_eigenvector_band`, and full `vxc_band`.
   - Cross-check the Bloch-interpolated eigenvalues and $V_{xc}$ on SCF k-points
     against ABACUS's direct SCF outputs before launching LibRPA.
4. **Reuse bare Coulomb & LRI from the matched PBE producer.**
   - Set `rpa = 0` in the hybrid SCF.
   - In downstream `QSGW@HSE06` / `QSGW@PBE0`, reuse `v1_coulomb_full/cut_iq_*`
     and `v1_Cs_data_*` exported by the matched PBE producer (same structure,
     pseudopotentials, NAOs, ABFs, and k-mesh). This prevents HSE's short-range
     `erfc` kernel from contaminating the bare Coulomb metric and guarantees an
     exact apples-to-apples comparison across PBE, HSE06, and PBE0 starting
     points.
5. **Resource & walltime budgeting for hybrid SCF.**
   - Hybrid outer-loop EXX on 3d magnetic solids (e.g. `MnF2 k669` PBE0) can
     take ~2.25 h per outer iteration on 2 nodes. Budget `4 nodes x 1 MPI x 28
     OMP`, `100G/node`, `24:00:00` walltime (6 h will `TIMEOUT`).
6. **One-shot `G0W0@HSE06` / `G0W0@PBE0` inside QSGW.**
   - Enable `qsgw_output_qp = true` in `QSGW@HSE06` and `QSGW@PBE0` so Iter 1
     automatically provides `G0W0@HSE06` and `G0W0@PBE0` without separate jobs.
