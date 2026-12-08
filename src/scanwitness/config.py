"""Validated configuration for ScanWitness comparisons."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .errors import ConfigurationError


@dataclass(frozen=True)
class Thresholds:
    """Thresholds used by the built-in KPI plugins."""

    min_fitness: float = 0.85
    max_inlier_rmse: float = 0.05
    max_mean_symmetric: float = 0.04
    max_p95_symmetric: float = 0.12
    max_hausdorff: float = 0.30

    def validate(self) -> None:
        if not 0.0 <= self.min_fitness <= 1.0:
            raise ConfigurationError("thresholds.min_fitness must be between 0 and 1")
        for name in (
            "max_inlier_rmse",
            "max_mean_symmetric",
            "max_p95_symmetric",
            "max_hausdorff",
        ):
            if getattr(self, name) < 0:
                raise ConfigurationError(f"thresholds.{name} must be non-negative")


@dataclass(frozen=True)
class KpiPluginSpec:
    """Explicit plugin target and constructor options."""

    target: str
    options: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_value(cls, value: str | Mapping[str, Any]) -> KpiPluginSpec:
        if isinstance(value, str):
            return cls(target=value)
        if not isinstance(value, Mapping) or not value.get("target"):
            raise ConfigurationError(
                "Each KPI plugin must be a target string or an object containing 'target'"
            )
        options = value.get("options", {})
        if not isinstance(options, Mapping):
            raise ConfigurationError("KPI plugin options must be an object")
        return cls(target=str(value["target"]), options=dict(options))


@dataclass(frozen=True)
class ComparisonConfig:
    """Configuration shared by loading, alignment, KPI, and reporting stages."""

    voxel_size: float = 0.05
    max_correspondence_distance: float = 0.20
    difference_threshold: float = 0.08
    max_icp_iterations: int = 60
    icp_tolerance: float = 1e-7
    max_input_points: int = 150_000
    report_max_points_per_cloud: int = 2_500
    map_header_size_bytes: int = 24
    embed_artifacts: bool = True
    random_seed: int = 7
    load_entry_point_plugins: bool = False
    disabled_builtin_kpis: tuple[str, ...] = ()
    thresholds: Thresholds = field(default_factory=Thresholds)
    plugins: tuple[KpiPluginSpec, ...] = ()

    def validate(self) -> None:
        if self.voxel_size < 0:
            raise ConfigurationError("voxel_size must be non-negative")
        if self.max_correspondence_distance <= 0:
            raise ConfigurationError("max_correspondence_distance must be positive")
        if self.difference_threshold < 0:
            raise ConfigurationError("difference_threshold must be non-negative")
        if self.max_icp_iterations < 1:
            raise ConfigurationError("max_icp_iterations must be at least 1")
        if self.icp_tolerance <= 0:
            raise ConfigurationError("icp_tolerance must be positive")
        if self.max_input_points < 3:
            raise ConfigurationError("max_input_points must be at least 3")
        if self.report_max_points_per_cloud < 10:
            raise ConfigurationError("report_max_points_per_cloud must be at least 10")
        if self.map_header_size_bytes < 0:
            raise ConfigurationError("map_header_size_bytes must be non-negative")
        if any(not isinstance(item, str) or not item for item in self.disabled_builtin_kpis):
            raise ConfigurationError("disabled_builtin_kpis must contain non-empty strings")
        for plugin in self.plugins:
            if not isinstance(plugin, KpiPluginSpec) or not plugin.target.strip():
                raise ConfigurationError("plugins must contain valid KpiPluginSpec values")
        self.thresholds.validate()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, path: str | Path) -> ComparisonConfig:
        config_path = Path(path)
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigurationError(f"Invalid JSON configuration: {config_path}: {exc}") from exc
        if not isinstance(data, Mapping):
            raise ConfigurationError("Configuration root must be a JSON object")
        return cls.from_mapping(data)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> ComparisonConfig:
        allowed = {
            "voxel_size",
            "max_correspondence_distance",
            "difference_threshold",
            "max_icp_iterations",
            "icp_tolerance",
            "max_input_points",
            "report_max_points_per_cloud",
            "map_header_size_bytes",
            "embed_artifacts",
            "random_seed",
            "load_entry_point_plugins",
            "disabled_builtin_kpis",
            "thresholds",
            "plugins",
        }
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise ConfigurationError(f"Unknown configuration keys: {', '.join(unknown)}")

        values = dict(data)
        threshold_data = values.pop("thresholds", {})
        if not isinstance(threshold_data, Mapping):
            raise ConfigurationError("thresholds must be an object")
        try:
            thresholds = Thresholds(**threshold_data)
        except TypeError as exc:
            raise ConfigurationError(f"Invalid threshold configuration: {exc}") from exc

        plugin_values = values.pop("plugins", ())
        if not isinstance(plugin_values, (list, tuple)):
            raise ConfigurationError("plugins must be a list")
        plugins = tuple(KpiPluginSpec.from_value(value) for value in plugin_values)

        disabled = values.get("disabled_builtin_kpis", ())
        if not isinstance(disabled, (list, tuple)):
            raise ConfigurationError("disabled_builtin_kpis must be a list")
        values["disabled_builtin_kpis"] = tuple(str(item) for item in disabled)

        try:
            config = cls(thresholds=thresholds, plugins=plugins, **values)
        except TypeError as exc:
            raise ConfigurationError(f"Invalid configuration: {exc}") from exc
        config.validate()
        return config
