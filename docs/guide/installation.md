# Installation

## Skills lane and MCP server

- The **stable skills lane** is `oh-my-librpa`: the entry skill plus its route
  leaves. It preserves the reviewed workflows used by existing GW, RPA and BSE
  tasks, including collinear `nspin=2`, SOC, molecular, supercell, 2D and
  historical reproductions. It does not need the MCP server.
- The optional MCP server `oh-my-librpa-mcp-test` exposes OML's read-only
  validators as tools. It never writes, submits or deletes anything.

Renaming or restarting the MCP must not cancel, resubmit, or modify existing
scheduler jobs and run directories.

## Python environment and Codex plugin

Clone the repository and create its isolated Python environment:

```bash
git clone https://github.com/AroundPeking/oh-my-LibRPA.git
cd oh-my-LibRPA
bash scripts/install_codex_plugin.sh
```

Register the MCP server from the repository root (optional):

```bash
codex mcp add oh-my-librpa-mcp-test -- "$PWD/bin/oh-my-librpa-mcp"
codex mcp get oh-my-librpa-mcp-test
```

Start a new Codex task after registration. To replace an existing registration after moving the repository, run:

```bash
codex mcp remove oh-my-librpa-mcp-test
codex mcp add oh-my-librpa-mcp-test -- "$PWD/bin/oh-my-librpa-mcp"
```

Do not register the server as `oh-my-librpa`: that name belongs to the entry skill.

The Codex plugin bundle is described by `.codex-plugin/plugin.json` and `.mcp.json`.

### MCP tools

10 MCP tools, all read-only:

| Tool | Purpose |
|---|---|
| `inspect_profile` | Report a registered ABACUS / LibRPA / PyATB revision record |
| `ingest_case` | Classify a local case and fingerprint every input or artifact |
| `plan_case` | Select the read-only GW or RPA stage graph for a case |
| `validate_case` | Run every static gate on an ABACUS + LibRPA case |
| `inspect_reader_v1` | Validate a reader-v1 eigenvector, velocity or head/wing directory |
| `run_diagnostic_battery` | Per-stage output gates, Coulomb PSD/Hermitian, `nbands == nbasis`, finiteness, known-issue remediation |
| `score_run_steps` | Attribute the diagnostic gates to the step where the work happened |
| `inspect_coulomb_matrix` | Hermiticity and positive-semidefiniteness of every reader-v1 Coulomb block |
| `inspect_grid_coulomb_consistency` | The Sternheimer Coulomb v1 metric against grid and reader metrics |
| `inspect_sternheimer_comparison` | One Delta-ST response family with its Coulomb v1 metric |

The Python validators behind these tools (`oml_mcp.validators`, `check_consistency.sh`)
are what the skills call; the server is a convenience wrapper around them.

## Registered profiles

New calculations target the latest `master_ghj` of ABACUS and LibRPA, as gate 1 of
the `oh-my-librpa` skill requires. The profiles in this section are the
registered, audited revisions that reproductions use. Among them the current
admission profile is `profiles/abacus-librpa-pyatb-2026-09-v6.json`, profile ID
`abacus-librpa-2026-09-06-v6`:

