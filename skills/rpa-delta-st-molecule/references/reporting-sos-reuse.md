# Molecular Delta-ST: reporting, SOS comparator, and reuse across molecules

The audit record, the paper table rule, the SOS comparator, and what may be reused for a new molecule.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Stop Rule And Reporting

For every adjacent pair $j-1,j$, calculate

\[
\Delta E_c(X)=627.5094740631\left|E_c^{(j)}(X)-E_c^{(j-1)}(X)\right|
\]

for the molecule and every distinct atom, plus

\[
\Delta D_c=\left|D_c^{(j)}-D_c^{(j-1)}\right|.
\]

Accept a parameter only when every required quantity is below 0.1 kcal/mol. Preserve the previous point as the uncertainty estimate.

For each parameter, plot absolute $E_c$ for the molecule and each atom and plot $D_c$. For the grid plot, use actual $N$ or $h$ on the x-axis. Put failed/obsolete FD2 or mixed-provenance curves in an appendix, not the main conclusion.

The audit record must include (keep these in the README/data, not extra columns in a compact paper table):

- geometry and spin states;
- PP, NAO, ABFS/product-PCA provenance and `naux`;
- molecule/atom boxes and actual grids;
- FD8, frequency file/hash, PCA threshold, Coulomb convention, and solver tolerance;
- absolute $E_c$ values in Ha;
- $D_c$ in kcal/mol and eV;
- uncertainty from each endpoint scan;
- ABACUS/LibRPA binary hashes, jobs, wall time, and node-hours;
- reference value and its exact energy definition.

For this molecular paper, keep the visible comparison table to six columns: system, R, ABACUS Dtotal, FHI-aims Dtotal, ABACUS Dc, FHI-aims Dc. Do not compare pseudopotential and all-electron absolute total energies. Preserve missing values and historical definitions rather than substituting unmatched fragments. Keep old Ewald/grid-only and endpoint-tail results as controls, not overwritten data.

## SOS Comparator

After the Delta-ST result is converged, run one matched SOS comparator when requested:

- use all LCAO bands, not a truncated empty-band set;
- use the same PP/NAO/ABFS, PCA endpoint, frequency file, declared complete Coulomb kernel, geometry, and accepted boxes; leave the ordinary SOS algorithm unchanged;
- report its own absolute atomic/molecular $E_c$ and $D_c$;
- label it by NAO hierarchy and PCA threshold.

The SOS difference can include finite virtual-LCAO, RI and grid-partition errors; it alone proves neither correctness nor a bug. Do not substitute SOS convergence for Delta-ST convergence.

## Reuse Across Molecules

Reuse the protocol and accepted element-level assets, not numerical assumptions. For a new molecule:

1. run the PBE occupied-space pre-gate;
2. reuse an atomic box only when the same PP/NAO/spin/grid-phase contract was already converged;
3. repeat at least the cheap molecular box scan;
4. reuse frequency/PCA/grid endpoints only after one adjacent confirmation point passes for the new system;
5. archive one machine-readable row per successful endpoint and update the project TeX table only after all gates pass.

The on-site transformation is not mathematically molecule-only. Automatic use in this skill is limited to isolated molecules and atoms because that is the validated production domain; periodic solids require a separate acceptance regression before enabling it by default.
