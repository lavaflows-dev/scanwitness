<p align="center">
  <a href="https://www.lavaflows.dev">
    <img src="docs/images/scanwitness-header.svg" width="900" alt="ScanWitness — open source by Lavaflows">
  </a>
</p>

<p align="center">
  <strong>Turn two point clouds into alignment evidence, configurable quality gates, and one portable report.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Apache-2.0 license" src="https://img.shields.io/badge/license-Apache--2.0-ff4e1f"></a>
  <a href="CHANGELOG.md"><img alt="Alpha 0.1.0" src="https://img.shields.io/badge/status-alpha-f43f5e"></a>
  <a href="https://www.python.org/"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-334155"></a>
</p>

> [!WARNING]
> ScanWitness is **alpha software**. Its API and report schema may change before
> 1.0. Validate the thresholds and evidence against your own process. It is not a
> certified metrology or safety-decision system.

ScanWitness is a modular rewrite of Lavaflows' original point-cloud comparator.
It registers a test scan to a reference, measures bidirectional nearest-neighbor
deviation, evaluates built-in and user-defined KPI plugins, and packages the
evidence for humans and automation. The normal workflow needs NumPy and SciPy;
Open3D is optional for additional file formats.

## What the report looks like

<p align="center">
  <img src="docs/images/report-overview.png" width="860" alt="ScanWitness report overview">
</p>

<p align="center">
  <img src="docs/images/report-evidence.png" width="860" alt="ScanWitness spatial evidence and KPI decisions">
</p>

The report is a self-contained HTML file with no CDN, telemetry, WebGL, or
`canvas` element. Spatial evidence is rendered as inline SVG and all generated
PLY, JSON, text, and log artifacts can be embedded as downloads.

## Install and compare

```bash
python -m pip install .
scanwitness compare reference.ply test.ply --output comparison-results
```

For binary PLY, PCD, and other Open3D-supported formats:

```bash
python -m pip install ".[open3d]"
```

For source development:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev,robot]"
ruff check .
pytest
```

Useful commands:

```bash
scanwitness compare REF TEST -o OUTPUT [-c config.json] [--no-embed]
scanwitness list-kpis [-c config.json]
scanwitness doctor
```

`compare` exits `2` for a critical failure. Advisory warnings exit `0` unless
`--fail-on-warn` is supplied. Operational/configuration errors exit `1`.

## KPI plugins

Every quality check implements one small contract:

```python
from scanwitness import KpiPlugin, KpiResult, Severity


class OutlierShareKpi(KpiPlugin):
    kpi_id = "outlier_share"
    display_name = "Outlier share"
    description = "Limits test points beyond the case-specific deviation."

    def __init__(self, maximum=0.03, distance=0.08):
        self.maximum = float(maximum)
        self.distance = float(distance)

    def evaluate(self, context):
        value = float(
            (context.test_to_reference_distances > self.distance).mean()
        )
        return KpiResult(
            kpi_id=self.kpi_id,
            display_name=self.display_name,
            description=self.description,
            value=value,
            threshold=self.maximum,
            operator="<=",
            passed=value <= self.maximum,
            severity=Severity.CRITICAL,
            unit="ratio",
        )
