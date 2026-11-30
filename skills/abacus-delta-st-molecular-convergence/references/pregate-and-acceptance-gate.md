# Molecular Delta-ST: cheap pre-gate and the per-point acceptance gate

The numbered pre-gate steps and the ten acceptance checks.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Cheap Pre-Gate

Run this before expensive response scans, especially for a new element or pseudopotential.

1. Converge ordinary PBE SCF occupations for the molecule and every atom.
2. Verify integer occupations and the intended atomic multiplicity. If degeneracy causes fractional occupations, use a documented symmetry-breaking field/restart protocol instead of accepting the wrong state.
3. Compare the matched LCAO PBE result with a same-pseudopotential PW calculation or with the next NAO hierarchy for the molecule and each atom separately.
4. Inspect absolute total energies, occupied eigenvalues, and the dissociation combination. Large molecule/atom imbalance is an occupied-orbital or PP/NAO transferability problem, not a Delta-ST, PCA, or LibRPA error.
5. Stop the expensive campaign until this gate is understood.

## Acceptance Gate For Every Point

Require all of the following before using an energy:

1. Slurm `COMPLETED` with `ExitCode=0:0`.
2. ABACUS SCF converged with intended electron count, spin, and occupations.
3. `STERNHEIMER_CHI0.dat` reports `status success` and `all_converged yes`.
4. FD order is 8, virtual source is `ks_bands`, and the expected MPI layout was used.
5. Solved equation count equals the expected count; no residual exceeds $10^{-6}$.
6. Exactly `nfreq` reader-v1 response files exist and match the archived frequency hash.
7. The auxiliary dimension/order, AO tensor and complete isolated Coulomb provenance match the producer; the explicit `isolated_ri` status and charge-moment tail audit are present.
8. The producer and response both report `RPA_ABFS_PREORTH mode=onsite_coulomb`, threshold `1e-2`, matching output dimensions, and acceptable on-site identity errors.
9. The trace-log uses producer complete V with new B, applying the same on-site congruence scaling to both, at primary `sqrt_coulomb_threshold=1e-4`, and gives finite `EcRPA`.
10. Logs contain no NaN, OOM, fatal signal, or unconverged-equation marker.

`RUNNING`, an empty stderr, a generated matrix, or a parser success is not a physical result.
