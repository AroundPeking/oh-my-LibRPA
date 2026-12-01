---
name: abacus-librpa-version-guard
description: Tool, not a route. Sub-route of `oh-my-librpa` (load that entry first). Use before executing or interpreting an ABACUS+LibRPA calculation, to pin and record its versions (branch or commit, by default the latest master_ghj; executable SHA-256; reader contract) and to tell a reproduction on a recorded OML profile from current work.
---

# ABACUS+LibRPA Version Guard

> **Entry point:** this is a sub-route of `oh-my-librpa`. Load
> `oh-my-librpa` first — it fixes the version profile, PP/NAO/ABFS identity,
> k-mesh and spin/symmetry contract that this file assumes. If you arrived
> here without loading it, go back and load it before acting.

Use this gate before remote execution or interpretation.

**Current default (user decision, restated 2026-11-30): new work runs on the
latest `master_ghj` of both ABACUS and LibRPA** —
`AroundPeking/abacus-develop:master_ghj` and `AroundPeking/LibRPA:master_ghj` —
unless the user names another branch, commit, or profile. On the server, fetch
first, then record the commit each tree is at and the SHA-256 of the
executables that run; the procedure is Gate 1 of `oh-my-librpa`. A registered
profile for current `master_ghj` is not expected, so "no registered profile
matches" is an expected line, not a blocker. What blocks is an unknown,
unrecorded, or different build. For a reproduction, call OML MCP
`inspect_profile` with the profile ID and compare exact source revisions and
executable hashes on the server; the profiles below serve that purpose and the
evidence they record.

## Profiles

| Profile | ABACUS | LibRPA | Scope |
|---|---|---|---|
| `abacus-master-ghj-librpa-0.7.0-pyatb-headwing-2026-08` | `3efad9ed5ca066aee1d1b2214e43f92a2d2a567e` | `dd169fa11fa920d580d4f39dc11e218a7f17f7b5` | enabled non-SOC 3D GW; strict-2D blocked |
| `abacus-librpa-2026-08-30-v2` | `641caa554b44c4db2743603e9c75c96379901d7c` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` | immutable historical admission |
| `abacus-librpa-2026-08-30-v3` | `81ff5f33995e7a545c2b9cb4f1a74490a74ecb4a` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` | corrected Sternheimer admission |
| `abacus-librpa-2026-09-03-v4` | `1648a8a344427ae1b6394912bf677c4a20e053f2` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` | immutable pre-screening-pass profile |
| `abacus-librpa-2026-09-06-v5` | `1648a8a344427ae1b6394912bf677c4a20e053f2` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` | immutable pre-symmetry-control profile |
| `abacus-librpa-2026-09-06-v6` | `1648a8a344427ae1b6394912bf677c4a20e053f2` | `7e40c5bbf735a78aa15fa589ca2468fec2e2427b` | recorded baseline; periodic 3D GW EXPERIMENTAL at L3 |
| `abacus-librpa-2026-09-02-strict2d-sos-rpa-v1` | `0e3bedae4d6fafe19ce176aa7a2e1ca5c842fa43` replay only | `c87103df00b772ddbfc21597884c2787cf685037` | `strict_2d_sos_rpa`, TESTABLE LibRPA-only qavg replay |
| `abacus-librpa-2026-09-03-strict2d-sos-rpa-v2` | `0e3bedae4d6fafe19ce176aa7a2e1ca5c842fa43` replay only | `c87103df00b772ddbfc21597884c2787cf685037` | `strict_2d_sos_rpa`, ENABLED reference-bounded replay |
| `abacus-librpa-2026-09-29-strict2d-sos-rpa-v3` | `27793bba810b2c5bc0492a778647fd48923899b8` | `1c52e91736359ac02812baef803055af3e6f1a7e` | recorded strict-2D RPA producer protocol, TESTABLE |

All use PyATB `9fb9028c59b1dbaf9cf66965280961fc2225d9eb` where required. V2/v3/v4/v5/v6 register
`periodic_3d_gw`, `strict_2d_gw`, `molecular_delta_st_rpa`, and
`solid_delta_st_rpa` as admission routes. In v6, only periodic 3D GW is
`EXPERIMENTAL`; none is `ENABLED`. Among these profiles v6 is the one to name
when the user asks for a recorded baseline; by default new work follows the
current default above. Keep v5, v4, and
v2 historical and use v3 only for the dedicated Sternheimer metric absent from
current ABACUS master. Promotion requires reviewed L3 evidence for
`EXPERIMENTAL` and L4 scientific acceptance for production.