| Component | Ref | Audited revision |
| --- | --- | --- |
| ABACUS | `AroundPeking/abacus-develop:master_ghj` | `1648a8a344427ae1b6394912bf677c4a20e053f2` |
| LibRPA | `AroundPeking/LibRPA:master_ghj` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` |
| PyATB | `AroundPeking/pyatb:enable_head_wing` | `9fb9028c59b1dbaf9cf66965280961fc2225d9eb` |

Periodic 3D GW is `EXPERIMENTAL` at L3 and fixes `tfgrids_type=minimax`,
`n_params_anacon=6`, `option_qpe_solver=0`, and `use_qpe_adaptive_damp=f`. The
route is not promoted automatically. The immutable profile
`abacus-librpa-2026-09-06-v5` records the state before the symmetry/full-q pass,
and `abacus-librpa-2026-09-03-v4` records the state before the screening-grid
pass. The legacy 0.3.1 profile
`abacus-master-ghj-librpa-0.7.0-pyatb-headwing-2026-08` remains registered for
explicit reproduction.

The historical admission harness is pinned separately in
`profiles/abacus-librpa-pyatb-2026-08-v2.json`, profile ID
`abacus-librpa-2026-08-30-v2` (ABACUS `641caa554b44c4db2743603e9c75c96379901d7c`).
The corrected Sternheimer handoff is pinned in
`profiles/abacus-librpa-pyatb-2026-08-v3.json`, profile ID
`abacus-librpa-2026-08-30-v3`. It uses ABACUS revision
`81ff5f33995e7a545c2b9cb4f1a74490a74ecb4a`, requires
`v1_sternheimer_coulomb_iq_*`, and configures LibRPA with
`prefix_coul_full = v1_sternheimer_coulomb_iq_`. Ordinary
`v1_coulomb_full_iq_*` matrices are diagnostic only for this route.

The periodic 3D GW, strict-2D GW, molecular Delta-ST RPA, and solid Delta-ST
RPA capabilities in v2 and v3 are `TESTABLE`; v4, v5, and v6 keep all except periodic 3D
GW `TESTABLE`. No profile is promoted automatically.

The df_dcu profile `abacus-librpa-2026-09-02-strict2d-sos-rpa-v1` with the admission
manifest `df-dcu-strict2d-sos-rpa-2026-09-02-v1` adds the independent
`strict_2d_sos_rpa` route as `TESTABLE`. It is a LibRPA-only replay of a
validated reader-v1/full-2D-Ewald producer, fixes `nfreq=16` and qavg
head/wing, and prohibits ABACUS/PyATB reruns. Its N=8/10/12/16 series validates
the function and numerics, but does not establish a stable asymptotic k-point
convergence law.

Profile `abacus-librpa-2026-09-03-strict2d-sos-rpa-v2` is the reviewed L4
promotion for this exact replay. Benchmark `strict2d-sos-rpa-mos2-qavg-v1`
marks it `ENABLED` under a reference-bounded four-mesh acceptance rule. The
rule requires the documented energies, Gamma area scaling, N=12 to N=16
endpoint change, fit residual, extrapolation span, and finite-q control within
their registered tolerances. It makes no asymptotic exponent claim and is not
strict-2D GW acceptance.

All profiles explicitly use reader-v1 in OML workflows:

- ABACUS: `out_librpa_reader_version 1`
- LibRPA: `version_coul_reader 1` and `version_lri_reader 1`
- mean-field files: `prefix_eigvecs_scf = KS_eigenvector` and `fn_eigocc_scf = band_out`
- GW-only files: `prefix_coul_cut = v1_coulomb_cut_iq_` and `fn_vxc_scf = vxc_out`
- LibRPA GW task: `g0w0`; `g0w0_band` is accepted only as a deprecated compatibility alias
- symmetry keys: `use_symmetry_exx`, `use_symmetry_gw`, and `use_symmetry_rpa`
- symmetry metadata: read from `stru_out`; no legacy symmetry sidecars are copied
- velocity: `option_velocity = native` from `H(R)`, `S(R)`, `r(R)` when the producer wrote them; otherwise the PyATB handoff `input_dir/pyatb_librpa_df` on the full regular k grid
- atoms, molecules and supercells: `option_dielect_func = 53` with `replace_w_head = t`; ordinary cells `3`

### Refresh the source audit

Clone or update the three exact refs, then run:

```bash
.venv/bin/python scripts/audit_upstream_contract.py \
  --abacus /path/to/abacus-develop \
  --librpa /path/to/LibRPA \
  --pyatb /path/to/pyatb
