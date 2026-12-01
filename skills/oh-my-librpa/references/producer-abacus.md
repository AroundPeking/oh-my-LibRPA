# Producer: ABACUS

The DFT stage and the reader-v1 handoff when ABACUS produces the mean field. This is the only place where the producer code matters: once the output files exist, `librpa-shared.md` applies to every route leaf unchanged. Moved verbatim from the retired `oh-my-librpa-abacus-librpa` router skill on 2026-12-01.

# oh-my-librpa-abacus-librpa

This file is the ABACUS-side router below the top-level `oh-my-librpa` entrypoint:
route ABACUS inputs here first, then pick the route leaf from the entry's tree
(`gw-*`, `rpa-*`, `bse`) or the `abacus-librpa-debug` tool.

## Producer switch in `librpa.in`

`input_preset = abacus-legacy` is the LibRPA name set for this fork's ABACUS reader-v1 output (`stru_out`, `basis_*_out`, `band_out`, `vxc_out`, `KS_eigenvector`, velocity `velocity_matrix`). OML writes it in every ABACUS template and adds only what the preset does not carry: the `v1_*` prefixes (`prefix_coul_full = v1_coulomb_full_iq_`, `prefix_coul_cut = v1_coulomb_cut_iq_`, `prefix_lri_coeff = v1_Cs_data_`, `prefix_lri_coeff_shrink = v1_Cs_shrinked_data_`, `prefix_shrink_sinvS = v1_shrink_sinvS_`) and `version_coul_reader = 1`, `version_lri_reader = 1`. FHI-aims cases use the driver default (`input_preset = fhi-aims`). Upstream ABACUS develop writes a different, short name set (`stru_out.txt`, `KS_wfc_*`, `Cs_*`, `V_full_*`): that is `input_preset = abacus`, not this fork's output.

## Environment gate (mandatory first step)

- Detect host side before running commands.
- Confirm that the source-of-truth bundle is ABACUS-owned before applying ABACUS workflow assumptions.
- If the execution host and the source-data host differ, state which side is orchestration and which side is execution.

## Core Behavior

- Confirm the case is ABACUS-based before proceeding.
- Apply `skills/abacus-librpa-version-guard/` before any compute, audit, debug, restart, or result interpretation. Physics runs are server-side by default and must use the latest `master_ghj` of both ABACUS and LibRPA (and, when used, the PyATB `enable_head_wing` branch) unless a reproduction exception is recorded.
- Apply `$librpa-openmp-mkl-threading` before preparing, submitting, restarting, or diagnosing the LibRPA stage. This is mandatory even when the upstream producer is ABACUS.
- Classify the task as:
  - `GW`
  - `RPA`
  - `Debug`
- Classify the system as:
  - `molecule`
  - `solid`
  - `2D`
- Keep the ABACUS workflow isolated from any FHI-aims-specific file conventions.

## Routing Rules

- `GW` -> pick the GW leaf from the entry's tree (`gw-atom-molecule`, `gw-supercell-{3d,2d}`, `gw-solid-insulator-{3d,2d}`, `gw-solid-metal-{3d,2d}`)
- `RPA` -> `rpa-total`, or `rpa-delta-st-{atom,molecule,solid}` for Delta-Sternheimer
- `Debug` or user-provided failure logs -> `abacus-librpa-debug`

## Intake Rules

Treat these as ABACUS markers:

- `INPUT`, `INPUT_scf`, `INPUT_nscf`
- `KPT`, `KPT_scf`, `KPT_nscf`
- `STRU`
- `.orb`, `.abfs`, `.upf`
- `running_scf.log`, `running_nscf.log`, `band_out`, `OUT.ABACUS/`
- `geometry.in` when it appears only as a supporting structure or plotting file alongside ABACUS inputs

Do not treat these as FHI-aims ownership markers on their own:

- `geometry.in`
- `librpa.d/`
- `self_energy/`

If ABACUS canonical markers are absent and the case instead has stronger FHI-aims ownership markers such as `control.in`, `run_librpa_gw_aims_iophr.sh`, or explicit `qsgw_band` / `qsgw_band0` / `qsgw` / `qsgwa` intent, stop and hand the task to `skills/oh-my-librpa-fhi-aims-qsgw/`.

## Hard Separation Rule

- Do not reuse `control.in` or `geometry.in` conventions from FHI-aims when preparing ABACUS cases.
- Do not treat `geometry.in` by itself as proof that a case belongs to FHI-aims; some ABACUS bundles carry it for interop or plotting.
- Do not reuse `INPUT_scf`, `KPT_nscf`, or ABACUS helper-script expectations when handling FHI-aims cases.
- Do not use vague catch-all routing phrases that define a case only by not being ABACUS-owned.
- If a bundle mixes both families, stop and ask which upstream stack owns the source of truth before editing anything.

## Shared Safety Rules

- Create a fresh run directory before real execution.
- Audit copied bundles instead of blindly reusing stale outputs.
- Check server executable provenance and source SHAs against the recorded `master_ghj` commits before submission; do not rely on unverified binaries.
- Run static checks before submission.
- When editing ABACUS source, INPUT metadata, reader-v1 producer output, or the ABACUS/LibRPA handoff, **REQUIRED SUB-SKILL:** use `abacus-development-conventions`. Split implementation fragments must use responsibility-based names; do not use opaque sequence names such as `impl_00` or `impl_01`.
- Treat an INPUT rename as one contract across the public keyword, `Input_Item`, the backing `Input_para`/runtime member, defaults, serialized keys, generated documentation, tests, and every runtime read. Keep each identifier in that contract within 15 characters, and do not leave a long internal member after shortening the public spelling.
- For any rename, inspect the writer/producer and every reader/consumer, run a repository-wide `rg` check for old and new spellings, and verify that only intentional compatibility aliases remain. Check duplicate registration, case variants, default and unknown-key behavior, and restart/serialization paths when present.
- When resolving a PR conflict, inspect both sides and the producer/consumer contract; never resolve by blindly taking `ours` or `theirs`. Remove every conflict marker, then repeat the static and residual-name checks.
- When source, INPUT metadata, or documentation changes, inspect Read the Docs jobs separately (including `abacus-develop` and `abacus-rtd` when configured); a green code check does not close the documentation gate.
- Keep ABACUS producer MPI/OpenMP/MKL settings separate from the LibRPA stage. For one LibRPA MPI rank per node, require `OMP_NUM_THREADS == MKL_NUM_THREADS == SLURM_CPUS_PER_TASK`; never inherit an unexplained `MKL_NUM_THREADS=1`.
- On any server, confirm that ABACUS and LibRPA were built against the same latest LibRI with the nearest-fix bugfix. If the host has a site-specific LibRI root, record it in the host profile instead of assuming a cross-server default.
- Keep the conversation operational and report `what was done`, `what was observed`, and `what is next`.
