from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import yaml

from model import Action, Scenario

_AGGREGATORS: Dict[str, Callable[[List[Any]], Any]] = {
    "sum": lambda vals: sum(vals),
    "max": lambda vals: max(vals),
    "min": lambda vals: min(vals),
    "mean": lambda vals: sum(vals) / len(vals) if vals else 0.0,
    "collect": lambda vals: list(vals),
}

_DEFAULT_NUMERIC_MODE = "sum"
_DEFAULT_OTHER_MODE = "collect"


def register_aggregator(name: str, fn: Callable[[List[Any]], Any]) -> None:
    _AGGREGATORS[name] = fn


@dataclass
class AttributeSchema:
    modes: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, raw: Dict[str, Any]) -> "AttributeSchema":
        schema = cls()
        for attr_name, meta in (raw or {}).items():
            if not isinstance(meta, dict) or "mode" not in meta:
                raise ValueError(
                    f"_attributes.{attr_name} must be a mapping with a 'mode' key, "
                    f"got: {meta!r}"
                )
            mode = meta["mode"]
            if mode not in _AGGREGATORS:
                raise ValueError(
                    f"_attributes.{attr_name}: unknown mode '{mode}'. "
                    f"Available: {list(_AGGREGATORS)}"
                )
            schema.modes[attr_name] = mode
        return schema

    def mode_for(self, attr: str, fallback_val: Any = None) -> str:
        if attr in self.modes:
            return self.modes[attr]
        if isinstance(fallback_val, (int, float)):
            return _DEFAULT_NUMERIC_MODE
        return _DEFAULT_OTHER_MODE


@dataclass
class NodeAttributes:
    raw: Dict[str, Any] = field(default_factory=dict)
    schema: AttributeSchema = field(default_factory=AttributeSchema)

    def get(self, attr: str, default: Any = None) -> Any:
        return self.raw.get(attr, default)

    def mode_for(self, attr: str) -> str:
        return self.schema.mode_for(attr, fallback_val=self.raw.get(attr))

    def attribute_names(self) -> List[str]:
        return list(self.raw.keys())


class SpecificationLoader:
    def __init__(self, spec_path: str | Path):
        self._path = Path(spec_path)
        with self._path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}

        attr_header = raw.pop("_attributes", {})
        self._schema = AttributeSchema.from_raw(attr_header)

        self._spec: Dict[str, Dict[str, Any]] = {}
        for key, val in raw.items():
            if isinstance(val, dict):
                self._spec[key] = val
            else:
                self._spec[key] = {"value": val}

    @property
    def schema(self) -> AttributeSchema:
        return self._schema

    def bind(self, root: Action) -> None:
        self._walk_and_bind(root)

    def _walk_and_bind(self, node: Action) -> None:
        node.spec_attrs = self._lookup(node.name)
        for child in node.children:
            self._walk_and_bind(child)

    def _lookup(self, name: str) -> NodeAttributes:
        if name in self._spec:
            return NodeAttributes(raw=dict(self._spec[name]), schema=self._schema)

        name_lower = name.lower()
        for key, attrs in self._spec.items():
            if key.lower() == name_lower:
                return NodeAttributes(raw=dict(attrs), schema=self._schema)

        for key, attrs in self._spec.items():
            if key.lower() in name_lower:
                return NodeAttributes(raw=dict(attrs), schema=self._schema)

        return NodeAttributes(schema=self._schema)


class ScenarioFitness:
    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self._nodes: List[Action] = sorted(
            [alt.scenario_selects for alt in scenario.alternatives],
            key=lambda a: a.id
        )

    def aggregate(self, attr: str) -> Any:
        values: List[Any] = []
        mode: Optional[str] = None

        for node in self._nodes:
            node_attrs: NodeAttributes = getattr(node, "spec_attrs", NodeAttributes())
            val = node_attrs.get(attr)
            if val is None:
                continue
            values.append(val)
            if mode is None:
                mode = node_attrs.mode_for(attr)

        if not values:
            return None

        mode = mode or _DEFAULT_NUMERIC_MODE
        aggregator = _AGGREGATORS.get(mode)
        if aggregator is None:
            raise ValueError(
                f"Unknown aggregation mode '{mode}' for attribute '{attr}'. "
                f"Available modes: {list(_AGGREGATORS)}"
            )
        return aggregator(values)

    def all_attributes(self) -> List[str]:
        seen = set()
        for node in self._nodes:
            node_attrs: NodeAttributes = getattr(node, "spec_attrs", NodeAttributes())
            seen.update(node_attrs.attribute_names())
        return sorted(seen)

    def as_dict(self) -> Dict[str, Any]:
        return {attr: self.aggregate(attr) for attr in self.all_attributes()}

    def summary(self, indent: int = 0) -> str:
        pad = " " * indent
        lines = [f"{pad}Scenario fitness ({len(self._nodes)} nodes selected):"]
        for attr, val in self.as_dict().items():
            lines.append(f"{pad}  {attr:<24} {val}")
        return "\n".join(lines)
