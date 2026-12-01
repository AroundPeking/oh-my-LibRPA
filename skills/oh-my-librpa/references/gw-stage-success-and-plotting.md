# ABACUS+LibRPA GW: stage success criteria and plotting

The success, still-running and failed criteria of every stage, and the periodic GW plotting helper.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Stage Success Criteria

Use these generic checks for a full ABACUS + LibRPA GW chain.

Only `LibRPA` needs an explicit status judgment in the normal workflow. `pyatb` and `preprocess` are usually short and only need completion checks.

### SCF success

- `OUT.ABACUS/running_scf.log` exists
- `running_scf.log` contains both `Finish Time` and `Total Time`
- `OUT.ABACUS/ABACUS-CHARGE-DENSITY.restart` exists and is non-empty

### pyatb success

- `pyatb_librpa_df/` exists
- `pyatb_librpa_df/band_out` exists
- `pyatb_librpa_df/velocity_matrix` exists
- at least one `pyatb_librpa_df/KS_eigenvector_*.dat` file exists

### NSCF success

- `OUT.ABACUS/running_nscf.log` exists
- `running_nscf.log` contains both `Finish Time` and `Total Time`
- either `OUT.ABACUS/eig.txt` or `OUT.ABACUS/eig_occ.txt` exists and is non-empty

### preprocess success

- `band_kpath_info` exists in the working directory
- at least one `band_KS_*` file exists
- at least one `band_vxc*` file exists

### LibRPA success

- a rank-0 LibRPA output file exists, for example `librpa_para_nprocs_*_myid_0.out` or `LibRPA*.out`
- either the periodic GW outputs include at least one `GW_band_spin_*.dat` file and the rank-0 output contains `Timer stop:  total.` or `libRPA finished successfully`
- or the molecular GW reader-v1 outputs `band_out`, `vxc_out`, `v1_Cs_data_*`, `v1_coulomb_full_iq_*`, and `v1_coulomb_cut_iq_*` exist and the rank-0 output contains `libRPA finished successfully`

### LibRPA still running

- a rank-0 LibRPA output file exists, for example `librpa_para_nprocs_*_myid_0.out` or `LibRPA*.out`
- the rank-0 output does not yet contain `Timer stop:  total.` or `libRPA finished successfully`
- the rank-0 output file is still growing

### LibRPA failed

- there is no final `Timer stop:  total.` or `libRPA finished successfully` marker
- and the rank-0 output file is no longer growing, or the output file is missing

## Periodic GW Plotting

For periodic GW post-processing, prefer the bundled `plot_gw_band_paper.py` helper.

- Inputs: `GW_band_spin_*`, `band_out`, `band_kpath_info`, `KPT_nscf`
- Outputs: a paper-style PNG, a PDF, and a text summary
- Shift energies by the GW VBM
- Restrict CBM search to the first few conduction bands near the gap to avoid high-energy spurious roots contaminating the reported gap and the main figure
