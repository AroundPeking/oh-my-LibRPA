# Molecular Delta-ST: isolated RI coupling

The full coupling rules and the validated build history.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Isolated RI Coupling

The producer supplies complete serial V and localized-RI Cs. Export the Hartree AO tensor with the repository's `tools/molecular_sternheimer/export_ao_potentials.py`; require complete pair coverage, correct AO/ABFS order, Gamma identity, finite Hermitian matrices and archived hashes. Set `sternheimer_ao_potential_file` to that immutable tensor. Never analyze a multi-rank response's local V shard.

The AO right source and conjugated left contraction use the same RI vertices, while Q-space is solved again with the sampled isolated perturbation. Outside the radial table, continue the potential from the actual finalized auxiliary charge's multipole moment, not its final tabulated potential value. Compact charge does not imply zero multipole moment. Do not force all tails to zero because some rotated channels have zero moments.

Require `analytic_ao_contract rhs_and_left_projection`, `analytic_ao_qspace re_solved_grid_rhs`, `analytic_ao_residual hybrid_ao_qspace_equations`, sampled AO Gram eigenvalue ratio >= 1e-8, and the charge-moment tail audit. This residual validates the mixed AO/grid equations, not pure-grid or continuum equivalence. Do not replace an SOS contribution after solving the old equation.

Until separately validated, reject rotated/moment-split/shrunken or external-plus-product mixed ABFS, SIAB, forces and periodic q output in this route. Use a product-only PCA basis, or external-only ABFS with `exx_pca_threshold >= 1`. Reject the old experimental analytic-AO/tail environment switches. Ordinary SOS and periodic response retain their existing paths; changing them requires their own controlled tests.

Implementation merged to `master_ghj` as `1dc96f149927915ce15ac30e9633d89c4c0ed73f`. Final remote build 3267969, binary SHA256 `e06c37bfd706bb4a835c826679eda6b5674455c6add75a646641943332ce15b7`, passed seven focused native tests and H2 guard pilot 3268100. Earlier same-equation build 3267624, binary SHA256 `b32e9459ddc65dae9274bf6368292bb039a7553a80893b2aba7b1e4df83058f0`, completed H2/H full32 and Li2/GTH-N2 single-frequency comparisons within 1e-7 Ha of the endpoint-tail control; active jobs retained that immutable binary. The final guard pilot changed H2 single-frequency energies by less than 5e-17 Ha. This is not a basis/box convergence certificate for a new molecule. Record the current source commit and binary hash before each campaign, rather than blindly reusing this historical artifact.
