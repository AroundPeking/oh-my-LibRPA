# RUN / DEV protocol and mode modifiers

This file holds the detail that used to live in `SKILL.md`. The entry skill stays
under 7,800 characters on purpose: the harness prunes any tool result above 8,192
characters to a 4,096-character head plus a 1,024-character tail once compaction
fires, and a larger `SKILL.md` comes back from a reload with its protocol cut out.
Keep this file as the long form; keep `SKILL.md` as the survivable short form.

## 4. RUN protocol — the only way a calculation counts as OML

Pass the gates in order. Each leaves one line in the OML block (§7). `$S` is the
base directory of this skill.

### Gate 1 — Version

**Default (user decision, 2026-11): the latest `master_ghj` of both ABACUS and
LibRPA**, unless the user names another branch, commit or OML profile. On the
target server, fetch before trusting a local clone, then record the commit each
source tree is at and the SHA-256 of the executables that will run:

```bash
ssh <host> 'cd <abacus_src> && git fetch -q origin master_ghj && git rev-parse HEAD; cd <librpa_src> && git fetch -q origin master_ghj && git rev-parse HEAD; sha256sum <abacus_exe> <librpa_exe>'
```

The registered profiles (`abacus-librpa-2026-09-06-v6` and earlier) pin older
revisions for reproductions. A version guard that finds no registered profile
for current `master_ghj` is therefore expected and is not a blocker by itself.
What blocks is an unknown, unrecorded, or mismatched build.

### Gate 2 — Basis, from the database, shown to the user

