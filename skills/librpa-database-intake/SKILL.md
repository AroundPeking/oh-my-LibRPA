---
name: librpa-database-intake
description: Tool, not a route. Archive only — not for running calculations (that is `oh-my-librpa`). Use when adding a completed ABACUS+LibRPA or FHI-aims+LibRPA calculation (band structure, large-system GW, RPA energy, or reader conversion) to the LibRPA materials database — validating the run scientifically, building the record, passing every repository gate, and submitting it as a pull request. Also covers catalog regeneration, evidence rules, and the post-merge external-archive sync.
---
# LibRPA Database Intake

## Purpose

Validate a completed RPA/GW result scientifically, present a read-only candidate
summary, and stop until the exact candidate is approved. After approval, import
immutable evidence, build the record, update the catalog, run every gate, and
submit — without weakening database validation.

<!-- Size limit: keep the body under 7,800 characters; DSH prunes tool results over 8,192 at compaction. -->

## How the database is architected (read this first)

The repository (`AroundPeking/LibRPA-database`) holds the catalog, one `record.json` per calculation, the basis library bytes, the website, the validators and the CI gates; every calculation payload byte lives in the HuggingFace dataset behind immutable commit-pinned URLs. A new calculation is added with its payload files as repository-local files under `data/calculations/`; after the merge the *External archive sync* workflow uploads those bytes and removes the local copies — contributors never need a HuggingFace account, token, or upload step. Basis payloads (`data/elements`) and species bindings always stay repository-local. Full text: `references/architecture-and-record-schema.md`.

## Two operating modes

**Mode A — repository owner's agent (push access).** Keep the non-bypassable
approval gate below: propose a candidate summary, stop, and wait until the user
explicitly approves that exact candidate digest before anything is written.

**Mode B — external contributor (pull request).** The pull request itself is
the approval artifact. Still produce the candidate summary in the PR
description, run every gate locally before pushing, and never push to `main`
directly — always a branch plus PR. CI enforces the same gates on the PR.

## Non-bypassable approval gate (Mode A)

1. Perform discovery and validation read-only.
2. Produce one candidate summary: source run and task, observable definition,
   finite-result checks, input/basis/software identity, missing evidence, file
   hashes, and the candidate SHA-256.
3. Ask: `是否将候选 <candidate_sha256> 收录到 LibRPA materials database？`
4. Stop unless the user explicitly approves that exact candidate.
5. Treat silence, earlier general permission, scheduler state, a directory name,
   a prior candidate, or an ambiguous "继续" as no approval.
6. Never copy evidence, create a record, update the catalog, commit, or push
   before approval.
7. If any source file or scientific value changes after approval, invalidate
   the approval and ask again with a new candidate digest.

## Phase A: discover and validate

Read `README.md` and `references/database.md` in the database repository (`AroundPeking/LibRPA-database`) first; the script paths named in this skill are repository paths, not files shipped inside it. Then follow `references/phase-a-validation.md` for each candidate. Its hard rules: confirm the program finished successfully **from its own output** — never accept a scheduler `COMPLETED` state alone; parse the full result; preserve the exact observable scope; and present missing commits or basis evidence as limitations, never as reasons to fabricate substitutes.

## Phase B: build the record and submit

There is no generic importer script — records are authored by hand against the schema, and the repository validators are the safety net. Follow `references/phase-b-record-and-submit.md` after approval (or when preparing a contributor PR): re-verify the approved sources, create the record directory and `record.json`, regenerate every generated artifact with the scripts (never hand-edit), run the full local gate chain, then commit and push on request (Mode A) or open the pull request (Mode B). Never bypass hooks, never force-push. After merge, CI publishes the site and the *External archive sync* workflow externalizes the new payloads automatically.

## Record types, fields, labels and naming

The four record types, the required record fields, the method labels a record must light up, and the archived file naming table are in `references/architecture-and-record-schema.md`. Sanitized or paraphrased control files are NOT valid label evidence — only the archived declared inputs count. A run with a BSE stage follows its own binding reference, `references/bse-with-gw-records.md`.

## Path sanitization — critical

The `public_scan.py` CI gate rejects files that contain private paths or
scheduler-internal identifiers. Sanitize **before** computing hashes:

- Private workstation or HPC home paths (macOS home directories, Linux home
  directories, numbered work directories) → replace with `/HPC/`.
- The scheduler job variable spelled with an underscore → use the underscore
  free spelling (`SLURM_JOBID`).
- Private connection strings using the ssh scheme → remove or redact the line.

After sanitization, recompute the SHA-256 values in `record.json`, because the
file bytes changed.

## Generated files to update after data changes

```bash
python3 scripts/library.py --write-catalog          # database/data.json
python3 scripts/build_indexes.py --write            # data/log-index.json
python3 scripts/export_missing_evidence.py --write  # database/missing-evidence.html
cp database/archive-completeness.json archive-completeness.json
python3 scripts/library.py --check-catalog
python3 scripts/build_indexes.py --check
```

Never hand-edit `database/data.json`, `data/log-index.json`, or
`database/missing-evidence.html`.

## CI pipeline — all must pass

Run the whole local list in order before every push — not just the Python suite. Two gates are easy to skip and each has already caused a failed push: `node --test tests/*.mjs` (pinned catalog counts move when a record is added) and `export_missing_evidence.py --check` (it needs `--report-output` on a path with no symlinked parent; `/tmp` is a symlink on macOS). Update pinned counts deliberately, never by weakening assertions. The three push workflows and the full command list: `references/ci-and-evidence.md`.

## What to add

Archive the real inputs with exact SHA-256, program outputs that contain completion markers, the band/QP/aggregation data of the record type, figures generated by `scripts/generate_band_figures.py`, full software identity, and resource evidence; the Delta-Sternheimer program-output rule is in `references/ci-and-evidence.md`.

## What NOT to add — explicit prohibitions

- No private paths, hostnames, IPs, or credentials in archived files (see
  sanitization)
- No binaries whose redistribution is not authorized; no symlinks as evidence
- No fabricated values: never invent gaps, QP energies, or correlation energies
- No relabeling: a sampled-Γ gap is not a fundamental gap; a raw-band result is
  not a validated GW gap
- No descriptive aliases as production bindings (`basis_candidates` are
  follow-up candidates, not bindings)
- No hand-editing of generated files; no weakening of pinned test expectations
- No scheduler-only acceptance; no guessing software identity — an unknown
  commit stays unknown and fails intake rather than being filled with HEAD
- No mixing record types; no hiding nonfinite values
- No hook bypass, no force-push, no unrelated files in commits
- Repository attribution for owner commits: `AroundPeking
  <gonghuanjing@iphy.ac.cn>`; contributors commit under their own identity

## Failure and stop conditions

Stop and report without submitting when approval, source stability, program output, observable scope, provenance, software identity, target paths, tests, or sanitization fall short; the list is in `references/ci-and-evidence.md`.
