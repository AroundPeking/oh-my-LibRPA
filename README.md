<div align="center">
  <img src="docs/assets/brand/oh-my-librpa-wordmark.svg" alt="oh-my-LibRPA wordmark" width="760" />
  <p>
    Skills, checks and templates that let an AI agent run ABACUS or FHI-aims +
    LibRPA calculations the same way every time.
  </p>

  <p>
    <a href="https://github.com/AroundPeking/oh-my-LibRPA/releases"><img src="https://img.shields.io/github/v/release/AroundPeking/oh-my-LibRPA?style=flat-square&labelColor=0f172a" alt="GitHub release" /></a>
    <a href="https://github.com/AroundPeking/oh-my-LibRPA/stargazers"><img src="https://img.shields.io/github/stars/AroundPeking/oh-my-LibRPA?style=flat-square&labelColor=0f172a" alt="GitHub stars" /></a>
    <a href="https://github.com/AroundPeking/oh-my-LibRPA/network/members"><img src="https://img.shields.io/github/forks/AroundPeking/oh-my-LibRPA?style=flat-square&labelColor=0f172a" alt="GitHub forks" /></a>
    <a href="https://github.com/AroundPeking/oh-my-LibRPA/issues"><img src="https://img.shields.io/github/issues/AroundPeking/oh-my-LibRPA?style=flat-square&labelColor=0f172a" alt="GitHub issues" /></a>
    <a href="https://github.com/AroundPeking/oh-my-LibRPA/commits/main"><img src="https://img.shields.io/github/last-commit/AroundPeking/oh-my-LibRPA?style=flat-square&labelColor=0f172a" alt="Last commit" /></a>
  </p>

  <p>
    <a href="docs/guide/installation.md"><strong>Installation</strong></a>
    ·
    <a href="docs/guide/chat-guidance.md"><strong>Chat guide</strong></a>
    ·
    <a href="#the-route-tree"><strong>Route tree</strong></a>
  </p>
</div>

---

## Oh-My-LibRPA (OML)

GW, RPA, Delta-Sternheimer and BSE, from input preparation to the final figure,
with static checks before anything is submitted and every result read against
written criteria. New work runs on the latest `master_ghj` of ABACUS and LibRPA.
Real calculations run on a remote server; the local work is inspection, inputs,
checks and plotting.

## The route tree

Routes are indexed by one decision tree; each leaf is a short skill that says
when it applies, how it differs from its siblings, and where the protocol lives.

```text
method
├─ GW
│  ├─ 原子 / 分子 (isolated, vacuum box) ............ gw-atom-molecule
│  ├─ 超胞 (large cell, sparse k)
│  │  ├─ 3D ....................................... gw-supercell-3d
│  │  └─ 2D ....................................... gw-supercell-2d
│  └─ 固体 (ordinary cell)
│     ├─ 绝缘体 (PBE gap > 0)
│     │  ├─ 3D .................................... gw-solid-insulator-3d
│     │  └─ 2D .................................... gw-solid-insulator-2d
│     └─ 金属 (PBE gap = 0)
│        ├─ 3D .................................... gw-solid-metal-3d
│        └─ 2D .................................... gw-solid-metal-2d
├─ RPA
│  ├─ total energy ............................... rpa-total
│  └─ Delta-Sternheimer: 原子 / 分子 / 固体 ...... rpa-delta-st-atom / -molecule / -solid
└─ BSE ........................................... bse
```

- Insulator versus metal is decided by the PBE gap alone.
- Atoms and molecules share a GW leaf; they split only inside Delta-Sternheimer.
- Atoms, molecules and supercells run GW with `option_dielect_func = 53` (the
  full-BZ analytic head/wing); ordinary cells use 3.
- The producer code is not a level of the tree. ABACUS and FHI-aims differ only in
  the DFT stage (`skills/oh-my-librpa/references/producer-abacus.md`,
  `producer-fhi-aims.md`); once the output files exist, the checks and the LibRPA
  stage are the same for every leaf (`librpa-shared.md`).
