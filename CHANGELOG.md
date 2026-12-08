# Changelog

All notable changes are documented here. This project follows Semantic
Versioning once its public API stabilizes.

## [0.1.0a1] - 2026-07-30

### Added

- First public alpha release under the ScanWitness name.
- Modular point-cloud readers, preprocessing, ICP, distance analysis, reporting,
  CLI, and Robot Framework library.
- Five built-in KPI plugins plus explicit file/module and opt-in entry-point
  plugin loading.
- Self-contained Lavaflows-branded HTML evidence report using inline SVG.
- JSON, text, log, aligned-cloud, heatmap, and differences-only artifacts.
- Native `.map`, `.npy`, text/CSV, and ASCII PLY support; optional Open3D extra.

### Changed

- Replaced the original single-file comparator with a testable package.
- Removed hard-coded KPI branching and Plotly/canvas report rendering.

[0.1.0a1]: https://github.com/lavaflows/scanwitness/releases/tag/v0.1.0-alpha
