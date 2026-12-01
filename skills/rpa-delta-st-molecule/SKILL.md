---
name: rpa-delta-st-molecule
description: RPA › Delta-Sternheimer › 分子. Sub-route of `oh-my-librpa` (load that entry first). Use when preparing, running, auditing, or documenting ABACUS Delta-Sternheimer plus LibRPA calculations for isolated molecules and their spin-polarized atomic fragments, including box-size, GreenX frequency, auxiliary-basis PCA, FD-grid, occupied-orbital, pseudopotential, SOS, binding-energy, and resource-convergence questions.
---
# ABACUS Molecular Delta-ST Convergence

> Sub-route of `oh-my-librpa`: load the entry first — it fixes what this file assumes.

<!-- Size limit: keep the body under 7,800 characters; DSH prunes tool results over 8,192 at compaction. -->

Use one controlled protocol for every molecule and all atomic fragments. Treat solver completion, numerical convergence, and agreement with a reference as three separate conclusions.

Before submitting work, also apply `research-hpc-orchestrator`, `abacus-delta-st-efficient-production` (throughput sizing, 24-hour gate), `abacus-librpa-version-guard` (build contract), and `ghj-aitp-tex-research-note` (project TeX record).

Read [references/parameter-contract.md](references/parameter-contract.md) before writing INPUT, Slurm, or LibRPA files.

## Define The Quantity First

For a molecule containing $n_A,n_B,\ldots$ atoms, the correlation contribution to dissociation is $D_c=\sum_X n_X E_c(X)-E_c(\mathrm{molecule})$; use $627.5094740631$ kcal/mol per Ha. State whether a value is correlation-only $D_c$, a zero-order/exchange contribution, a total RPA@PBE dissociation energy, an SOS or Delta-ST result, or an all-electron, frozen-core, or pseudopotential result. Never compare unlike definitions or call cancellation in $D_c$ convergence of the absolute energies. Full section: `references/quantity-and-scope.md`.

## Non-Negotiable Physical Contract

- Use `sternheimer_fd_order 8` explicitly for every molecular and atomic response calculation. FD2/FD4/FD6 are diagnostics only.
- Use `sternheimer_delta_virtual_source ks_bands`; do not require a manual environment override.
- Use the full LCAO band space. Set `nbands` to the actual NAO dimension unless a separately validated reason requires otherwise.
- For new isolated molecular/atomic Delta-ST, use the explicit `sternheimer_molecular_coulomb isolated_ri` route described below. The global ABACUS default remains `none`; a Gamma-only solid is not an isolated molecule.
- For isolated molecules and atoms, start with `exx_ccp_rmesh_times 1` and `rpa_ccp_rmesh_times 1`; do not change either during an ordinary convergence scan.
- For new molecular and atomic Delta-ST work, explicitly use `rpa_abfs_preorth onsite_coulomb` with `rpa_abfs_preorth_threshold 1e-2` in both producer and response INPUT files. Use `none` only to reproduce historical results or for a clearly labeled A/B diagnostic.
- Use LibRPA `sqrt_coulomb_threshold = 1e-4` as the production definition with on-site preorthogonalization. Archive `1e-5`, `1e-6`, and zero only as threshold-sensitivity diagnostics; zero is not a production definition.
- Keep the verified FD spectral Sternheimer preconditioner enabled with zero regularization. Record `sternheimer_preconditioner fd_spectral` and `sternheimer_preconditioner_regularization_Ry 0` from the response status.
- Use `symmetry -1` and `exx_singularity_correction limits` in the serial producer and response. This selects the complete free-space Center2 metric; do not mix it with a periodic Ewald/Massidda or direct-reciprocal metric.
- Generate a Coulomb matrix for each box. Do not reuse a file from a different box, auxiliary ordering, or pseudopotential/orbital chain.
- Use one pseudopotential with its matched NAO and product-PCA ABFS chain for a production series. A PP change that also changes NAO/ABFS is a joint representation change, not a pure PP difference.
- Give each atom its physical spin multiplicity and converge it independently. Do not force the molecular box, spin, or grid onto an atom.

## Isolated RI Coupling

