# BSE plotting tools shipped with this skill

None of these need an ABACUS build. The slice tools read a `.dat` slice that a
run already wrote, so a figure can be reproduced from an archived result without
recomputing the kernel.

| script | needs | purpose |
|---|---|---|
| `scripts/plot_exciton_slice.py` | **stdlib only** | plot one or two slices side by side; reads the plane, the pinned particle and the coherent-sum mesh from the `ABACUS_EXCITON_SLICE` header |
| `scripts/exciton_density_from_amplitudes.py` | numpy | rebuild a density slice from the BSE amplitudes, wavefunctions and orbital |
| `scripts/exciton_weight_from_amplitudes.py` | numpy | per-k exciton weight and dominant transition |
| `scripts/spectrum_to_eps2.py` | numpy | convert `spectrum_*.dat` to the dielectric function |
| `scripts/esolver_lr_lcao_bse.assert_io.patch` | — | move ABACUS's amplitude IO out of `assert`, which `-O3 -DNDEBUG` compiles away |

The split matters: `plot_exciton_slice.py` stays importable where numpy is
absent (the database CI runs without it), so a figure contract can be checked
in the same environment that validates the record.
