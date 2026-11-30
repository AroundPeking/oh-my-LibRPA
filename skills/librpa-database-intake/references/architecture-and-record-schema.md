# LibRPA database intake: architecture, record types, fields, labels and naming

How the repository and the dataset bytes are separated, and what a record must declare.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## How the database is architected (read this first)

The repository and the bytes are deliberately separated:

- **GitHub repository** (`AroundPeking/LibRPA-database`): the catalog
  (`database/data.json`), one `record.json` per calculation, the basis library
  bytes (`data/elements`), the website, the validators, and the CI gates.
- **HuggingFace dataset** (`AroundPeking/LibRPA-database`): every calculation
  payload byte (inputs, results, logs, figures). Records declare these files
  with `tier: "referenced"`, a `size_bytes`, a `sha256`, and primary plus
  mirror `external_url` values pinned to a full immutable Hugging Face commit
  OID (never the mutable `resolve/main` alias).
- **Consequence for intake**: a new calculation is added with its payload files
  as ordinary repository-local files under `data/calculations/`. After the pull
  request merges, the *External archive sync* workflow uploads those bytes to
  the HuggingFace dataset (using a repository secret the maintainer has already
  configured), rewrites the record entries to the referenced tier, and removes
  the local bytes — all automatically. **Contributors never need a HuggingFace
  account, token, or upload step.**
- Basis payloads (`data/elements`) and species bindings always stay
  repository-local; only calculation-owned files are externalized.

## Record types

- `band`: numerical band data, a provenance-linked figure, scoped gap properties.
- `large_system_gw`: complete finite QP table, sampled-grid observable,
  completion log, atom/state counts, runtime/resources, explicit
  auxiliary-basis provenance; no band figure required or invented.
- `rpa_energy`: complete q/frequency aggregation, finite correlation energy,
  completion evidence.
- `reader_conversion`: separately approved conversion provenance, converter
  identity, runtime receipt, validated reader header/dimensions, and an
  explicit statement that no RPA/GW scientific result is claimed. Keep this
  type separate from `large_system_gw`.

## Required record fields for new calculations

- `id`: unique case identifier (e.g. `c2048-reader-v1-20260607`)
- `material`, `formula`, `dimension` (`"2d"` / `"3d"`)
- **No record-level `status` field** — scientific classification labels were
  removed; the validator fails any record that reintroduces a top-level one.
- `record_type`: one of the four types above
- `files`: object with `inputs`, `results`, `logs`, `figures` arrays
- `software`: entries for the front end and LibRPA, each with `commit`
  (40-hex) or `executable_sha256`, plus `source_url`
- `workflow.frontend`: `"abacus"` or `"fhi_aims"`
- `computational_scale`: `atom_count`, `ao_count`, `matrix_rows`,
  `matrix_columns`, `state_count`, `occupied_states`, `unoccupied_states` as
  applicable
- `species`: array of `{element, set_id}` bindings (exact, production-linked)
- `summary`: `observable`, `value`, `unit`, `gap_definition` as applicable
- `source`: `collection`, optional `repository`

Performance and cluster fields: `cluster_label`, `accelerators`
(`{type, per_node, total}`), `nodes`, `cpus`, `elapsed_seconds`,
`accelerator_label`, and `structure_identity` (SHA-256 fingerprint used for
same-structure comparison across records).

## Method labels derived from archived inputs

Every new record must light up the method labels it qualifies for — SOC, SPIN,
the concrete mean-field functional (e.g. PBE), EXX, GW. The catalog build
derives them automatically (reading declared inputs through the external byte
resolver when they are referenced), so the intake duty is to archive the
evidence they read:

- `spin_orbit` — the real ABACUS `INPUT` with `lspinorb 1`, or aims
  `control.in` with `include_spin_orbit`.
- `spin_polarized` — ABACUS `INPUT` with `nspin 2`, or aims `control.in` with
  `spin collinear`.
- `functional` — the `xc` / `dft_functional` line in the archived ABACUS
  `INPUT` series, or `xc` in aims `control.in`; all archived control files must
  agree on one known functional (pbe/lda/gga/pbesol/scan/hse).
- EXX/GW chips — record properties and result tables under their real method
  names; also give the DFT-level property the actual functional as its method,
  not a generic label.

Sanitized or paraphrased control files are NOT valid label evidence — only the
archived declared inputs count. After intake, regenerate the catalog and
refresh pinned expectations in `tests/test_records.mjs` (spin flag lists,
functional/EXX/GW chip counts) and `tests/test_library.py` if derivation rules
changed.

## File naming conventions

For a record with a BSE stage, the figure names follow
`references/bse-with-gw-records.md` section 5 rather than being invented per
case.

| Source file | Archived path | original_name |
|---|---|---|
| `INPUT` | `inputs/abacus_INPUT` | `INPUT` |
| `KPT` | `inputs/abacus_KPT` | `KPT` |
| `STRU` | `inputs/abacus_STRU` (canonical `inputs/STRU` when the record carries `structure_identity`) | `STRU` |
| `librpa.in` (GW) | `inputs/librpa_gw.in` | `librpa.in` |
| `librpa.in` (RPA) | `inputs/librpa_rpa.in` | `librpa.in` |
| Slurm script (GW) | `inputs/gw_slurm_script.sh` | original |
| Slurm script (RPA) | `inputs/rpa_slurm_script.sh` | original |
| Program stdout | `logs/<task>_stdout.log` | original |
| Program stderr | `logs/<task>_stderr.log` | original |
| Slurm log | `logs/<task>_slurm_stdout.log` | original |
