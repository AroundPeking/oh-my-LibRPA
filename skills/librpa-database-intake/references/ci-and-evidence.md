# LibRPA database intake: CI pipeline, evidence to archive, and stop conditions

What must pass, what to archive, and when to stop. Cross-references in the moved text: "see sanitization" is the path-sanitization section of `SKILL.md`; "the naming table" is the file-naming section of `architecture-and-record-schema.md`.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## CI pipeline — all must pass

Two of these are easy to skip and each has already caused a failed push:
`node --test tests/*.mjs` (it pins catalog counts that move when a record is
added) and `export_missing_evidence.py --check` (it needs `--report-output` on a
path with no symlinked parent; `/tmp` is a symlink on macOS). Run the whole
list locally, in order, before every push — not just the python suite.

Three workflows run per push (and PR):

1. **Validate database** — `node --check database/app.js`;
   `node --test tests/*.mjs`; catalog/completeness/index checks (referenced
   payloads are fetched from the external archive into a CI cache and
   hash-verified, so the gates read real bytes); `public_scan.py`;
   `python -m unittest discover -s tests`.
2. **Publish database** (push to main) — the same checks plus the
   missing-evidence report check and the static site build; the site only
   deploys when everything passes. Immediately after deployment, it verifies
   that `build-info.json` identifies the same clean source commit, then checks
   the deployed catalog and a random payload sample. Across every commit in
   the accepted push, it checks each added or modified payload, plus every
   Git-deleted payload still declared by the accepted catalog (the
   externalization case). Renames are treated as deletion plus addition, so
   the new path is checked. A genuine deletion absent from that catalog is not
   required to remain reachable.
3. **External archive sync** (after a successful publish) — first binds the
   accepted Publish `head_sha` so a queued run cannot synchronize a stale
   revision. It converts every calculation payload still stored locally to the
   referenced tier, uploads the batch as one Hugging Face commit, records the
   returned commit OID, and uses that OID in both primary and mirror URLs.
   HF hash/size verification and the tracked-tree check must pass **before**
   the automated externalization commit is pushed; the tracked tree under
   `data/calculations` must contain `record.json` manifests only. Git removal
   reads the path list with `--pathspec-from-file`, so spaces cannot split a
   payload path. The verifier checks HTTP status explicitly and paces/retries
   per host (`--delay`): hf-mirror 429 error pages must never be mistaken for
   payload bytes, and a rate-limited primary does not block a healthy mirror.

The live check belongs to Publish rather than the later sync job. Publish's
concurrency retains pending runs and keeps a newer deployment from replacing
the accepted revision before its check finishes, so neither a superseded
pending run nor a stale sync refusal can silently skip live verification. The
original data Publish checks deployed local-tier URLs; the
subsequent externalization Publish checks those same paths at their deployed
referenced-tier URLs. Thus transmission, repository state, and actual public
accessibility remain three separate facts. For an additional manual full
sweep, run `python3 scripts/verify_post_sync.py --live <site-root> --live-all`.

Locally, run the same scripts plus `python3 -m unittest discover -s tests` and
`node --test tests/*.mjs` before submitting. The test suite includes pinned
counts (record totals, chip counts, spin lists); a new record changes them —
update the pins deliberately, never by weakening assertions.

## What to add

- Real, readable INPUT/KPT/STRU/librpa.in (or aims `control.in`) files with
  exact SHA-256
- Program outputs (stdout/stderr) that contain completion markers
- Delta-Sternheimer (`workflow.response = "delta_sternheimer"`) records must
  archive the production chain's ABACUS program stdout (`scientific_role
  abacus_program_stdout`); when the LibRPA executable evaluated the RPA energy
  (`rpa_evaluation` is not `archived_campaign_script`), the LibRPA program
  output (`scientific_role librpa_program_stdout` or `librpa_program_output`)
  is required too. Aggregation tables are supplements, never substitutes.
  Partial or scheduler-cancelled outputs must not be archived as complete
  program evidence. The five solid cases that lacked outputs at intake were
  grandfathered in `data/historical-program-output-exceptions.json` and all
  retired on 2026-10-26 after the outputs were recovered from the production
  cluster; the mechanism (exact frozen pairs, stale entries block integrity)
  remains available for genuinely unrecoverable historical gaps
- Band data files (`KS/EXX/GW_band_spin_1.dat`) for `band` records; QP tables
  for `large_system_gw`; aggregation outputs for `rpa_energy`
- Band figures generated by `scripts/generate_band_figures.py`
- Full software identity, cluster/resource/wall-time evidence
- Descriptive archived names (see the naming table) with `original_name` kept

## Failure and stop conditions

Stop and report without submitting when any of these occurs:

- No exact approval for the current candidate (Mode A)
- Source readset changed after approval
- Program output partial, nonfinite in a disqualifying way, internally
  inconsistent, or lacking its own success marker
- Observable scope cannot be stated accurately
- Input, physical basis, or auxiliary-basis provenance would require guessing
- A new material lacks full source commits and exact executable hashes
- A target path already contains different bytes
- Tests fail or the generated catalog is stale
- Private paths or scheduler identifiers remain after sanitization

Keep unresolved scientific limitations visible in record metadata; never
expose internal CI or draft-status warnings in the public website UI.