```

Load a local plugin in configuration:

```json
{
  "plugins": [
    {
      "target": "./my_kpis.py:OutlierShareKpi",
      "options": {"maximum": 0.025, "distance": 0.10}
    }
  ]
}
```

Installed packages may advertise plugins through the `scanwitness.kpis` entry
point group. Discovery is deliberately opt-in:

```toml
[project.entry-points."scanwitness.kpis"]
outlier-share = "my_scan_rules:OutlierShareKpi"
```

```json
{"load_entry_point_plugins": true}
```

Plugins receive read-only metrics, point arrays, both directional distance
arrays, the rigid transformation, validated configuration, output directory,
and run metadata through `KpiContext`. Plugins run with the same permissions as
ScanWitness—only install or load code you trust.

### Built-in checks

| KPI id | What it checks | Default rule | Failure impact |
|---|---|---:|---|
| `fitness` | Fraction of registration points with an accepted correspondence | ≥ 0.85 | Advisory |
| `inlier_rmse` | ICP root-mean-square inlier error | ≤ 0.05 m | Critical |
| `mean_symmetric` | Mean of both nearest-neighbor directions | ≤ 0.04 m | Advisory |
| `p95_symmetric` | 95th percentile of both directions | ≤ 0.12 m | Advisory |
| `hausdorff` | Worst nearest-neighbor deviation | ≤ 0.30 m | Critical |

A critical failure produces `FAIL`; advisory-only failures produce `WARN`; all
checks passing produces `PASS`.

## Configuration

Copy [`examples/config.example.json`](examples/config.example.json) and change
only the values your validation policy owns.

| Setting | Default | Purpose |
|---|---:|---|
| `voxel_size` | `0.05` | Registration downsample cell size in cloud units |
| `max_correspondence_distance` | `0.20` | Largest ICP correspondence distance |
| `difference_threshold` | `0.08` | Marks points for `differences_only.ply` |
| `max_icp_iterations` | `60` | Registration iteration limit |
| `icp_tolerance` | `1e-7` | RMSE convergence tolerance |
| `max_input_points` | `150000` | Deterministic per-input safety limit |
| `report_max_points_per_cloud` | `2500` | SVG rendering cap |
| `map_header_size_bytes` | `24` | Header skipped by the legacy `.map` reader |
| `embed_artifacts` | `true` | Put downloadable evidence inside the HTML |
| `disabled_builtin_kpis` | `[]` | Built-in KPI ids to omit |
| `plugins` | `[]` | Explicit plugin targets and options |

Thresholds live under the `thresholds` object. Unknown settings and invalid
values stop the run rather than being silently ignored.

## Robot Framework

Install the Robot extra and import the library:

```robotframework
*** Settings ***
Library    scanwitness.robot.ScanWitnessLibrary    config.example.json

*** Test Cases ***
Reconstructed map remains within policy
    ${result}=    Point Clouds Should Match
    ...    reference.ply
    ...    reconstructed.ply
    ...    ${OUTPUT DIR}/scanwitness
    Last KPI Should Pass    hausdorff
    Log    ${result}[report_path]
```

| Keyword | Purpose |
|---|---|
| `Load ScanWitness Configuration` | Rebuilds the comparator from a JSON config |
| `Register ScanWitness KPI` | Loads a trusted `module:object` or file plugin |
| `Compare Point Clouds` | Runs comparison and returns the full result dictionary |
| `Point Clouds Should Match` | Runs comparison and fails the Robot test on policy failure |
| `Last Comparison Status Should Be` | Asserts `PASS`, `WARN`, or `FAIL` |
| `Last KPI Should Pass` | Asserts one KPI by id |
| `Get Last Comparison Result` | Returns the latest serializable result |
| `Get Last ScanWitness Report` | Returns the latest absolute HTML path |

See [`examples/robot/point_cloud_comparison.robot`](examples/robot/point_cloud_comparison.robot).

## Outputs

| Artifact | Contents |
|---|---|
| `scanwitness_report.html` | Portable branded report and embedded downloads |
| `result.json` | Machine-readable metrics, KPIs, transformation, and paths |
| `summary.txt` | Compact CI and review summary |
| `aligned_test.ply` | Test cloud after the reported rigid transform |
| `error_heatmap.ply` | Aligned test cloud colored by deviation |
| `differences_only.ply` | Points beyond `difference_threshold` |
| `analysis.log` | Run diagnostics |

Input paths appear in JSON, text, and log artifacts. Review them before
publishing a report. Embedded artifacts can also make HTML reports large.

## Formats and comparison limits

The dependency-light readers support `.map` (24-byte header plus little-endian
float32 XYZ by default), `.npy`, `.xyz`, `.txt`, `.csv`, and ASCII `.ply`.
Install the Open3D extra for binary PLY and additional formats.

ICP is a local optimizer. Large initial pose errors, incompatible coordinate
frames, unit mismatches, low overlap, repeated geometry, or sparse scans can
produce misleading alignment. Review the overlay, transformation, and input
assumptions—not just the headline verdict.

## Contributing and support

Read [CONTRIBUTING.md](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md),
and [SECURITY.md](SECURITY.md) before opening a change. Questions and reproducible
bug reports belong in [GitHub Issues](https://github.com/lavaflows/scanwitness/issues).

<p align="center">
  <a href="https://github.com/sponsors/lavaflows">
    <img src="docs/images/buy-us-a-beer.svg" width="180" alt="Help us out — buy us a beer">
  </a>
</p>

<p align="center">
  Built with care by <a href="https://www.lavaflows.dev">lavaflows.dev</a> · Apache-2.0
</p>
