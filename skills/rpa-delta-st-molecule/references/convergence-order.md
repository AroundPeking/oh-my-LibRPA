# Molecular Delta-ST: efficient convergence order

The complete bullet lists of the five scans.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Efficient Convergence Order

Change one variable at a time and freeze it after it passes. Use the same ordered sequence for every new molecule.

### 1. Box Size At Fixed Grid Spacing

This is the first Delta-ST scan because an oversized box multiplies all later costs.

- Use FD8, `nfreq=6`, PCA $10^{-4}$, solver tolerance $10^{-6}$, and the same physical geometry.
- Scan molecule and atomic fragments independently. Typical starting ladders are 10, 12, 14.4, 16 Angstrom; extend only the unconverged species.
- Keep the real-space spacing $h=L/N$ fixed, initially near 0.16 Angstrom when suitable. Set explicit `nx`, `ny`, `nz` for this scan.
- Keep the nuclei at the same grid phase. Center each isolated species consistently and, where possible, place the center and symmetry-related nuclei on equivalent grid indices.
- Rebuild the complete isolated producer V and matching AO tensor for every changed box/input identity.
- Accept the smallest box whose next larger box changes each required absolute $E_c$ and $D_c$ by less than 0.1 kcal/mol. A tighter 0.025 kcal/mol atom gate is useful when several atoms amplify the atomic error.
- Once an atom is converged, keep its accepted box fixed while continuing the molecular scan. The molecule and atoms need not use equal boxes.

Do not vary box length and grid spacing together. An oscillatory curve produced from mixed $L$, $h$, executable, or response provenance is not a box-convergence curve.

### 2. GreenX Imaginary Frequencies

- Freeze all accepted boxes and the FD8 grid spacing.
- Keep PCA at $10^{-4}$ for this scan.
- Start at 6 frequencies, then test 8, 12, and 16 only as needed.
- Generate each GreenX minimax grid from one declared molecular transition window. Reuse the exact frequency/weight file byte-for-byte for the molecule and all atoms at that `nfreq`.
- Accept when every absolute molecular/atomic $E_c$ and $D_c$ changes by less than 0.1 kcal/mol between adjacent frequency grids.

Do not compare calculations that silently generated different minimax grids from different atomic eigenvalue windows.

### 3. Product-PCA Auxiliary Basis

- Freeze boxes, FD8 grid spacing, and the accepted frequency file.
- Scan `exx_pca_threshold` efficiently as $10^{-4},10^{-6},10^{-8}$.
- Insert $10^{-5}$ or $10^{-7}$ only to diagnose a non-smooth step or to bracket the endpoint.
- Record the actual `naux` for the molecule and every atom. Never describe convergence using the threshold alone.
- Apply the same on-site Coulomb preorthogonalization to every PCA point before building producer or response data. Confirm matching preorthogonalized dimensions and reports for producer and response.
- Require absolute molecular/atomic $E_c$ and $D_c$ to change by less than 0.1 kcal/mol.
- If $10^{-6}\rightarrow10^{-8}$ fails, add $10^{-9}$; do not call $10^{-8}$ converged automatically.

### 4. FD8 Real-Space Grid

- Freeze accepted boxes, frequencies, PCA, PP/NAO/ABFS, and solver settings.
- Remove explicit `nx`, `ny`, `nz` and scan `ecutwfc`, or set an explicit sequence of distinct grids when deterministic grid control is required.
- A useful first ladder is 25, 30, 35, and 40 Ry. Extend to 45/50 Ry only when an absolute energy fails the gate.
- Parse the actual FFT dimensions from ABACUS. Plot and judge convergence versus actual one-dimensional grid count $N$ or spacing $h=L/N$, never versus nominal `ecutwfc` alone.
- If two Ecut values produce the same real-space grid, retain the second point only as a PW-cutoff diagnostic; it is not a grid refinement.
- Require the finest adjacent distinct-grid change in every absolute molecular/atomic $E_c$ and in $D_c$ to be below 0.1 kcal/mol.

Do not accept a small change in $D_c$ when molecule and atom errors of order $10^{-3}$ Ha merely cancel.

### 5. Occupied-Orbital Representation

Delta-ST removes the need to converge a large virtual LCAO space, but it does not remove occupied-orbital error.

- After numerical parameters pass, compare the production NAO with the next sensible occupied-space hierarchy or radius.
- Keep PP, geometry, boxes, frequencies, PCA convention, FD8 grid, and Coulomb definition fixed.
- Require each absolute $E_c$ and $D_c$ to pass 0.1 kcal/mol.
- If a larger radius or hierarchy worsens the result, inspect same-PP PBE molecule/atom imbalance, orbital-generation provenance, product-PCA dimension, and occupied eigenvalues before adding an even larger basis.

Do not use a reference value as the convergence target. Convergence is internal stability; reference disagreement is a separate error analysis.
