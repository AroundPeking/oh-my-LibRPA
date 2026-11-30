# Molecular Delta-ST: quantity, definitions, and companion skills

The protocol statement, the companion skills, and how to state which quantity is reported.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

Use one controlled protocol for every molecule and all atomic fragments. Treat solver completion, numerical convergence, and agreement with a reference as three separate conclusions.

Before submitting work, also apply:

- `research-hpc-orchestrator` for duplicate prevention, queue choice, provenance, and result collection;
- `abacus-delta-st-efficient-production` for measured equation-throughput sizing and the 24-hour gate;
- `abacus-librpa-version-guard` for the accepted ABACUS/LibRPA build contract;
- `ghj-aitp-tex-research-note` when recording the campaign in the project TeX document.

Read [references/parameter-contract.md](references/parameter-contract.md) before writing INPUT, Slurm, or LibRPA files.

## Define The Quantity First

For a molecule containing $n_A,n_B,\ldots$ atoms, define the correlation contribution to dissociation as

\[
D_c=\sum_X n_X E_c(X)-E_c(\mathrm{molecule}).
\]

Use $627.5094740631$ kcal/mol per Ha. State whether the reported value is:

- correlation-only $D_c$;
- zero-order/exchange contribution;
- total RPA@PBE dissociation energy;
- an SOS or Delta-ST result;
- an all-electron, frozen-core, or pseudopotential result.

Never compare unlike definitions or call cancellation in $D_c$ convergence of the absolute energies.
