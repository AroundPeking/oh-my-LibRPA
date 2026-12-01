# Molecular Delta-ST: run-time layout

The complete layout rules.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Run-Time Layout

- Use production/normal partitions only; never submit these calculations to debug partitions.
- Use one MPI rank per node and fill the node with OpenMP threads and available memory.
- Enable frequency MPI, channel MPI, and `global_equation` scheduling.
- Size ranks from the total equation count and a live `global_equation` pilot; ranks do not need to equal `nfreq`.
- If memory forces one concurrent Sternheimer equation per rank, report that fact and request more nodes rather than allowing a nominally parallel job to serialize.
- Derive expected equations and `naux` from producer output. Do not hard-code dimensions from another molecule.
- Keep the zero-order producer shared within one controlled series; parallelize response equations instead of rerunning the producer once per frequency.
- Record wall time and node-hours for molecule and atoms separately.
- Before submission, check for an existing formal job with the same input fingerprint. Never duplicate a pending or running job.
- For a 24-hour queue, release a full molecule/atom series only when the conservative progress estimate is at most 18 hours. Treat 18--24 hours as unsafe and add ranks before production.
