# GW on metals: the 3D contract and what 2D adds

Moved verbatim from `oh-my-librpa/references/run-protocol.md` (Metals) on 2026-12-01. The enumerated failure signatures and acceptance gates are the entry's cards `metal-gw.yml` and `metal-headwing-velocity.yml`; the per-branch contract is `gw-system-branches.yml` (`gw-metal-solid-branch-303`, `gw-metal-2d-branch-304`). Supercells of either dimension add `option_dielect_func = 53` (`gw-supercell-3d`, `gw-supercell-2d`).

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

