"""KPI registration and explicit plugin discovery."""

from __future__ import annotations

import importlib
import importlib.util
import inspect
from collections.abc import Iterable
from importlib.metadata import entry_points
from pathlib import Path
from types import ModuleType
from typing import Any

from ..config import KpiPluginSpec
from ..errors import PluginExecutionError, PluginLoadError
from ..models import KpiResult
from .base import KpiContext, KpiPlugin


class KpiRegistry:
    """Ordered registry for built-in and user-provided KPI plugins."""

    ENTRY_POINT_GROUP = "scanwitness.kpis"

    def __init__(self, plugins: Iterable[KpiPlugin] = ()) -> None:
        self._plugins: dict[str, KpiPlugin] = {}
        for plugin in plugins:
            self.register(plugin)

    @property
    def plugins(self) -> tuple[KpiPlugin, ...]:
        return tuple(self._plugins.values())

    def register(self, plugin: KpiPlugin, *, replace: bool = False) -> None:
        self._validate_plugin(plugin)
        if plugin.kpi_id in self._plugins and not replace:
            raise PluginLoadError(f"KPI plugin already registered: {plugin.kpi_id}")
        self._plugins[plugin.kpi_id] = plugin

    def unregister(self, kpi_id: str) -> None:
        self._plugins.pop(kpi_id, None)

    def load_spec(self, spec: KpiPluginSpec, *, replace: bool = False) -> KpiPlugin:
        loaded = self._load_target(spec.target)
        plugin = self._instantiate(loaded, spec.options, spec.target)
        self.register(plugin, replace=replace)
        return plugin

    def load_entry_points(self, *, replace: bool = False) -> list[KpiPlugin]:
        discovered = entry_points()
        selected = (
            discovered.select(group=self.ENTRY_POINT_GROUP)
            if hasattr(discovered, "select")
            else discovered.get(self.ENTRY_POINT_GROUP, ())
        )
        loaded_plugins = []
        for entry_point in selected:
            try:
                loaded = entry_point.load()
                plugin = self._instantiate(loaded, {}, entry_point.name)
                self.register(plugin, replace=replace)
                loaded_plugins.append(plugin)
            except Exception as exc:
                raise PluginLoadError(
                    f"Could not load KPI entry point {entry_point.name!r}: {exc}"
                ) from exc
        return loaded_plugins

    def evaluate(self, context: KpiContext) -> dict[str, KpiResult]:
        results: dict[str, KpiResult] = {}
        for plugin in self.plugins:
            try:
                result = plugin.evaluate(context)
            except Exception as exc:
                raise PluginExecutionError(
                    f"KPI plugin {plugin.kpi_id!r} failed: {exc}"
                ) from exc
            if not isinstance(result, KpiResult):
                raise PluginExecutionError(
                    f"KPI plugin {plugin.kpi_id!r} must return KpiResult"
                )
            if result.kpi_id != plugin.kpi_id:
                raise PluginExecutionError(
                    f"KPI plugin {plugin.kpi_id!r} returned id {result.kpi_id!r}"
                )
            results[result.kpi_id] = result
        return results

    @staticmethod
    def _validate_plugin(plugin: Any) -> None:
        kpi_id = getattr(plugin, "kpi_id", "")
        if not isinstance(kpi_id, str) or not kpi_id.strip():
            raise PluginLoadError("KPI plugin must define a non-empty string kpi_id")
        if not callable(getattr(plugin, "evaluate", None)):
            raise PluginLoadError(f"KPI plugin {kpi_id!r} must define evaluate(context)")

    @classmethod
    def _instantiate(
        cls,
        loaded: Any,
        options: dict[str, Any],
        source: str,
    ) -> KpiPlugin:
        try:
            if inspect.isclass(loaded) or (
                callable(loaded) and not callable(getattr(loaded, "evaluate", None))
            ):
                plugin = loaded(**options)
            else:
                if options:
                    raise PluginLoadError(
                        f"KPI instance {source!r} cannot accept constructor options"
                    )
                plugin = loaded
        except PluginLoadError:
            raise
        except Exception as exc:
            raise PluginLoadError(f"Could not instantiate KPI plugin {source!r}: {exc}") from exc
        cls._validate_plugin(plugin)
        return plugin

    @classmethod
    def _load_target(cls, target: str) -> Any:
        module_target, separator, object_name = target.rpartition(":")
        if not separator or not module_target or not object_name:
            raise PluginLoadError(
                "KPI target must use 'module:object' or '/path/plugin.py:object'"
            )
        path = Path(module_target).expanduser()
        try:
            module = (
                cls._module_from_path(path)
                if path.suffix == ".py"
                else importlib.import_module(module_target)
            )
        except PluginLoadError:
            raise
        except Exception as exc:
            raise PluginLoadError(f"Could not import KPI plugin {module_target!r}: {exc}") from exc
        try:
            return getattr(module, object_name)
        except AttributeError as exc:
            raise PluginLoadError(
                f"KPI target {target!r} does not define {object_name!r}"
            ) from exc

    @staticmethod
    def _module_from_path(path: Path) -> ModuleType:
        resolved = path.resolve()
        if not resolved.is_file():
            raise PluginLoadError(f"KPI plugin file does not exist: {resolved}")
        module_name = f"scanwitness_user_kpi_{abs(hash(resolved))}"
        spec = importlib.util.spec_from_file_location(module_name, resolved)
        if spec is None or spec.loader is None:
            raise PluginLoadError(f"Could not create import spec for KPI plugin: {resolved}")
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            raise PluginLoadError(f"Could not import KPI plugin file {resolved}: {exc}") from exc
        return module