- Export the Hartree AO tensor with `tools/molecular_sternheimer/export_ao_potentials.py` (complete pair coverage, correct AO/ABFS order, Gamma identity, finite Hermitian matrices, archived hashes) and set `sternheimer_ao_potential_file` to that immutable tensor; never analyze a multi-rank response's local V shard.
- Require `analytic_ao_contract rhs_and_left_projection`, `analytic_ao_qspace re_solved_grid_rhs`, `analytic_ao_residual hybrid_ao_qspace_equations`, sampled AO Gram eigenvalue ratio >= 1e-8, and the charge-moment tail audit.
- Until separately validated, reject rotated/moment-split/shrunken or external-plus-product mixed ABFS, SIAB, forces and periodic q output in this route; use a product-only PCA basis, or external-only ABFS with `exx_pca_threshold >= 1`.

Full rules and build history: `references/isolated-ri-coupling.md`.

## Gates, in order

Before expensive scans, pass the cheap PBE pre-gate: converged integer-occupation PBE states for the molecule and every atom, and a matched PW or next-NAO comparison; a large molecule/atom imbalance is an occupied-orbital or PP/NAO transferability problem, not a Delta-ST, PCA, or LibRPA error — stop until understood (`references/pregate-and-acceptance-gate.md`).

Scan in this order, one variable at a time, freezing each after it passes (full lists: `references/convergence-order.md`):

1. **Box size at fixed grid spacing** — first, because an oversized box multiplies all later costs. FD8, `nfreq=6`, PCA $10^{-4}$; scan molecule and atoms independently at fixed $h=L/N$ (start near 0.16 Angstrom; ladders 10, 12, 14.4, 16 Angstrom) and the same grid phase. Accept the smallest box whose next larger box changes each required absolute $E_c$ and $D_c$ by less than 0.1 kcal/mol. Do not vary box length and grid spacing together.
2. **GreenX imaginary frequencies** — freeze boxes and grid spacing; start at 6, test 8, 12, 16 only as needed, one minimax grid per `nfreq` reused byte-for-byte by molecule and all atoms. Accept when every absolute $E_c$ and $D_c$ changes by less than 0.1 kcal/mol between adjacent grids.
3. **Product-PCA auxiliary basis** — scan `exx_pca_threshold` as $10^{-4},10^{-6},10^{-8}$, record the actual `naux`, apply the same on-site preorthogonalization to every PCA point. Accept below 0.1 kcal/mol; if $10^{-6}\rightarrow10^{-8}$ fails, add $10^{-9}$.
4. **FD8 real-space grid** — remove explicit `nx`, `ny`, `nz` and scan `ecutwfc` (first ladder 25, 30, 35, 40 Ry); judge against the actual FFT grid $N$ or $h=L/N$, never nominal `ecutwfc` alone. Accept when the finest adjacent distinct-grid change in every absolute $E_c$ and in $D_c$ is below 0.1 kcal/mol.
5. **Occupied-orbital representation** — after the numerical parameters pass, compare the production NAO with the next sensible hierarchy or radius with everything else fixed; require each absolute $E_c$ and $D_c$ to pass 0.1 kcal/mol. Do not use a reference value as the convergence target.

Then every energy must pass the ten checks in `references/pregate-and-acceptance-gate.md`. `RUNNING`, an empty stderr, a generated matrix, or a parser success is not a physical result.

## Run-Time Layout

Use production/normal partitions only, never debug partitions. Use one MPI rank per node and fill the node with OpenMP threads and available memory. Before submission, check for an existing formal job with the same input fingerprint; never duplicate a pending or running job. For a 24-hour queue, release a full molecule/atom series only when the conservative progress estimate is at most 18 hours. Rest: `references/run-time-layout.md`.

## Stop Rule And Reporting

For every adjacent pair $j-1,j$, calculate $\Delta E_c(X)=627.5094740631\left|E_c^{(j)}(X)-E_c^{(j-1)}(X)\right|$ for the molecule and every distinct atom, plus $\Delta D_c=\left|D_c^{(j)}-D_c^{(j-1)}\right|$. Accept a parameter only when every required quantity is below 0.1 kcal/mol; preserve the previous point as the uncertainty estimate. Plots, audit record, paper table, SOS comparator, and reuse rules: `references/reporting-sos-reuse.md`.
