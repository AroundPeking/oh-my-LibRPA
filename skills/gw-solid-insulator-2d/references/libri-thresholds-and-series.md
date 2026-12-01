# Strict-2D: LibRI screening thresholds and numerical series

The five `libri_chi0_threshold_*` and `libri_g0w0_threshold_*` lines of the LibRPA input block in `SKILL.md`: why they are required and how a threshold change is gated.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

The five LibRI screening thresholds above are the OhMyLibRPA production defaults for `chi0` and real-space `Sigma_c` construction. Require them explicitly in every newly staged strict-2D GW input, including head/wing-off controls. Do not rely on LibRPA's zero-valued compiled defaults. They reduce negligible real-space blocks and can materially lower runtime, but they are numerical approximations rather than physical parts of the 2D head/wing treatment.

Changing any of these thresholds defines a new numerical series. Before extending an existing all-zero-threshold campaign, run one matched anchor with the five production thresholds and compare the first-PBE-indexed frontier, band topology, gap, high-state NaNs, and strict-2D route diagnostics against the accepted zero-threshold anchor. Do not mix threshold-enabled and all-zero points in one convergence curve until that gate passes. Tighten one threshold family at a time if the anchor is sensitive.
