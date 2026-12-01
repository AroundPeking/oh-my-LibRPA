# After the output files: checks and LibRPA, the same for every leaf

Whatever produced the mean field (ABACUS or FHI-aims), the route leaves differ only in the keys listed under "What is fixed here". From the reader-v1 files onward this page applies to all of them.

## Static checks (entry gate 4)

`bash "$S/scripts/check_consistency.sh" <case_dir> --mode gw|rpa --system-type molecule|solid|2D`, then `validate_case` from `oml_mcp.validators` (spellings `atom|molecule|solid|2d`), or the `validate_case` MCP tool where the OML MCP is registered. Zero FAIL before any `sbatch`. The full list with the reasons: `gw-required-checks.md`.

## `librpa.in`


Materialize from the route template. The preset and reader-v1 selectors are in `gw-librpa-in-preset.md`; the entries most often got wrong: `task = g0w0`, `nfreq = 16`, `option_dielect_func = 3` (53 for atoms, molecules and supercells), `replace_w_head = t`, `use_fullcoul_exx = t` (`f` only for an explicitly requested cut-Coulomb EXX definition), `vq_threshold = 0`, `sqrt_coulomb_threshold = 0`, `output_gw_sigc_mat_rf = f` (`t` only when the user explicitly asks to open NSCF band continuation), and the LibRI thresholds.


## Output Requirement

For each recommendation, provide:

- why this change is needed
- what risk it addresses
- how to validate it with minimal cost
- call the installed `report_stage.sh` helper to update both task Markdown logs and send the user a short stage summary


## Velocity, spin and SOC

`run-protocol.md`: "Velocity source" (`option_velocity = native` versus the PyATB bundle, the three CSR names and units, the retired keys) and "Spin And SOC" (`nspin` 1 / 2 / 4 and the symmetry restriction under SOC).

## Running LibRPA

`librpa-openmp-mkl-threading` decides the MPI/OpenMP/MKL layout before the stage is prepared or submitted. Stage success, still-running and failed criteria: `gw-stage-success-and-plotting.md`; the 2D specifics: `gw-solid-insulator-2d/references/strict-2d-protocol.md`.

## Reading the result

Judge each stage by its criteria, not by a finished job. Plot with the bundled `plot_gw_band_paper.py`, compare with the database record, keep scheduler, numerical and scientific conclusions separate, and end with the entry's OML block.
