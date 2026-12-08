# Architecture

ScanWitness keeps orchestration thin and puts testable numerical and integration
logic behind explicit module boundaries.

| Area | Files | Responsibility |
|---|---|---|
| Public API | `__init__.py`, `models.py` | Stable imports and serializable result contracts |
| Configuration | `config.py` | Parse, normalize, and validate policy inputs |
| Workflow | `comparison.py` | Coordinate one run and write its evidence package |
| Point-cloud I/O | `io/` | Native readers and portable ASCII PLY artifacts |
| Geometry | `geometry/` | Voxel preprocessing, rigid ICP, and distance metrics |
| KPI extensions | `kpis/` | Plugin contract, built-in checks, explicit discovery |
| Reporting | `reporting/` | Text summary, inline-SVG views, and HTML template |
| Automation | `cli.py`, `robot.py` | Terminal and Robot Framework adapters |

## Run sequence

1. Validate configuration and load explicitly enabled KPI plugins.
2. Read and deterministically limit both inputs.
3. Voxel-downsample registration copies and run point-to-point ICP.
4. Apply the resulting rigid transform to the retained test points.
5. Measure both nearest-neighbor directions and write point-cloud artifacts.
6. Give read-only evidence copies to each KPI plugin.
7. Derive `PASS`, `WARN`, or `FAIL` from plugin outcomes.
8. Serialize JSON/text results and render the self-contained HTML report.

The CLI and Robot library do not reimplement this sequence; both call
`ScanWitnessComparator`.

## Extension boundary

KPI plugins may read evidence and write case-specific artifacts under the run
output directory. They should not mutate inputs or alter other KPI results.
Their return value is always `KpiResult`, which keeps reporting and CI behavior
independent of plugin implementation.

File-format support is separate from KPI evaluation. Native readers cover the
small dependency-light core, while Open3D is imported lazily only when an input
needs it.
