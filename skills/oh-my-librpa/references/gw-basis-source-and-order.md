# ABACUS+LibRPA GW: where inputs come from and the order of work

The paragraphs that precede the checks.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it. On 2026-11-30 the version sentence was updated to the user's rule: new work runs on the latest `master_ghj` of both ABACUS and LibRPA.

Before choosing or generating PP/NAO/ABFS inputs, query the LibRPA materials
database through its MCP server (`list_basis_sets` for the element,
`search_materials` for a related or the same material, `get_material` for the
exact `set_id`). The database at `https://github.com/AroundPeking/LibRPA-database`
is the single source of element assets; the retired local
`2d_gw_pp_basis_library` / `2d_gw/pp_basis_library` trees were verified
payload-by-payload and deleted on 2026-11-05. Reuse hash-matched element
bundles across materials; an asset missing from an index listing is not proof
that it does not exist, so re-query by element before declaring a gap. After a
calculation is accepted, archive it with `librpa-database-intake` rather than
leaving it only in the material run folder. Material Coulomb/Cs/shrink and
wavefunction handoffs remain same-producer data, not transferable element assets.

Before any GW compute, restart, audit, debug, or result interpretation, apply `skills/abacus-librpa-version-guard/`. Real physics compute must run on a server by default, on the latest `master_ghj` of both ABACUS and LibRPA (and, when PyATB is used, its `enable_head_wing` branch) unless a recorded reproduction exception applies.

Before preparing or submitting the LibRPA stage, apply `$librpa-openmp-mkl-threading`. Do not reuse the ABACUS producer's thread environment as the LibRPA environment without revalidating the rank layout.

Before each new DF job, apply the `research-hpc-orchestrator` skill's `references/df-live-partition-selection.md`. Select among live feasible CPU partitions, including available `48cp1`/`48cp2`, without asking again or inheriting the producer's partition. Bind the selected full-node thread/memory shape into scripts, manifests and runtime guards before submission; do not mutate an existing immutable job.

Execution order depends on system type:

- `molecule`: default to the short route `SCF -> LibRPA` unless the user explicitly needs extra band preparation; skip `pyatb`
- `solid`: `SCF -> DF (pyatb_librpa_df) -> NSCF -> preprocess_abacus_for_librpa_band.py -> LibRPA`

If the case uses a locally merged ABACUS checkout or locally patched helper scripts, also apply `references/abacus-merge-compat.md`.
