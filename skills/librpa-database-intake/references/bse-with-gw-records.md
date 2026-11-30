# Archiving a GW+BSE calculation

Written after the MoS2 14x14/30x30 intake, where the user had to correct the
same four things by hand. Read this before authoring any record whose run
contains a BSE stage. Everything here is binding, not advisory.

## 1. One record, not two

A BSE calculation depends on a GW run: the QP table and the screening both come
from it. Archive them as **one record**, `record_type: "band"`, with
`workflow.task` describing the front-end job (`"gw"`) and both the GW and BSE
observables carried in `properties`. Reference `si-libbse-exciton-20261120` as
the canonical example: it holds PBE/EXX/G0W0 gaps, the exciton ladder, the
absorption peaks, and both density families in a single record.

Do not split the GW part into its own record even when the GW and BSE stages ran
as separate jobs on separate grids. The chain is the observable.

When a case has more than one grid (a coarse screening mesh and a dense
transition mesh), that is still one record. Put both grids in
`computational_scale` and state the split in `scientific_scope`.

## 2. Gap property keys

Use the keys the existing records use; do not invent new ones per case.

| Situation | `key` |
|---|---|
| Gap on a k path, from finite bands | `sampled_path_gap_ev` |
| Gap sampled on a uniform grid | `sampled_grid_gap_ev` |

`si-libbse-exciton-20261120` uses `band_gap` for its path gaps because that is
what the 3d records use; for 2d follow `mos2-table-gw`
(`sampled_path_gap_ev`) so the 2d set stays comparable across materials. Every
entry needs a `definition` that states the path or mesh and says explicitly
that it is not a full-Brillouin-zone fundamental gap.

Never introduce a one-off key such as `mesh_gap_ev`.

## 3. Exciton densities: average AND conditional, both archived

`exciton_density_from_amplitudes.py` produces two physically different objects:

* **average** (`--kind both`) — the incoherent per-k sum, `sum_k |psi_k|^2`.
  This is what the exciton *envelope* looks like.
* **conditional** (`--kind cond-elec` / `--kind cond-hole`) — pin one particle at
  a chosen site and sum the amplitudes coherently before squaring. This shows the
  actual shape and requires the first-k gauge alignment.

Archive both. `si-libbse-exciton-20261120` has all four files
(`exciton_density_{avg,cond}_{elec,hole}.dat`) and two figures; a record with
only the average density is incomplete, because the conditional density is the
quantity that traces the exciton.

The conditional run needs `--fixed-point` in bohr. Use the metal site the
exciton sits on (for a TMD A-exciton: the transition-metal atom).

## 4. Band-window offset

LibBSE solves in a band window, not from band 0. Its log prints
`selected core offset: N`. The archived density tool assumes the window starts
at band 0, so pass `--band-offset N` (or rely on the wrapper's default once it
has been set for that case). Getting this wrong puts the electron density on the
wrong sublattice and the error is not visible in the numbers — only in the
figure.

Always cross-check: for a TMD A-exciton both the electron and the hole density
must peak on the same metal site.

## 5. Figures — match the archive's style, not your own

Two families exist and the choice follows `dimension`:

| Dimension | Generator | Output |
|---|---|---|
| `3d` | `scripts/generate_band_figures.py --write` | `*_frontier.svg` + sidecar |
| `2d` | the manuscript's `render_table_material_bands.py` | `*_frontier.png/pdf` |

For 2d, follow the naming already in `mos2-table-gw`:

```
figures/
  <mat>_ks_frontier.png   + .pdf
  <mat>_exx_frontier.png  + .pdf
  <mat>_gw_frontier.png   + .pdf
  <mat>_absorption.png    + .pdf     # eps2, with the exciton ladder
  <mat>_exciton_avg.png              # electron and hole side by side
  <mat>_exciton_cond.png             # pinned particle, both directions
```

Rules that follow from the existing records:

* One figure per method, never one figure with three methods overlaid. Each
  curve is aligned to its own occupied path VBM.
* The absorption figure plots **eps2**, not the raw `spectrum_*.dat`. The raw
  file is extensive (no `1/(N_k V)`) and its vertical scale is not eps2. Convert
  with `spectrum_to_eps2.py` using the primitive-cell volume in bohr^3.
* The cell volume is `|a1 x a2| . c`. For a hexagonal cell that equals
  `(sqrt(3)/2) a^2 c`; it is **not** three times that. eps2 scales as `1/V`, so
  this single mistake moves every eps2 value by a factor of three.
* Check the normalisation with the f-sum rule: integrating `omega * eps2` to a
  high enough upper bound must reproduce `2 pi^2 sum(f_phys) / (N_k V)`.
  `spectrum_to_eps2.py` prints a percentage that is the *band-window
  completeness*, not a normalisation deficit — do not misread it.
* Exciton density: electron and hole in ONE figure (two panels), not two files.

