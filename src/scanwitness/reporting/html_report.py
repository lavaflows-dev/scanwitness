"""Self-contained, Lavaflows-branded HTML reporting."""

from __future__ import annotations

import base64
import html
import mimetypes
from datetime import UTC, datetime
from pathlib import Path
from string import Template

import numpy as np

from ..config import ComparisonConfig
from ..models import ComparisonResult, KpiResult
from .projections import deviation_svg, overlay_svg


def write_html_report(
    path: str | Path,
    *,
    result: ComparisonResult,
    config: ComparisonConfig,
    reference_points: np.ndarray,
    aligned_test_points: np.ndarray,
    test_to_reference_distances: np.ndarray,
) -> Path:
    """Write one portable HTML report with inline evidence and optional downloads."""

    destination = Path(path)
    template_path = Path(__file__).parent / "templates" / "report.html"
    template = Template(template_path.read_text(encoding="utf-8"))
    status_class = result.overall_status.lower()
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = template.safe_substitute(
        title=html.escape(f"ScanWitness · {result.overall_status}"),
        status=html.escape(result.overall_status),
        status_class=status_class,
        status_note=html.escape(_status_note(result)),
        generated=generated,
        reference_name=html.escape(Path(result.reference_path).name),
        test_name=html.escape(Path(result.test_path).name),
        point_counts=html.escape(
            f"{len(reference_points):,} reference · {len(aligned_test_points):,} aligned test"
        ),
        metric_cards=_metric_cards(result),
        kpi_rows="".join(_kpi_row(item) for item in result.kpis.values()),
        overlay_svg=overlay_svg(
            reference_points,
            aligned_test_points,
            max_points_per_cloud=config.report_max_points_per_cloud,
        ),
        deviation_svg=deviation_svg(
            aligned_test_points,
            test_to_reference_distances,
            max_points=config.report_max_points_per_cloud,
            threshold=config.difference_threshold,
        ),
        transformation_rows=_transformation_rows(result.transformation),
        artifact_links=_artifact_links(result, config.embed_artifacts),
        warning_block=_warning_block(result),
    )
    destination.write_text(report, encoding="utf-8")
    return destination


def _status_note(result: ComparisonResult) -> str:
    if result.overall_status == "PASS":
        return "All configured KPI checks passed."
    if result.overall_status == "FAIL":
        return "One or more critical KPI checks failed."
    return "Critical checks passed, but at least one advisory KPI needs review."


def _metric_cards(result: ComparisonResult) -> str:
    cards = []
    for key, label, unit in (
        ("fitness", "Registration fitness", ""),
        ("inlier_rmse", "Inlier RMSE", "m"),
        ("mean_symmetric", "Mean symmetric", "m"),
        ("p95_symmetric", "P95 symmetric", "m"),
        ("hausdorff", "Hausdorff", "m"),
    ):
        if key not in result.metrics:
            continue
        value = result.metrics[key]
        formatted = f"{value:.3f}" if key == "fitness" else f"{value:.4f}"
        cards.append(
            '<article class="metric-card">'
            f'<span class="metric-label">{html.escape(label)}</span>'
            f'<strong>{formatted}<small>{unit}</small></strong>'
            "</article>"
        )
    return "".join(cards)


def _kpi_row(item: KpiResult) -> str:
    threshold = "Custom evaluation"
    if item.threshold is not None:
        threshold = f"{item.operator} {item.threshold:.6g} {item.unit}".strip()
    return (
        "<tr>"
        f'<td><span class="check {str(item.passed).lower()}">'
        f'{"Pass" if item.passed else "Fail"}</span></td>'
        f"<td><strong>{html.escape(item.display_name)}</strong>"
        f"<small>{html.escape(item.description)}</small></td>"
        f"<td>{item.value:.6g} {html.escape(item.unit)}</td>"
        f"<td>{html.escape(threshold)}</td>"
        f"<td>{html.escape(item.severity.value.title())}</td>"
        "</tr>"
    )


def _transformation_rows(transformation: list[list[float]]) -> str:
    return "".join(
        "<tr>" + "".join(f"<td>{float(value): .7f}</td>" for value in row) + "</tr>"
        for row in transformation
    )


def _artifact_links(result: ComparisonResult, embed: bool) -> str:
    links = []
    for label, raw_path in result.artifacts.items():
        artifact = Path(raw_path)
        if not artifact.is_file() or artifact.name == Path(result.report_path).name:
            continue
        href = html.escape(artifact.name, quote=True)
        download = "download"
        detail = "Adjacent file"
        if embed:
            media_type = mimetypes.guess_type(artifact.name)[0] or "application/octet-stream"
            encoded = base64.b64encode(artifact.read_bytes()).decode("ascii")
            href = f"data:{media_type};base64,{encoded}"
            detail = "Embedded copy"
        links.append(
            f'<a class="artifact" href="{href}" {download}="{html.escape(artifact.name)}">'
            f"<span>{html.escape(label.replace('_', ' ').title())}</span>"
            f"<small>{html.escape(artifact.name)} · {detail}</small></a>"
        )
    return "".join(links) or "<p>No downloadable artifacts were produced.</p>"


def _warning_block(result: ComparisonResult) -> str:
    if not result.warnings:
        return ""
    items = "".join(f"<li>{html.escape(warning)}</li>" for warning in result.warnings)
    return f'<aside class="warnings"><strong>Run notes</strong><ul>{items}</ul></aside>'
