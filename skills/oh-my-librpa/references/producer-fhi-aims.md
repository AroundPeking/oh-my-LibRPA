# Producer: FHI-aims

The DFT stage and the reader-v1 handoff when FHI-aims produces the mean field. It differs from ABACUS only here; once the output files exist, `librpa-shared.md` applies to every route leaf unchanged.

- Ownership markers: `control.in`, `geometry.in`, `run_librpa_gw_aims_iophr.sh`, `qsgw_band` / `qsgw` / `qsgwa` outputs. `geometry.in`, `librpa.d/` or `self_energy/` alone are not proof of an FHI-aims case.
- The handoff: FHI-aims writes on its reviewed routes; never bypass that with ABACUS helper scripts. The reader-v1 files it produces are what LibRPA reads.
- Protocol text, moved verbatim from the retired FHI-aims skills:
  - `fhi-aims-g0w0-band.md` (+ `fhi-aims/g0w0-band/`) — periodic-solid G0W0 workflow, defaults, BZ sampling, intake states, core workflow, verification.
  - `fhi-aims-qsgw.md` (+ `fhi-aims/qsgw/`) — QSGW/G0W0 case mirroring, staged k-point or basis campaigns, aims before LibRPA, case-local Slurm scripts.
- Build: the `fhi-aims-build` skill.
