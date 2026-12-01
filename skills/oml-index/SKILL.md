---
name: oml-index
description: "INDEX for OML (oh-my-librpa): look up the system you want to calculate (bulk semiconductor, monolayer, metal, supercell, atom or molecule; GW, RPA, cRPA, QSGW, BSE; ABACUS or FHI-aims) and get the one route leaf to load, plus the producer page and the tools for the situation. Load it first when only the system is known, then load oh-my-librpa and that leaf. It only routes; it sets no rules."
---

# OML index: system → skill

This page only routes. Find the row, then load `oh-my-librpa` and the one leaf it names. `$S` = the directory of `oh-my-librpa`. `materialize_gw_template.sh --leaf <leaf>` applies the leaf's preset (`$S/presets/<leaf>.yml`).

## 1. By quantity

| You want | Route |
|---|---|
| GW quasiparticle band, gap, self-energy | §2 |
| RPA correlation energy | `rpa-total` |
| RPA dissociation energy by Delta-Sternheimer | `rpa-delta-st-atom` / `-molecule` / `-solid` (§2 does not split atoms and molecules for GW; Delta-ST does) |
| cRPA effective interaction | `crpa`, on top of the system's GW leaf |
| QSGW | `qsgw`, on top of the system's GW leaf |
| Excitons (BSE) | `bse`, after the system's GW leaf |
| EXX band, Hartree AO operator | LibRPA tasks `exx`, `hartree`; OML has no leaf for them yet |

## 2. GW: by system

| System | Examples | Leaf | Materialize (`--system-type` `--leaf`) |
|---|---|---|---|
| isolated atom or molecule in a vacuum box | H2O, H2, Li atom | `gw-atom-molecule` | `molecule` `gw-atom-molecule` |
| large 3D cell, sparse k-mesh | 64-atom Si with k 3x3x3 | `gw-supercell-3d` | `solid` `gw-supercell-3d` |
| large sheet or slab, sparse in-plane k | | `gw-supercell-2d` | `2D` `gw-supercell-2d` |
| bulk semiconductor or insulator | Si, GaAs, BN, MgO, diamond, AlSb | `gw-solid-insulator-3d` | `solid` `gw-solid-insulator-3d` |
| monolayer or slab with a gap | MoS2, WS2, hBN monolayer | `gw-solid-insulator-2d` | `2D` `gw-solid-insulator-2d` |
| bulk metal | Na, Mg, Al, beta-Sn | `gw-solid-metal-3d` | `solid` `gw-solid-metal-3d` |
| gapless sheet | graphene, monolayer Ga, doped MoS2 | `gw-solid-metal-2d` | `2D` `gw-solid-metal-2d` |

How to classify: insulator versus metal is the PBE gap alone (gap > 0 insulator, gap = 0 metal; a doped sheet is a metal). A supercell is a large cell with a sparse k-mesh; it takes the ordinary cell's contract plus the full-BZ head/wing (`option_dielect_func = 53`, 3D only). A 2D system is periodic in two directions with vacuum in the third.

## 3. GW: modifiers on any leaf

| Situation | What changes |
|---|---|
| PBE gap = 0 | the metal contract: fd smearing with the sparse-IR beta of the same temperature, `rpa_out_vel 1`, square MPI grid, `n_params_anacon = -1` and a regularized replay |
| SOC or noncollinear | `nspin = 4`, spatial symmetry off unless that combination has separate evidence |
| magnetic collinear | `nspin = 2`, both spin channels consistent end to end |
| symmetry requested or `stru_out` symmetry-enabled | `symmetry 1` in SCF, `-1` elsewhere; `use_symmetry_exx/gw = t`; never with SOC |
| shrink | ABACUS side and LibRPA side synchronized; on by default for periodic GW, off for the molecule route |
| velocity source | `option_velocity = native` from `H(R)`, `S(R)`, `r(R)`; the PyATB bundle only when the producer cannot write them |
| an indefinite or cutoff-sensitive 2D Coulomb matrix | `gw-solid-insulator-2d/references/direct-coulomb.md` |

## 4. Producer code

| Mean field from | Page | LibRPA |
|---|---|---|
| ABACUS (this fork, reader v1) | `$S/references/producer-abacus.md` | `input_preset = abacus-legacy` plus the `v1_*` prefixes |
| FHI-aims | `$S/references/producer-fhi-aims.md` (`fhi-aims-g0w0-band.md`, `fhi-aims-qsgw.md`) | the driver default |

The leaf never changes with the producer: after the output files every case follows `$S/references/librpa-shared.md`.

## 5. Tools by situation

| Situation | Skill |
|---|---|
| a run failed, aborted, or gives wrong numbers | `abacus-librpa-debug` |
| SCF does not converge | `abacus-scf-convergence` |
| pseudopotential or orbital choice, PBE versus all-electron head | `abacus-pp-pbe-head-screening`; `.abfs` `abacus-librpa-abfs-orbital`; `.orb` `siab-generate-orbitals` |
| build ABACUS, LibRPA, FHI-aims or PyATB on a server | `gw-toolchain`, `fhi-aims-build` |
| MPI, OpenMP, MKL layout | `librpa-openmp-mkl-threading` |
| which build or profile record applies | `abacus-librpa-version-guard` |
| archive an accepted result | `librpa-database-intake` |
| review a LibRPA pull request | `librpa-pr-review` |
| size a Delta-Sternheimer campaign | `abacus-delta-st-efficient-production` |

## 6. Adjacent skills (not OML)

| Need | Skill |
|---|---|
| unfold supercell bands to the primitive cell | `nao-band-unfold` |
| submit or collect on M9; other clusters | `ghj-m9-remote`; `research-hpc-orchestrator` |
| GW, RPA and LRI formulas | `ren-gw-notation` |
| change LibRPA source | `developing-librpa` |
| research notes and writing | `aitp-memory`, `aitp-research`, `aitp-writing` |
| SIAB SOC orbitals | `ghj-siab-soc-orbital-regeneration` |
