---
name: oh-my-librpa
description: ENTRY skill for OML and all ABACUS/FHI-aims + LibRPA work — load FIRST, every turn, when the user says oml/OML/oh-my-librpa; asks to run, prepare, submit, check, debug or plot a GW/G0W0/QSGW, RPA/cRPA, EXX or BSE calculation (能带, 对称性, shrink, 基组, 赝势, 辅助基, master_ghj, 超胞, 金属); to develop, fix or follow OML (按 oml 跑); or continues it (继续, 跑X吧, 能带看看). Reload after any compaction. gw-*, rpa-*, bse are its route leaves; abacus-*, librpa-*, gw-toolchain, fhi-aims-build are tools. Never alone.
---

# Oh-My-LibRPA Stable Workflow

**Entry skill for OML.** Load it before acting on anything touching ABACUS,
FHI-aims, LibRPA, GW, G0W0, QSGW, RPA, EXX, BSE or Delta-Sternheimer, and on any
request to develop, fix or follow OML (按 oml 跑). Every other skill in this
repository is a leaf of this entry. This is the stable compatibility lane; real
calculations run remotely, local work is inspection, inputs, checks, plotting.
`oh-my-librpa-mcp-test` is opt-in on explicit request only.

**Keep this file under 7,800 characters.** The harness prunes any tool result
over 8,192 characters to a 4,096-char head plus a 1,024-char tail once compaction
fires, so a longer file reloads with its protocol cut out. Long form in
`references/`.

## 0. Every turn, right after loading

**0. First action.** If this turn runs, checks, debugs, submits or interprets a
calculation and `oh-my-librpa` is not already visible, the first tool call is
`skill` with `oh-my-librpa` — not a listing, not an SSH probe, not a `git log`.

1. **Reload check.** Skill text does not survive compaction. If the context holds
   a `<compacted-summary>`, or this `<skill_content>` is not visible, load it
   again and reload the leaf. Reading the file is not a load.
2. **Classify.** RUN = prepare, submit, check, debug, plot, interpret or continue
   a calculation ("继续", "跑 X 吧", "能带给我看看"). DEV = change OML itself.
   TALK = explain only. A follow-up inherits the mode it continues.
3. **Announce.** First line: `OML: loaded oh-my-librpa [+ leaf]; mode RUN|DEV|TALK`.
   If it was not loaded, say so — never imply OML was followed.

## 1. Priority when rules conflict

User's instruction > this entry > leaves and `references/` > templates, cards and
the checks in `scripts/`/`oml_mcp/`. A FAILing check blocks and is fixed in the
input — unless it contradicts the first three, which is an OML defect: report it,
follow the higher rule, repair the check in DEV mode. Work counts as 按 OML 跑
only after all six gates.

## 2. Non-negotiables

1. Preserve the user's case definition; always a fresh run directory.
2. Reader v1; `stru_out` carries symmetry; copy no legacy symmetry sidecars.
3. PP, NAO, ABFS, k mesh, spin, symmetry, solver and executable stay fixed unless
   the test changes exactly that variable. Magnetic collinear is `nspin = 2`;
   noncollinear or SOC is `nspin = 4`, spatial symmetry off unless that exact
   combination has separate evidence.
4. A `band_*` file belongs to the cell that produced it — never share a band path
   across cells whose lattice or vacuum differs. Measured penalty and repair:
   `references/gw-route.md`, "Band-path energy frame".
5. State the basis before any compute: valence electrons, NAO and auxiliary
   shells with functions per atom, `nbasis`/`naux`, and which archived runs used
   it. Never pick a pseudopotential family for the user — list the sets and ask.
6. No submission before the static checks pass; record executable paths, hashes,
   source revisions, scheduler resources and the duplicate-job check.
7. Exciton spectra, binding energies, envelope densities: the `bse` leaf; route A
   or B is decided before any input.
8. Basis comes from the LibRPA materials database before any GW/RPA (Gate 2); an
   accepted result is archived with `librpa-database-intake`.

## 3. Defaults a case must satisfy

`nbands` = `sum(count*(2l+1))` over every `.orb` channel and atom, never smaller ·
`nfreq 16` · `scf_thr 1e-6`, `scf_nmax 150` · ~20 band-path points per segment ·
basis sizes stated per atom · a database record is a starting point, not a
specification. Each one has a measured failure behind it:
`references/run-protocol.md`.

## 4. RUN protocol — six gates in order

`$S` = this directory; long form `references/run-protocol.md`.

