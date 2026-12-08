"""Human-readable text summaries."""

from __future__ import annotations

from ..models import ComparisonResult


def render_summary(result: ComparisonResult) -> str:
    """Return a compact summary suitable for logs and CI artifacts."""

    lines = [
        "ScanWitness point-cloud comparison",
        f"Status: {result.overall_status}",
        f"Reference: {result.reference_path}",
        f"Test: {result.test_path}",
        "",
        "KPI checks:",
    ]
    for item in result.kpis.values():
        observed_unit = f" {item.unit}" if item.unit else ""
        threshold = (
            f" {item.operator} {item.threshold:.6g}{observed_unit}"
            if item.threshold is not None
            else ""
        )
        lines.append(
            f"- {'PASS' if item.passed else 'FAIL'} {item.display_name}: "
            f"{item.value:.6g}{observed_unit}{threshold} [{item.severity.value}]"
        )
    lines.extend(("", "Computed metrics:"))
    lines.extend(f"- {name}: {value:.9g}" for name, value in result.metrics.items())
    if result.warnings:
        lines.extend(("", "Warnings:", *(f"- {warning}" for warning in result.warnings)))
    return "\n".join(lines) + "\n"
