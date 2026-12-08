from __future__ import annotations

import json

import numpy as np
import pytest

from scanwitness import (
    ComparisonConfig,
    KpiContext,
    KpiPluginSpec,
    KpiRegistry,
    Severity,
    ThresholdKpi,
)
from scanwitness.errors import ConfigurationError, PluginExecutionError, PluginLoadError
from scanwitness.kpis import built_in_kpis


def test_default_config_is_valid() -> None:
    config = ComparisonConfig()
    config.validate()
    assert config.thresholds.min_fitness == 0.85


def test_config_rejects_unknown_key() -> None:
    with pytest.raises(ConfigurationError, match="Unknown"):
        ComparisonConfig.from_mapping({"mystery": 1})


def test_config_rejects_invalid_threshold() -> None:
    with pytest.raises(ConfigurationError, match="min_fitness"):
        ComparisonConfig.from_mapping({"thresholds": {"min_fitness": 1.2}})


def test_config_json_round_trip(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "voxel_size": 0.02,
                "disabled_builtin_kpis": ["fitness"],
                "plugins": ["thing:Plugin"],
            }
        ),
        encoding="utf-8",
    )
    config = ComparisonConfig.from_json(path)
    assert config.voxel_size == 0.02
    assert config.disabled_builtin_kpis == ("fitness",)
    assert config.plugins == (KpiPluginSpec("thing:Plugin"),)


def test_disabled_builtin_is_removed() -> None:
    config = ComparisonConfig(disabled_builtin_kpis=("fitness",))
    assert "fitness" not in {plugin.kpi_id for plugin in built_in_kpis(config)}


def test_threshold_kpi_evaluates_metric(tmp_path) -> None:
    plugin = ThresholdKpi(
        kpi_id="small",
        display_name="Small value",
        description="Test",
        metric_name="value",
        threshold=0.5,
        comparison="<=",
        severity=Severity.CRITICAL,
    )
    result = plugin.evaluate(_context(tmp_path, {"value": 0.25}))
    assert result.passed
    assert result.value == 0.25


def test_registry_rejects_duplicate() -> None:
    first = ThresholdKpi(
        kpi_id="same",
        display_name="Same",
        description="Test",
        metric_name="value",
        threshold=1,
        comparison="<=",
    )
    registry = KpiRegistry((first,))
    with pytest.raises(PluginLoadError, match="already"):
        registry.register(first)


def test_registry_loads_file_plugin(tmp_path) -> None:
    plugin_file = tmp_path / "custom.py"
    plugin_file.write_text(
        "from scanwitness import KpiPlugin, KpiResult, Severity\n"
        "class Custom(KpiPlugin):\n"
        " kpi_id='custom'\n"
        " display_name='Custom'\n"
        " description='From a file'\n"
        " def __init__(self, limit=1): self.limit=float(limit)\n"
        " def evaluate(self, context):\n"
        "  return KpiResult(self.kpi_id,self.display_name,self.description,"
        "context.metrics['value'],context.metrics['value'] <= self.limit,"
        "Severity.ADVISORY,threshold=self.limit,operator='<=')\n",
        encoding="utf-8",
    )
    registry = KpiRegistry()
    plugin = registry.load_spec(
        KpiPluginSpec(f"{plugin_file}:Custom", {"limit": 0.3})
    )
    assert plugin.kpi_id == "custom"
    assert registry.evaluate(_context(tmp_path, {"value": 0.2}))["custom"].passed


def test_registry_wraps_plugin_failure(tmp_path) -> None:
    class Broken:
        kpi_id = "broken"
        display_name = "Broken"
        description = "Broken"

        def evaluate(self, context):
            raise RuntimeError("boom")

    registry = KpiRegistry((Broken(),))
    with pytest.raises(PluginExecutionError, match="boom"):
        registry.evaluate(_context(tmp_path, {}))


def test_registry_rejects_wrong_return_type(tmp_path) -> None:
    class Wrong:
        kpi_id = "wrong"
        display_name = "Wrong"
        description = "Wrong"

        def evaluate(self, context):
            return True

    registry = KpiRegistry((Wrong(),))
    with pytest.raises(PluginExecutionError, match="KpiResult"):
        registry.evaluate(_context(tmp_path, {}))


def test_context_arrays_are_read_only(tmp_path) -> None:
    context = _context(tmp_path, {})
    with pytest.raises(ValueError, match="read-only"):
        context.reference_points[0, 0] = 1


def _context(tmp_path, metrics) -> KpiContext:
    points = np.zeros((3, 3))
    return KpiContext.create(
        metrics=metrics,
        reference_points=points,
        aligned_test_points=points,
        test_to_reference_distances=np.zeros(3),
        reference_to_test_distances=np.zeros(3),
        transformation=np.eye(4),
        config=ComparisonConfig(),
        output_dir=tmp_path,
    )