The strict-2D SOS-RPA profile requires executable SHA-256
`0ca485dde5833dd190709c59d4689c263c2344041f2c71be4bc33c7e0b5da3c9`,
reader-v1 full 2D Ewald, `librpa_2d_coulomb_head.dat`, `nfreq=16`, and
`rpa_headwing_mode=qavg` with no `head_only`. It permits no ABACUS/PyATB rerun;
existing full-grid PyATB data are consumed read-only.

The v2 strict-2D SOS-RPA profile is bound to benchmark
`strict2d-sos-rpa-mos2-qavg-v1`. Its reference-bounded acceptance records
operational k-mesh convergence for the exact MoS2 definition, makes no
asymptotic exponent claim, and is not strict-2D GW acceptance.

The v3 strict-2D SOS-RPA profile is source-matched rather than an immutable
replay. It requires `OUT.librpa/librpa_2d_coulomb_head.txt`, permits an
ABACUS producer run, and uses the ABACUS velocity matrix directly
(`use_pyatb=f`). It is not a production convergence or strict-2D GW claim.

## Hard Gates

1. Record the exact source commits, or the profile ID of a reproduction; branch names are insufficient.
2. Verify ABACUS/LibRPA revisions and PyATB for head/wing work.
3. Hash actual executables; source identity alone is insufficient.
4. Require clean source trees at the recorded commits, or record a feature-branch exception with reason and contract.
5. Block unknown identities and builds that differ from the recorded commits. Label old outputs as reproductions.
6. Separate process, numerical, and scientific status.

## Data Contract

- Explicitly use reader v1: ABACUS `out_librpa_reader_version 1`; LibRPA
  `version_coul_reader 1` and `version_lri_reader 1`.
- For v3 `task = sternheimer_rpa`, set
  `prefix_coul_full = v1_sternheimer_coulomb_iq_`. Ordinary
  `v1_coulomb_full_iq_` is diagnostic only and cannot replace it.
- The recorded v4/v5/v6 periodic 3D GW inputs set `tfgrids_type = minimax`,
  `n_params_anacon = 6`, `option_qpe_solver = 0`, and
  `use_qpe_adaptive_damp = f`, and their convergence ladder started at
  `nfreq = 24` (compared with `32`). New work takes its defaults from
  `oh-my-librpa`, not from these profiles.
- V5 records the BN screening pair `12x12x12 -> 14x14x14` as passing at
  `0.03279 eV` statewise and `0.02590 eV` gap change. It remains an L3
  material-specific result and does not authorize unattended production.
- V6 additionally records the BN `4x4x4`, no-head/wing
  `8-q symmetry -> 64-q full-q` comparison as `PASS_REFERENCE_BOUNDED` at
  `0.0001 eV`. Its complete 78-state maximum difference is `1e-5 eV`.
  This does not close empty-state, NAO, ABFS, transfer, or physical-reference
  gates, so aggregate scientific acceptance remains `NOT_EVALUATED`.
- Legacy requires an explicit profile. Never infer it from source default `-1`.
- Symmetry comes from `stru_out`; LibRPA rebuilds rotations. Copy no legacy sidecars.
- Strict-2D uses full Ewald plus analytic Gamma head/wing;
  `direct_mixed_fourier` is diagnostic only.

## Evidence

Record host/run/job, profile and revisions, absolute executable paths and
SHA-256, source HEAD/clean status, PyATB hash when used, reader/symmetry
contract, input-manifest digest, and immutable receipt. Prefer hashes over
timestamps. Unknown or dirty identity blocks new parameter-sensitive claims.

## Output Block

Before a real run or when reporting a finished calculation, include:

```text
Execution: server=<host>, local_compute=no
Profile: <profile-id, or none for current master_ghj>
ABACUS pinned: <ref> <sha>
LibRPA pinned: <ref> <sha>
PyATB pinned: <ref> <sha-or-not-used>
ABACUS build: <sha256> <path>
LibRPA build: <sha256> <path>
PyATB extension: <sha256-or-not-used> <path-or-not-used>
Reader contract: v1 | explicit-legacy
Sternheimer Coulomb: dedicated-v1 | not-used
Symmetry source: stru_out
Version verdict: match | mismatch-blocked | feature-branch-exception | unknown-blocked
Route status: BLOCKED | TESTABLE | EXPERIMENTAL | ENABLED
```
