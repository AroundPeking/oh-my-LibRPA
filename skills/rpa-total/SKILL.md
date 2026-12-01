---
name: rpa-total
description: RPA › total energy. Sub-route of `oh-my-librpa` (load that entry first). Use when preparing or troubleshooting an ABACUS + LibRPA RPA total-energy calculation — conservative defaults and static checks. GW bands are the gw-* leaves.
---

# ABACUS + LibRPA RPA

> **Entry point:** this is a sub-route of `oh-my-librpa`. Load
> `oh-my-librpa` first — it fixes the version profile, PP/NAO/ABFS identity,
> k-mesh and spin/symmetry contract that this file assumes. If you arrived
> here without loading it, go back and load it before acting.

Before any RPA compute, restart, audit, debug, or result interpretation, apply `skills/abacus-librpa-version-guard/`. Real physics compute must run on a server by default, on the latest `master_ghj` of both ABACUS and LibRPA unless this is a recorded reproduction.

Apply `$librpa-openmp-mkl-threading` before preparing, submitting, restarting, or performance-diagnosing the LibRPA RPA stage.

Primary objective: get stable and reproducible RPA results first, then optimize performance and scale.

## Execution Order

RPA uses a shorter path than GW:

- `SCF -> LibRPA`

Do not use the GW-only dielectric-function path for RPA:

- do not run `pyatb`
- do not run NSCF for the standard RPA route
- do not run `preprocess_abacus_for_librpa_band.py`
- do not require `KPT_nscf`

### Registered strict-2D SOS-RPA replay

The exception is OML profile
`abacus-librpa-2026-09-02-strict2d-sos-rpa-v1`, route
`strict_2d_sos_rpa`. It is a LibRPA-only replay of already validated ABACUS and
PyATB data: no ABACUS/PyATB rerun. Require reader-v1, full 2D Ewald,
`librpa_2d_coulomb_head.dat`, `nfreq=16`, `replace_w_head=t`,
`use_2d_dielectric=t`, `use_pyatb=t`, and `rpa_headwing_mode=qavg`; omit
`head_only`. This route is `TESTABLE`, not production-enabled.

For production replay of the same definition, use reviewed profile
`abacus-librpa-2026-09-03-strict2d-sos-rpa-v2` with benchmark
`strict2d-sos-rpa-mos2-qavg-v1`. It is `ENABLED` by a reference-bounded
N=8/10/12/16 criterion. It makes no asymptotic exponent claim and is not
strict-2D GW acceptance. Evaluate the benchmark through OML MCP before use.

For the strict-2D SOS-RPA route on the `master_ghj` stack, the recorded
protocol is `abacus-librpa-2026-09-29-strict2d-sos-rpa-v3`; it pins the
revisions listed in `abacus-librpa-version-guard`, while new work itself runs
on the latest `master_ghj` (Gate 1 of `oh-my-librpa`). It requires
`librpa_2d_coulomb_head.txt` in the ABACUS `OUT.librpa` producer directory,
with `replace_w_head=t`, `use_2d_dielectric=t`, `use_pyatb=f`, and
`rpa_headwing_mode=qavg`. This is a source-matched `TESTABLE` protocol, not a
replacement for the immutable `.dat` replay profiles or a production
convergence claim.

## Default `librpa.in` Preset for RPA

Materialize with `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty dir> --system-type solid --needs-nscf false --needs-pyatb false --leaf rpa-total` (`$S` = the entry's directory): the preset `presets/rpa-total.yml` sets `task = rpa`, the RPA LibRI thresholds and removes the GW-only keys. What it does, key by key:

- `task = rpa`
- `nfreq = 16`
- `eigensolver_method = elpa` (the ScaLAPACK switches were removed from LibRPA master_ghj)
- `parallel_routing = libri`
- `use_soc = 0/1` according to the INPUT spin/SOC state
- `vq_threshold = 0`
- `sqrt_coulomb_threshold = 0`
- `use_fullcoul_exx = t`
- `t` is the oml default. Use `use_fullcoul_exx = f` only for an explicitly requested cut-Coulomb EXX definition with a definition-matched benchmark.
- `libri_chi0_threshold_C = 1e-4`
- `libri_chi0_threshold_G = 1e-5`
- `libri_exx_threshold_V = 1e-1`
- `libri_exx_threshold_C = 1e-4`
- `libri_exx_threshold_D = 1e-4`

## Recommended Flow

- Start with a small-system smoke case to validate the SCF -> LibRPA chain.
- Increase `nfreq` and related accuracy settings step by step.
- For full execution, prefer the installed `run_rpa_workflow.sh` runner so stage execution, verification, and reporting stay in one flow.

## Static Checklist

- Verify server execution and ABACUS/LibRPA version provenance before queue submission.
- Ensure paths come from one consistent SCF source chain.
- Ensure no GW-only preprocessing step is inserted into the RPA route.
- Ensure frequency-grid parameters are self-consistent.
- Ensure key file paths are not stitched from unrelated directories.
- Keep the ABACUS producer and LibRPA thread environments separate. For one LibRPA MPI rank per node, require `OMP_NUM_THREADS == MKL_NUM_THREADS == SLURM_CPUS_PER_TASK` and `MKL_DYNAMIC=FALSE`.

## Output Requirement

- Prioritize minimal viable fixes.
- Change one major variable per iteration to reduce coupled uncertainty.
- Call the installed `report_stage.sh` helper to update both task Markdown logs and send the user a short stage summary after each stage.