```

Do not update the profile SHAs or parameter contract unless this audit and the complete test suite pass against the intended source revisions.

## Legacy Skills Installer

The following path remains for OpenClaw-compatible skills and the existing execution scripts.

### For Humans

Copy this prompt to your AI agent:

```text
Install and configure oh-my-LibRPA by following:
https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/docs/guide/installation.md
```

Or run one command:

```bash
curl -fsSL https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/install.sh | bash
```

To update later without repeating workspace setup, run:

```bash
~/.openclaw/workspace/oh-my-librpa/update.sh
```

If you want an AI to handle the update on Windows, give it this one-line prompt:

```text
On Windows, use Git Bash instead of WSL, and follow: https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/docs/guide/windows-git-bash.md
```

Or fetch the latest updater directly:

```bash
curl -fsSL https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/update.sh | bash
```

After installation, users only need natural-language chat (no CLI memorization).

If installation is triggered from inside an active OpenClaw chat, the installer keeps the conversation alive by deferring the gateway restart and printing the manual restart command.

### For LLM Agents

Fetch this guide via shell (do not summarize away actionable details):

```bash
curl -fsSL https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/docs/guide/installation.md
```

Then run installer:

```bash
curl -fsSL https://raw.githubusercontent.com/AroundPeking/oh-my-LibRPA/main/install.sh | bash
```

If repository is local (development mode), run:

```bash
cd ~/code/oh-my-librpa
bash install.sh
```

On Windows / Git Bash, prefer setting the workspace explicitly if OpenClaw workspace detection is uncertain:

```bash
OH_MY_LIBRPA_WORKSPACE="$HOME/.openclaw/workspace" bash install.sh
```

### What the Legacy Installer Does

- Detect OpenClaw workspace from `OH_MY_LIBRPA_WORKSPACE`, then `OPENCLAW_WORKSPACE`, then `~/.openclaw/openclaw.json`, and finally fall back to `~/.openclaw/workspace`
- Install skills into `<workspace>/skills/`
- Install rules/templates/docs/scripts into `<workspace>/oh-my-librpa/`
- Copy `install.sh` and `update.sh` into `<workspace>/oh-my-librpa/` for future maintenance
- Prefer `rsync` for copying, but fall back to `cp -R` when `rsync` is unavailable
- Write `install-state.env` so future updates know the last source, repo, branch, and workspace
- Make shipped shell scripts executable
- Run a local post-install self-test for the installed skills, scripts, metadata, and log-writing path
- Restart gateway in a normal shell install; defer the restart when launched from an active OpenClaw conversation

If you want to control restart behavior explicitly:

```bash
OH_MY_LIBRPA_RESTART_MODE=immediate bash install.sh
OH_MY_LIBRPA_RESTART_MODE=defer bash install.sh
OH_MY_LIBRPA_RESTART_MODE=skip bash install.sh
```

You can rerun the validation manually after installation:

```bash
~/.openclaw/workspace/oh-my-librpa/scripts/self_test.sh
```

## Validation

Validate from the repository root:

```bash
.venv/bin/python -m pytest tests -q
bash scripts/self_test.sh --workspace "$PWD"
```

Then test from a new task:

- `Inspect the registered OML profiles.`
- `Ingest this calculation directory and report mixed ownership or missing inputs.`
- `Validate this periodic GW case at the pre-LibRPA gate.`
- `Inspect this reader-v1 velocity directory.`

After that, test by chat only:

- `Help me run GW for Si with a conservative setup first.`
- `This is a molecule in a box. Prepare inputs with the atom-molecule route.`
- `This is a 64-atom supercell; run GW on it.`
- `This monolayer is a metal according to PBE. Prepare the GW inputs.`
- `How do we fix this error? Give me the minimal repair action based on experience.`

Expected behavior:

- AI loads `oh-my-librpa` first, then exactly one route leaf chosen by the tree (`gw-*`, `rpa-*`, `bse`)
- AI does not treat `geometry.in` by itself as an FHI-aims marker; ambiguous bundles keep the ABACUS-first behavior until stronger ownership evidence appears
- AI starts with intake/preflight and tells the user what is missing before execution
- AI applies curated experience rules and explains why
- AI enforces run-safety constraints (new directory, no overwrite, static checks before submission)