1. **Version.** Default: latest `master_ghj` of ABACUS and LibRPA. Fetch first,
   then record both commits and both executable SHA-256s. No registered profile
   for current `master_ghj` is expected, not blocking; an unknown build is.
2. **Basis from the database.** `search_materials`, `list_basis_sets(element=)`,
   `get_material(record_id)` for the exact `set_id` per species. Reuse the
   hash-matched bundle; generate only when no match exists, and say which query
   established that. Then show item 5.
3. **Inputs.** `bash "$S/scripts/materialize_gw_template.sh" --case-dir <new empty
   dir> --system-type <molecule|solid|2D>`. Never from memory, never an old run.
4. **Static checks — zero FAIL before any `sbatch`.**
   `bash "$S/scripts/check_consistency.sh" <case_dir> --mode gw|rpa --system-type
   molecule|solid|2D`, then `validate_case` from `oml_mcp.validators` (spellings
   `atom|molecule|solid|2d`). A `geometry.in` makes the Python check read the case
   as FHI-aims; an ABACUS case must not contain one.
5. **Submit.** `bash "$S/scripts/intake_preflight.sh" <case_dir> ...`, the
   duplicate-job check, and `librpa-openmp-mkl-threading` for MPI/OpenMP/MKL.
   Record host, partition, job id, run directory.
6. **Result.** Judge each stage by its leaf's criteria, not by a finished job.
   Plot with the bundled helper, compare with the database record, keep scheduler,
   numerical and scientific conclusions separate.

## 5. DEV protocol — changing OML itself

`pytest tests -q` green before and after; mirrors byte-identical
(`skills/oh-my-librpa/templates|rules/cards` ↔ repo copies); `description` under
500 characters after collapsing; every lesson lands both in the skill text and in
a machine check (`oml_mcp/validators.py`, `check_consistency.sh`) with a test; the
stale copy of a replaced rule is deleted everywhere; no commit, push or pull
request without approval of that action.

## 6. Which leaf to add

One leaf per request, chosen by this tree (material lookup: `oml-index`). Producer code is
not a level: ABACUS and FHI-aims differ only in the DFT stage
(`references/producer-*.md`); after the output files `references/librpa-shared.md` is the
same. `--leaf <leaf>` applies `presets/<leaf>.yml`.

| Request | Leaf |
|---|---|
| GW, isolated atom or molecule | `gw-atom-molecule` |
| GW, supercell (sparse k): 3D / 2D | `gw-supercell-3d` / `gw-supercell-2d` |
| GW, solid, PBE gap > 0: 3D / 2D | `gw-solid-insulator-3d` / `gw-solid-insulator-2d` |
| GW, solid, PBE gap = 0 (metal): 3D / 2D | `gw-solid-metal-3d` / `gw-solid-metal-2d` |
| RPA total energy | `rpa-total` |
| RPA, Delta-Sternheimer: atom / molecule / solid | `rpa-delta-st-atom` / `-molecule` / `-solid` (+ `abacus-delta-st-efficient-production`) |
| QSGW; cRPA | `qsgw`; `crpa` |
| Excitons | `bse` |
| A run already failed | `abacus-librpa-debug`; unconverged SCF `abacus-scf-convergence` |
| PP/orbital choice, PBE-vs-aims head | `abacus-pp-pbe-head-screening`; `.abfs` `abacus-librpa-abfs-orbital`; `.orb` `siab-generate-orbitals` |
| Server toolchain; MPI/OpenMP/MKL layout | `gw-toolchain`, `fhi-aims-build`; `librpa-openmp-mkl-threading` |
| Profile records; archive a result; LibRPA PR | `abacus-librpa-version-guard`; `librpa-database-intake`; `librpa-pr-review` |
## 7. The OML block

A RUN delivery ends with an `OML compliance` block: skills in context, case
(material, task, dimensionality, nspin, symmetry, shrink, velocity), the six
gates with their recorded values, and `deviations: <none|what and why>`. An
unpassed gate is written as unpassed.

## References

Tree index: `producer-abacus.md` · `producer-fhi-aims.md` · `librpa-shared.md` ·
`gw-branches.md` · `gw-librpa-in-preset.md` · `gw-required-checks.md` ·
`gw-stage-success-and-plotting.md` —
long form: `run-protocol.md` (gates, velocity, spin/SOC) · `gw-route.md` · `rpa-route.md` ·
`bse-route.md` + `bse-plotting.md` · `delta-st-route.md` · `debug-route.md` ·
`pp-nao-abfs-library.md` · `server-profiles.md` · cards under `rules/cards/`.
