---
name: rpa-delta-st-atom
description: "RPA › Delta-Sternheimer › 原子. Sub-route of `oh-my-librpa` (load that entry first) for the atomic fragments of a molecular Delta-Sternheimer dissociation energy: the molecule leaf's ladder applied to each atom, integer occupations and the intended multiplicity in the pre-gate, per-atom 0.1 kcal/mol acceptance. Molecules go to rpa-delta-st-molecule, periodic solids to rpa-delta-st-solid."
---

# RPA › Delta-Sternheimer › 原子

> Sub-route of `oh-my-librpa`: load the entry first — it fixes the version, the basis, and the six gates this leaf assumes.

## When

An isolated atom that enters $D_c=\sum_X n_X E_c(X)-E_c(\mathrm{molecule})$. Atoms and molecules are separate leaves here, unlike GW, because the atom carries its own occupation and multiplicity checks.

## What is fixed here

- The numerical ladder of `rpa-delta-st-molecule`, applied to the atom alone with the same settings the molecule uses: one box-scan at fixed $h=L/N$, one minimax grid per `nfreq` reused byte-for-byte by the molecule and every atom, the same PCA threshold and on-site preorthogonalization, the same real-space grid ladder. Change one variable at a time; freeze it once it passes.
- The cheap pre-gate is atomic: a converged PBE SCF with integer occupations and the intended multiplicity, compared against a same-pseudopotential PW calculation or the next NAO hierarchy for the atom separately. A large molecule/atom imbalance is an occupied-orbital or PP/NAO transferability problem, not a Delta-ST, PCA or LibRPA error.
- The stop rule is per atom: every absolute $E_c$ of every distinct atom must pass 0.1 kcal/mol between adjacent points, not only $D_c$.

## Protocol

Follow `rpa-delta-st-molecule` end to end; its `references/` are the protocol for this leaf as well (`parameter-contract.md`, `pregate-and-acceptance-gate.md`, `convergence-order.md`, `reporting-sos-reuse.md`).
