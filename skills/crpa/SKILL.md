---
name: crpa
description: "cRPA (constrained random-phase approximation). Sub-route of `oh-my-librpa` (load that entry first) for task = crpa, or crpa_enabled during g0w0/qsgw, on top of the system's GW leaf: correlated and ligand species, parent and output orbitals, response windows, tracking, analysis outputs. OML sets only the task; the cRPA physics rules are LibRPA's own crpa guide."
---

# cRPA

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

A constrained RPA calculation: the effective interaction U of a subspace (correlated d or f orbitals) with the rest of the system treated as screening. Two forms: standalone `task = crpa`, or `crpa_enabled = t` during `task = g0w0` / `task = qsgw`. Everything before the LibRPA stage is the system's GW leaf.

## What is fixed here

- `task = crpa` (or `crpa_enabled = t` on a GW / QSGW case). OML's preset for this leaf (`presets/crpa.yml`) sets exactly the task.
- The cRPA block is LibRPA's (31 driver parameters): `crpa_species_labels`, `crpa_correlated_species`, `crpa_ligand_species`, `crpa_parent_orbitals`, `crpa_output_orbitals`, `crpa_response_mode` and windows, `crpa_track_orbitals` and `crpa_tracking_min_capture`, `crpa_output_analysis` / `crpa_output_model` / `crpa_output_format`, `crpa_analysis_only`, the PDOS outputs. Which orbitals form the correlated subspace is a physics decision of the user, never a default. Read LibRPA `docs/user_guide/crpa.md` at the target revision before writing any of them.
- `crpa_enabled` requires `task = g0w0` or `task = qsgw`; it cannot be combined with `crpa_analysis_only`.

## Protocol

1. Load the system's GW leaf and pass its six gates up to the LibRPA stage; materialize with that leaf's `--leaf`.
2. Set `task = crpa` (or `crpa_enabled = t`), then write the cRPA block from the LibRPA guide together with the user.
3. Checks and LibRPA: the entry's `references/librpa-shared.md`.

## Details

LibRPA `docs/user_guide/crpa.md` and the Constrained RPA parameter block of `runtime_parameters.yml`.