Query the LibRPA materials database through its MCP server before choosing or
generating any PP/NAO/ABFS input: `search_materials` for the same or a related
material, `list_basis_sets(element=...)` for every recorded PP/NAO/ABFS/for_aux
set, `get_material(record_id)` for the exact `set_id` per species. Reuse the
hash-matched element bundle and recorded parameters when they exist; generate a
new set only when the database has no match, and say which query established the
gap. Then show the disclosure block of Non-negotiable 5. When the library offers
several usable sets, list them and ask. For an explicitly requested
[OTF export](../../abacus-librpa-abfs-orbital/SKILL.md#crystal-adaptive-2c-lri)
reuse the matched PP and NAO. Record the generation settings first and
measure the auxiliary dimensions after the RI export.

### Gate 3 — Build the case from OML assets

Start from a materialized route, never from memory or from an old run directory:

```bash
bash "$S/scripts/materialize_gw_template.sh" --case-dir <new_empty_dir> --system-type <molecule|solid|2D> [--needs-nscf auto|true|false] [--needs-pyatb auto|true|false] [--use-shrink-abfs auto|true|false] [--otf-eps-cut <Ha/pair>]
```

The case directory must be new or empty. Put the case's STRU, KPT files and
basis files in place, apply the OML defaults above, and apply only the changes
the user asked for; each edit becomes one line of the OML block. When an older
case is copied, keep only its source inputs and workflow scripts.

### Gate 4 — Static checks: zero FAIL before any `sbatch`

Run both checks on the finished input set. They run locally and need no build.

```bash
bash "$S/scripts/check_consistency.sh" <case_dir> --mode <gw|rpa> --system-type <molecule|solid|2D>
```

```bash
cd "$(cd "$S" && pwd -P)/../.." && source .venv/bin/activate && python - <<'PY'
from pathlib import Path
from oml_mcp.validators import validate_case
# Adapt task, system_type and use_symmetry to the case.
report = validate_case(Path("<case_dir>"), task="gw", system_type="solid", use_symmetry=True, stage="input")
for gate in report.gates:
    if gate.status != "SKIP":
        print(gate.status, gate.gate_id, "-", gate.message)
PY
```

- The shell check exits 0 only when `fail=0`.
- The Python check needs the OML repository checkout (the directory above, which
  contains `oml_mcp/` and `skills/`). Its `system_type` spellings are `atom`,
  `molecule`, `solid`, `2d`.
- The Python check decides the producer from the files in the case directory: a
  `geometry.in` makes it treat the case as FHI-aims. An ABACUS case directory
  must not contain `geometry.in`.

A `FAIL` is fixed in the input and the check is rerun. A `FAIL` that contradicts
items 1–3 of §1 is reported as an OML defect. Do not submit while a `FAIL` is
open, and put the summaries (`pass=`, `warn=`, `fail=` and every non-SKIP line)
in the OML block.

### Gate 5 — Submit

Use a fresh run directory. Before submitting, print the readiness summary,
which includes the Slurm resource check:

```bash
bash "$S/scripts/intake_preflight.sh" <case_dir> --mode <gw|rpa> --system-type <molecule|solid|2D> --compute-location server
```

Run the duplicate-job check, apply `librpa-openmp-mkl-threading` for the MPI,
OpenMP and MKL layout, and record host, partition, job id and run directory.

### Gate 6 — Read the result the OML way

Judge each stage with the success criteria of the leaf you loaded — a finished
scheduler job is not a finished stage. Plot with the bundled helper and compare
with the database record of the same material. Keep scheduler, numerical, and
scientific conclusions separate. After a result is accepted, archive it with
`librpa-database-intake`.

## 5. DEV protocol — changing OML itself

OML is the repository that contains `oml_mcp/` and `skills/` (in its development
layout, `$(cd "$S" && pwd -P)/../..`). Changes to it follow the repository's own
guards:

1. **Tests first, tests last.** `python -m pytest tests -q` in the repository
   virtualenv is green before and after the change.
2. **Keep the mirrors identical.** `skills/oh-my-librpa/templates/abacus-librpa-gw/`
   must stay byte-identical to `templates/abacus-librpa-gw/`, and each card in
   `skills/oh-my-librpa/rules/cards/` byte-identical to its copy in
   `rules/cards/`; tests assert both. Edit one side, then copy.
3. **Skill files stay loadable.** Each `SKILL.md` needs valid YAML frontmatter
   with a kebab-case `name` and a `description` of at most 500 characters after
   whitespace collapsing. A harness drops a malformed skill from its catalog
   without telling the model, and truncates a longer description. From the
   repository root, `bash scripts/self_test.sh --workspace "$PWD" --installed-root "$PWD"`
   checks the required phrases.
4. **A lesson goes into two places.** When the user corrects a run, write the
   rule into the skill text an agent reads and into a machine check
   (`oml_mcp/validators.py`, `check_consistency.sh`) with a test. A rule that
   lives only in chat is lost.
5. **Remove the stale copy.** When a rule changes, search the other skills,
   cards, templates and docs for the old value. Two contradictory rules are worse
   than one wrong rule, because the agent stops trusting both.
6. **No commit without consent.** Do not commit, push, or open a pull request
   until the user approves that specific action.

## Metals

A metal is not a separate lane. It is a modifier on the solid branch:
`gw-solid-branch-302` still governs the SCF -> NSCF -> LibRPA chain, and
`gw-metal-solid-branch-303` (3D) or `gw-metal-2d-branch-304` (2D) adds only what
differs — fractional occupations carried end to end, `option_dielect_func = 3`
with `replace_w_head = t`, the velocity matrix that head/wing needs, the
square-BLACS rank constraint, the sparse-IR grid sizing rules, and the
regularized replay that separates a reportable band from the native table.
Both metal cards deploy the existing 2D strict-Ewald and 3D full-Coulomb
treatment rather than replacing them; a 2D metal is the 2D route plus the metal
contract, not a third workflow.

Read `rules/cards/metal-gw.yml` for the enumerated failure signatures
(`metal-gw-failures-401`) and the acceptance gates
(`metal-gw-acceptance-402`) before interpreting any metal band. Read
`rules/cards/metal-headwing-velocity.yml` for where the intraband term enters in
each of the four dimensionality/occupation cases (`metal-headwing-spaces-502`),
what the metal-specific symmetry requirements are (`metal-symmetry-requirements-503`),
and when LibRPA can compute the head/wing velocity itself instead of reading an
external file (`native-velocity-boundary-501`).

## Velocity source

`option_velocity` selects `pyatb` (default) or `native`. Prefer `native`
whenever the producer writes `H(R)`, `S(R)` and `r(R)` from the same run that
wrote the bands and eigenvectors: LibRPA differentiates those blocks in the
loaded mean-field frame, so no external optical code is needed. Point it at the
three CSR blocks and declare their units:

```text
option_velocity = native
g0w0_fn_hr = hrs1_nao.csr      # H(R); g0w0_fn_hr_spin1 pairs the second spin
g0w0_fn_sr = sr_nao.csr
g0w0_fn_rr = rr.csr
g0w0_hr_unit = Ry              # Ha, Ry or eV
g0w0_rr_unit = Bohr
```

Three details decide whether that works:

- **ABACUS names the overlap `sr_nao.csr`, LibRPA's default is `srs1_nao.csr`.**
  Always set `g0w0_fn_sr` explicitly; the default silently points at a file
  ABACUS does not write.
- **All three names resolve against `input_dir`**, so a producer whose CSRs sit
  in `OUT.ABACUS/` needs `../../scf/OUT.ABACUS/hrs1_nao.csr` and so on.
- `option_velocity = native` needs `replace_w_head = t` plus
  `option_dielect_func` in {3, 4, 53}, and options 3 and 53 additionally need
  the ScaLAPACK Wc path (automatic on master_ghj; the `use_scalapack_gw_wc` key was removed). An IBZ SCF grid is fine — LibRPA expands the
  irreducible points to the full mesh itself without solving an eigenproblem
  ("expanded N IBZ states to M full-grid states"). `use_kpara_scf_eigvec = t`
  is allowed too; the restriction was lifted.

The `pyatb` route still reads the external bundle
`pyatb_librpa_df/velocity_matrix` and remains the general route for datasets
produced elsewhere. On a shared mean field the two routes agree to about 1e-5 eV
in the quasiparticle energies.

**Retired keys.** `g0w0_headwing_velocity` and `use_pyatb` are removed and the
driver rejects them by name for every task, including `qsgw`; the
`option_dielect_func = 6` preset is gone as well. An old input carrying any of
the three aborts at parse time instead of running with a different velocity
source than its author intended. Profiles pinned to revisions before the
retirement (`7e40c5bb`, `c87103df`, `1c52e917` and earlier) still use
`use_pyatb`, and their gates and tests keep it on purpose.

## Spin And SOC

- Nonmagnetic collinear: `nspin = 1`, `lspinorb = 0`.
- Magnetic collinear without SOC: `nspin = 2`, `lspinorb = 0`; keep both spin
  channels consistent in ABACUS outputs, the velocity source, and LibRPA.
- Noncollinear or SOC: use the reviewed `nspin = 4` route, disable the periodic
  spatial-symmetry lane unless that exact combination has separate evidence,
  and keep the velocity source's spin convention consistent.

An MCP `ROUTE_NOT_EXECUTABLE` or unregistered historical profile means only
that the experimental executor lacks coverage. It is not evidence that the
underlying reviewed GW workflow or physical calculation is invalid.

Never overwrite an existing calculation directory, cancel an unrelated job,
or resubmit while a matching job or immutable receipt exists. Keep scheduler,
numerical, and scientific conclusions separate.

