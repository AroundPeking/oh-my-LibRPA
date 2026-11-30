# LibRPA database intake: Phase B — build the record and submit

What happens after approval, and the directory a record uses. Cross-references in the moved text: "Required record fields" is in `architecture-and-record-schema.md`; "sanitized first, see below" is the path-sanitization section of `SKILL.md`; "CI pipeline" is in `ci-and-evidence.md`; "the directory structure below" is at the end of this file.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Phase B: build the record and submit

There is no generic importer script — records are authored by hand against the
schema, and the repository validators are the safety net. After approval (or
when preparing a contributor PR):

1. Re-read every approved source file; verify SHA-256, size, regular-file
   status, and absence of symlink substitution.
2. Create `data/calculations/<2d|3d>/<Material>/<case-id>/` with the directory
   structure below. Copy the evidence bytes in (sanitized first, see below).
3. Author `record.json` following "Required record fields". File entries carry
   `path` (repository-relative, forward slashes), `sha256`, `size_bytes`, plus
   the descriptive-name and provenance fields. Use `transformation: "none"`
   for byte-preserved files and describe any redaction otherwise.
4. Regenerate every generated artifact with the scripts (never hand-edit):
   `library.py --write-catalog`, `build_indexes.py --write`,
   `export_missing_evidence.py --write`, then copy
   `database/archive-completeness.json` to the repository root.
5. Run the full local gate chain (see "CI pipeline") — all must pass.
6. Inspect the diff; stage only intended paths.
7. Submit: Mode A commits and pushes on request with the repository
   attribution; Mode B pushes a branch (`add/<case-id>`) and opens a pull
   request titled `Add <case-id> (<record_type>)` whose description carries the
   candidate summary: source, observable with scope, evidence checklist, and
   any limitations. Never bypass hooks, never force-push.

After merge, CI publishes the site and the *External archive sync* workflow
externalizes the new payloads automatically. Nothing else is required.

## BSE records

Any run with a BSE stage has its own binding reference:
`references/bse-with-gw-records.md`. It fixes the one-record rule, the gap key
names, the average-vs-conditional density requirement, the LibBSE band-window
offset, and the figure style that has to match the archive. Read it before
authoring such a record; the rules there were each paid for by a hand
correction.

## Directory structure

```
data/calculations/{2d,3d}/<Material>/<case-id>/
  record.json
  inputs/    abacus_INPUT, abacus_KPT, abacus_STRU, librpa_gw.in, *_slurm_script.sh, ...
  results/   gw_output_rank0.out, KS/EXX/GW_band_spin_1.dat, conversion receipts, ...
  figures/   generated band figures and sidecar metadata
  logs/      *_stdout.log, *_stderr.log, *_slurm_stdout.log, ...
```