- Everything else in `skills/` is a tool (basis, debugging, toolchain, threading,
  version records, archiving) and is never loaded before the entry.

`oh-my-librpa` is the entry skill: it carries the six gates every calculation
passes (version, basis from the database, inputs from the template, static checks
with zero FAIL, submission, result), the defaults a case must satisfy
(`nbands` = basis count, `nfreq 16`, `scf_thr 1e-6`, `scf_nmax 150`), and the
routing table above. Load it first, every turn. `oml-index` is the outer lookup:
by material, dimension, gap and situation it names the one leaf to load, the
producer page, and the tools. Two guides build on the producer setup.

- [QSGW](skills/qsgw/SKILL.md) covers full Vxc, Hartree and velocity inputs,
  iteration checks, direct bands and restart.
- [cRPA](skills/crpa/SKILL.md) walks through orbital analysis, the response
  and projection windows, standalone screening and U alongside GW.

Both presets are starting points. Complete the task-specific choices and
file checks in the guide before launching. The generic `validate_case` task
selector accepts GW and RPA only.

For periodic ABACUS exports, add `--otf-eps-cut 1e-5` to select
[crystal-adaptive 2c-LRI auxiliary functions](skills/abacus-librpa-abfs-orbital/SKILL.md#crystal-adaptive-2c-lri).
Keep the physical NAOs. Use `verify_librpa_input.py --otf-input` with the
RI-producing INPUT to check the auxiliary space for GW, QSGW or cRPA.

Each route leaf has a minimal preset, `skills/oh-my-librpa/presets/<leaf>.yml`:
only the `librpa.in` and ABACUS INPUT keys that differ from the template, each
with its reason and the LibRPA parameter block it belongs to.
`materialize_gw_template.sh --leaf <leaf>` applies it.

## Aligned with the LibRPA driver

`oml_mcp/librpa_keys/` holds the input-key vocabulary of the target LibRPA
revision (`scripts/extract_librpa_keys.py` regenerates it from a checkout).
`tests/test_librpa_key_vocabulary.py` fails when a template, preset, card or
checker carries a key the driver no longer reads; the driver ignores unknown
keys and aborts on removed ones. `tests/fixtures/librpa_regression_inputs.json`
snapshots LibRPA's own regression inputs, and the audit must accept them.

## Quick start

```bash
git clone https://github.com/AroundPeking/oh-my-LibRPA.git
cd oh-my-LibRPA
bash scripts/install_codex_plugin.sh          # Python environment + skills
```

The optional read-only MCP server exposes the validators as ten tools
(`validate_case`, `plan_case`, `ingest_case`, `inspect_profile`, `inspect_reader_v1`,
`run_diagnostic_battery`, `score_run_steps`, `inspect_coulomb_matrix`,
`inspect_grid_coulomb_consistency`, `inspect_sternheimer_comparison`):

```bash
codex mcp add oh-my-librpa-mcp-test -- "$PWD/bin/oh-my-librpa-mcp"
```

The Python validators behind those tools are what `check_consistency.sh` and the
skills use; the server itself is optional. Full install flow, including the
OpenClaw installer and Windows notes: [`docs/guide/installation.md`](docs/guide/installation.md).

Then validate the install:

```bash
.venv/bin/python -m pytest tests -q
bash scripts/self_test.sh --workspace "$PWD"
```

## What the skills enforce

- Reader v1 handoff everywhere; symmetry read from `stru_out`, no legacy sidecars.
- A fresh run directory per case; inputs materialized from the route template,
  never from memory or an old run.
- `bash "$S/scripts/check_consistency.sh" <case_dir>` plus `validate_case`, zero
  FAIL before any `sbatch`; `intake_preflight.sh` and the duplicate-job check
  before submission.
- Each stage judged by written success criteria, not by a finished job.
- Every RUN reply ends with an OML compliance block listing the six gates.

## Registered profiles (records, not defaults)

New calculations target the latest `master_ghj`; the registered profiles are
audited revisions kept for reproduction and for the evidence they record.

| Profile | What it records |
|---|---|
| `abacus-master-ghj-librpa-0.7.0-pyatb-headwing-2026-08` | the 0.3.1 compatibility profile |
| `abacus-librpa-2026-08-30-v2`, `-v3` | the admission harness; v3 the Sternheimer handoff (`v1_sternheimer_coulomb_iq_*`) |
| `abacus-librpa-2026-09-03-v4`, `2026-09-06-v5`, `-v6` | the periodic 3D GW series (v6 ABACUS revision `1648a8a344427ae1b6394912bf677c4a20e053f2`); periodic 3D GW `EXPERIMENTAL` at L3, `TESTABLE`, not promoted automatically |
| `abacus-librpa-2026-09-02-strict2d-sos-rpa-v1` | the `strict_2d_sos_rpa` replay as `TESTABLE` |
| `abacus-librpa-2026-09-03-strict2d-sos-rpa-v2` | the reviewed production replay |
| `abacus-librpa-2026-09-29-strict2d-sos-rpa-v3` | the same protocol on the `master_ghj` stack |

The strict-2D SOS-RPA route is the one RPA exception with its own profile:
`abacus-librpa-2026-09-02-strict2d-sos-rpa-v1` with the admission manifest
`df-dcu-strict2d-sos-rpa-2026-09-02-v1` is a LibRPA-only replay of a validated
reader-v1 / full-2D-Ewald producer (`nfreq=16`, qavg head/wing, no ABACUS or PyATB
rerun). Its N=8/10/12/16 series validates the function and numerics but does not
establish a stable asymptotic k-point convergence law. For production, profile
`abacus-librpa-2026-09-03-strict2d-sos-rpa-v2` with benchmark
`strict2d-sos-rpa-mos2-qavg-v1` is `ENABLED` under a reference-bounded four-mesh
acceptance rule; it makes no asymptotic exponent claim and is not strict-2D GW
acceptance. Details: `skills/rpa-total/SKILL.md` and
`docs/live-benchmarks/2026-09-02-df-dcu-strict2d-sos-rpa.md`.

## Repository layout

```text
oh-my-librpa/
|-- skills/
|   |-- oh-my-librpa/          entry: gates, defaults, routing; references/, rules/cards/, scripts/, templates/, assets/
|   |-- gw-* rpa-* bse         route leaves
|   `-- abacus-* librpa-* ...  tools
|-- oml_mcp/                   validators, planner, intake, diagnostics (Python); server.py = the read-only MCP server
|-- scripts/                   check_consistency.sh, intake_preflight.sh, materialize_gw_template.sh, self_test.sh, ...
|-- profiles/                  registered profile records
|-- registry/host-profiles/    server environment profile examples
|-- rules/cards/               mirror of the entry's rule cards
|-- templates/abacus-librpa-gw/  route templates (mirror of the entry's)
|-- bin/oh-my-librpa-mcp       MCP launcher
|-- tests/
`-- docs/guide/                installation, chat guidance, FHI-aims QSGW, NAO band unfolding
```

## Documentation

| Page | What it is for |
|---|---|
| [`docs/guide/installation.md`](docs/guide/installation.md) | Install flow for agents and humans |
| [`docs/guide/chat-guidance.md`](docs/guide/chat-guidance.md) | What to say, what the agent should ask |
| [`docs/guide/fhi-aims-librpa-qsgw.md`](docs/guide/fhi-aims-librpa-qsgw.md) | FHI-aims + LibRPA QSGW/G0W0 supplement |
| [`docs/guide/nao-band-unfolding.md`](docs/guide/nao-band-unfolding.md) | Cutoff-free primitive/supercell band comparisons |
| `skills/oh-my-librpa/references/` | Long-form protocol: run-protocol, gw-route, rpa-route, bse-route, the producers, librpa-shared |

## Design principles

- Chat-first: the user describes the system and the intent; the agent picks the leaf.
- Experience-driven: every rule in a skill has a measured failure behind it, and
  lands in both the skill text and a machine check.
- Route-aware: an atom, a supercell, a 2D insulator and a 3D metal are not the
  same workflow.
- Bounded: validation, scheduler state and scientific validity stay separate.
