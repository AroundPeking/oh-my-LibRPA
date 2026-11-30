# LibRPA database intake: Phase A — discover and validate

The read-only validation every candidate goes through. The script paths it names are files of the database repository, not of this skill.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Phase A: discover and validate

Read `README.md` and `references/database.md` in the database repository
(`AroundPeking/LibRPA-database`) first. Paths such as `scripts/library.py`,
`scripts/build_indexes.py`, `scripts/export_missing_evidence.py`,
`scripts/verify_post_sync.py`, `scripts/generate_band_figures.py` and
`database/archive-completeness.json` below are repository paths, not files
shipped inside this skill.

For each candidate:

- Confirm the scientific program finished successfully **from its own output**.
  Never accept a scheduler `COMPLETED` state alone.
- Confirm the requested RPA/GW task reached its scientifically final stage.
- Parse the full result; reject truncated tables, missing expected
  states/q-points/frequencies, nonfinite values, duplicate rows, and
  inconsistent counts. Genuine nonfinite solver outputs are diagnostics — keep
  them visible, never delete or relabel them as zero.
- Preserve the exact observable scope: a Γ-point regular-grid gap is a sampled
  Γ gap; never call it a global fundamental gap or a band-path gap.
- Verify INPUT/KPT/STRU (or `control.in`) files, physical basis identity,
  auxiliary-basis mode, resource evidence, and immutable software identity for
  every executing code. A new calculation needs a full source commit (40-hex)
  or the SHA-256 of the exact executable, for the front end (ABACUS/FHI-aims)
  and for LibRPA.
- Record known historical settings exactly; do not replace them with current
  recommendations.
- Present missing immutable commits or basis evidence as limitations, never as
  reasons to fabricate substitutes. The fixed historical software-identity
  baseline (`data/historical-software-identity-exceptions.json`) applies only
  to the pre-existing pairs already listed there; never extend it.