## 6. Multi-species and f-shells

The archived density tool was written for Si: one species, `l <= 2`. For a
two-species basis or an f shell, patch it in a wrapper script and archive the
wrapper with the record. Three patches are needed and each must be verified:

1. `l <= 3` harmonics transcribed from ABACUS `source_base/ylm.cpp`
   (`rly[9..15]`, `ylmcoef[7..14]`), checked orthonormal on the sphere by
   Gauss-Legendre quadrature;
2. per-atom orbital widths (`Mo 6s3p3d2f` = 44, `S 3s3p2d` = 22), so the AO
   count matches the width of the stored eigenvector matrix (88);
3. the band-window offset from step 4.

Reconstruction scripts belong in `inputs/` with a `note` saying they reproduce
an archived result from the record's own bytes and are not production inputs.
Without them the record is not reproducible.

## 7. Pre-push checklist

Run these before every push; the CI runs exactly this chain and a missing step
is how the first MoS2 push failed.

```
python scripts/export_missing_evidence.py --check   # needs --report-output
python scripts/library.py --check-catalog
python scripts/build_indexes.py --check
python scripts/public_scan.py .
python -m unittest discover -s tests
node --test tests/*.mjs          # <- easy to forget; pins record counts
python scripts/build_site.py --output <clean dir>
```

After adding a record, these generated files change and must be regenerated,
not hand-edited:

* `database/data.json`, `database/catalog/*.json` (via `build_catalog.py`),
* `database/archive-completeness.json` and its copy at the repository root,
* `database/missing-evidence.html`,
* any pinned count in `tests/test_records.mjs` — PBE functional count, PBE and
  EXX method-chip counts all move by one for a new PBE+EXX record.

## 8. Replacing a record that is already merged

If the first attempt reached `main` and was externalized, do not amend it by
hand-editing the referenced entries. Build the corrected record under a new
`case-id`, rewrite `record.json` with local bytes, and let the sync workflow
externalize it again. The superseded case-id disappears from the catalog when
its directory is deleted in the same commit; the Hugging Face dataset keeps the
old bytes, which is harmless because nothing references them any more.

Deleting the old directory and adding the new one in one commit keeps
`check-completeness` stable: the catalog count stays at whatever it was, and
`tests/test_records.mjs` does not need its counts changed. If the case count
does change, the pinned PBE / EXX / method-chip numbers in that file must be
updated in the same commit — this is the single most common CI failure after
adding a record.

## 9. `display_priority` decides the galleries — set it or everything leaks

`database/details.mjs` splits a material page into a band section and an
optical section. The split is *not* automatic:

```
band section    : figures.filter(f => f.display_priority === "primary")
                  or, if NONE is marked, EVERY figure in the record
optical section : figures whose filename or label matches
                  /bse|opti|absorp|exciton|dielectric|spectrum/
```

So a record with twelve figures and no `display_priority` renders all twelve in
the Band section, and the six optical ones a second time under Optical. This is
exactly what happened to the first MoS2 record: the GW band panels and the BSE
absorption/exciton panels were interleaved in one gallery.

Rule: mark the frontier PNGs `display_priority: "primary"` and leave every
optical figure unmarked. `si-libbse-exciton-20261120` does precisely this
(three `*_frontier.svg` primary, `absorption_eps2.png` and the two exciton
panels unmarked). PDFs need no mark — only raster paths enter the gallery.

Verify by rendering, not by eye:

```js
import { renderMaterial } from './database/details.mjs';
const html = renderMaterial(record, catalog.basis_sets, catalog.calculations);
// slice between id="record-bands" and id="record-optical", count the images
```

The file-name regex is matched against the file's own name and label, never the
whole path, so a record id containing `exciton` does not pull its band panels
into the optical section.

## 10. Two records, not one, when the user asks for it

The archive precedent (Si) keeps GW gaps and BSE observables in a single record.
That is defensible — the BSE needs the GW input — but it means the gap overview
and the material page show GW and BSE numbers side by side, which can read as if
the BSE produced a band gap. When that mixing is the complaint, split into:

* a GW record: `record_type: "band"`, `workflow.task` the front-end job, band
  tables and gap properties only;
* a BSE record: the exciton ladder, binding energy, absorption and density
  figures, plus a `scientific_scope` note naming the GW record its QP input came
  from.

Cross-link them through `sameStructureRecords` (same `structure_identity`) rather
than duplicating the gap properties in both.

## 11. Never relabel a re-read as a new calculation

If the "new" dense grid only re-evaluates the *same* self-energy on more k
points, it is not a new GW — the screening mesh never changed. LibRPA logs
`number of k-points : N` for the channel that actually builds chi0; check it
before claiming a finer-grid GW. A record that calls `bse_use_fine_kgrid`
interpolation a "30x30 GW" overstates what was computed.
