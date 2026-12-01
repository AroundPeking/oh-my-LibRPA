---
name: abacus-librpa-debug
description: Tool, not a route. Sub-route of `oh-my-librpa` (load that entry first). Use when an ABACUS + LibRPA RPA/GW run has already failed or its outputs are inconsistent — parser or reader errors such as stod — to diagnose from logs and inputs.
---

# ABACUS + LibRPA Debug

> **Entry point:** this is a sub-route of `oh-my-librpa`. Load
> `oh-my-librpa` first — it fixes the version profile, PP/NAO/ABFS identity,
> k-mesh and spin/symmetry contract that this file assumes. If you arrived
> here without loading it, go back and load it before acting.

Before treating an ABACUS+LibRPA failure as a physics/input issue, apply `skills/abacus-librpa-version-guard/` when execution provenance matters. Mismatched binaries can reject or misread pinned parameters, so check server source revisions and executable hashes against what the run recorded before redesigning inputs.

For slow, stalled, or underutilized LibRPA stages, apply `$librpa-openmp-mkl-threading` before changing physics inputs or declaring an application failure.

Locate the failing stage first, then provide targeted fixes. Avoid broad blind modifications.

## Diagnosis Order

1. Identify failure stage: SCF / DF / NSCF / LibRPA.
2. Check whether the run used current, version-verified ABACUS/LibRPA executables or an explicit branch/reproduction exception.
3. Check whether inputs are mixed from different workflow chains.
4. Check stale-output contamination from previous runs.
5. Check missing or conflicting threshold parameters.
6. For LibRPA performance failures, check MPI ranks per node, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `MKL_DYNAMIC`, nested-team limits, and measured utilization at the same application stage.

## Common Issues

- `stod` parse/read failure: check input formatting and stale files first.
- abnormal result jumps: check `nbands` against basis-size conventions.

## Output Format

- `symptom`
- `most_likely_root_cause`
- `minimal_fix_action`
- `validation_action`
- call the installed `report_stage.sh` helper to update both task Markdown logs and send the user a short stage summary
