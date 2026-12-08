"""TEACHING SIMULATION — not MegFlow.

A deliberately small dataflow simulator used by the book to make the following
concepts observable: Envelope metadata, ArcFrameResult-like shared frames,
ItemResult fields, IoU tracking, AlarmV2-style filter chains, ROI/duration/
cooldown state, and describe output.

It does NOT implement MegFlow's actor scheduler, channels, Rust semantics,
model inference, MPP, AVRS, or Glider. Passing these exercises proves that you
understand the teaching model, not that a real warehouse works.
"""

from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# Message / result model (teaching approximation)
# ---------------------------------------------------------------------------


@dataclass
class Rect:
    x1: float
    y1: float
    x2: float
    y2: float
    score: Optional[float] = None

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)

    def iou(self, other: "Rect") -> float:
        ix1 = max(self.x1, other.x1)
        iy1 = max(self.y1, other.y1)
        ix2 = min(self.x2, other.x2)
        iy2 = min(self.y2, other.y2)
        iw = max(0.0, ix2 - ix1)
        ih = max(0.0, iy2 - iy1)
        inter = iw * ih
        union = self.area + other.area - inter
        return inter / union if union > 0 else 0.0

    @classmethod
    def from_list(cls, values: Sequence[float]) -> "Rect":
        if len(values) < 4:
            raise ValueError("rect needs [x1,y1,x2,y2]")
        score = float(values[4]) if len(values) >= 5 else None
        return cls(float(values[0]), float(values[1]), float(values[2]), float(values[3]), score)


@dataclass
class Classify:
    class_name: str
    score: float


@dataclass
class Item:
    item_id: int
    category: str
    rect: Rect
    track_id: int = 0
    classified_results: Dict[str, Classify] = field(default_factory=dict)
    regressed_results: Dict[str, float] = field(default_factory=dict)
    metas: Dict[str, Any] = field(default_factory=dict)
    filtered_by: List[str] = field(default_factory=list)


@dataclass
class Frame:
    frame_id: int
    pts: float
    width: int
    height: int
    items: List[Item] = field(default_factory=list)
    metas: Dict[str, Any] = field(default_factory=dict)
    output_images: Dict[str, Any] = field(default_factory=dict)

    def add_item(self, category: str, rect: Rect, **kwargs: Any) -> Item:
        item = Item(item_id=len(self.items), category=category, rect=rect, **kwargs)
        self.items.append(item)
        return item


@dataclass
class Envelope:
    frame: Frame
    skipped: bool = False
    weight: float = 1.0
    from_addr: str = "source"
    to_addr: str = "exporter"
    partial_id: int = 0


@dataclass
class AlarmRule:
    event_type: str
    target_type: str
    threshold: Dict[str, float] = field(default_factory=dict)
    duration: float = 0.0
    cooldown_duration: float = 0.0
    areas: List[List[Tuple[float, float]]] = field(default_factory=list)
    multi_lines: List[List[Tuple[float, float]]] = field(default_factory=list)
    mask_areas: List[List[Tuple[float, float]]] = field(default_factory=list)
    target_min: int = 0
    target_max: int = 0
    extra_rule: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_custom_settings(cls, settings: Dict[str, Any]) -> "AlarmRule":
        settings = settings.get("customSettings", settings)
        rules = settings.get("rulesParams") or []
        if not rules:
            raise ValueError("customSettings.rulesParams is empty")
        rule = rules[0]
        ext = rule.get("extendParams", {})
        areas = []
        multi_lines = []
        masks = []
        for area in rule.get("areas", []):
            points = [(float(p["x"]), float(p["y"])) for p in area.get("points", [])]
            if len(points) >= 3:
                areas.append(points)
            for polygon in area.get("multiPoints", []) or []:
                pts = [(float(p["x"]), float(p["y"])) for p in polygon.get("points", [])]
                if len(pts) >= 3:
                    areas.append(pts)
                elif len(pts) == 2:
                    multi_lines.append(pts)
        for area in ext.get("maskAreas", []) or []:
            masks.append([(float(p["x"]), float(p["y"])) for p in area.get("points", [])])
        return cls(
            event_type=rule.get("eventType", ""),
            target_type=(ext.get("targetTypes") or [""])[0],
            threshold={k: float(v) for k, v in (ext.get("threshold") or {}).items()},
            duration=float(ext.get("duration", 0) or 0),
            cooldown_duration=float(ext.get("cooldownDuration", 0) or 0),
            areas=areas,
            multi_lines=multi_lines,
            mask_areas=masks,
            target_min=int(ext.get("targetMin", 0) or 0),
            target_max=int(ext.get("targetMax", 0) or 0),
            extra_rule=ext.get("custom", {}) or {},
        )


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------


def point_in_polygon(point: Tuple[float, float], polygon: Sequence[Tuple[float, float]]) -> bool:
    """Ray casting. Coordinates are normalized [0,1] in teaching configs."""
    x, y = point
    inside = False
    n = len(polygon)
    if n < 3:
        return True
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def normalized_center(item: Item, frame: Frame) -> Tuple[float, float]:
    cx, cy = item.rect.center
    return (cx / max(1, frame.width), cy / max(1, frame.height))


# ---------------------------------------------------------------------------
# Filters (teaching versions)
# ---------------------------------------------------------------------------


class FilterBase:
    def __init__(self, name: str, params: Dict[str, Any]):
        self.name = name
        self.params = params

    def run(
        self,
        items: List[Item],
        rule: AlarmRule,
        info: "AlarmIntermediateInfo",
        frame: Frame,
    ) -> List[Item]:
        raise NotImplementedError


class ItemResultFilter(FilterBase):
    """A restricted version of the real expression filter.

    Supported forms: category == 'x', a || b, a && b, and
    classified_results.<domain>.class_name == '<name>'.
    """

    _ATOM = re.compile(
        r"category\s*==\s*'([^']+)'"
        r"|classified_results\.([A-Za-z0-9_]+)\.class_name\s*==\s*'([^']+)'"
    )

    def _check_atom(self, item: Item, atom: str) -> bool:
        atom = atom.strip()
        m = self._ATOM.fullmatch(atom)
        if not m:
            raise ValueError("teaching itemresult_filter does not support: %r" % atom)
        if m.group(1) is not None:
            return item.category == m.group(1)
        domain, class_name = m.group(2), m.group(3)
        result = item.classified_results.get(domain)
        return bool(result and result.class_name == class_name)

    def _eval(self, item: Item, expression: str) -> bool:
        # Split only on the operators the teaching subset supports.
        or_parts = re.split(r"\s*\|\|\s*", expression)
        for or_part in or_parts:
            and_parts = re.split(r"\s*&&\s*", or_part)
            if all(self._check_atom(item, part) for part in and_parts):
                return True
        return False

    def run(self, items, rule, info, frame):
        expression = self.params.get("expression", "")
        kept = []
        for item in items:
            ok = self._eval(item, expression)
            info.record(self.name, item, ok)
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class RectSizeFilter(FilterBase):
    def run(self, items, rule, info, frame):
        min_w = float(self.params.get("min_width", 0))
        min_h = float(self.params.get("min_height", 0))
        min_area = float(self.params.get("min_area", 0))
        kept = []
        for item in items:
            ok = item.rect.width >= min_w and item.rect.height >= min_h and item.rect.area >= min_area
            info.record(self.name, item, ok)
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class MaskFilter(FilterBase):
    def run(self, items, rule, info, frame):
        kept = []
        for item in items:
            cx, cy = normalized_center(item, frame)
            in_mask = any(point_in_polygon((cx, cy), poly) for poly in rule.mask_areas)
            ok = not in_mask
            info.record(self.name, item, ok)
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class RoiFilter(FilterBase):
    def run(self, items, rule, info, frame):
        if not rule.areas:
            return items
        kept = []
        for item in items:
            cx, cy = normalized_center(item, frame)
            ok = any(point_in_polygon((cx, cy), poly) for poly in rule.areas)
            info.record(self.name, item, ok)
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class ThresholdFilter(FilterBase):
    def run(self, items, rule, info, frame):
        default = self.params.get("default_threshold", {}) or {}
        merged = dict(default)
        merged.update(rule.threshold)
        kept = []
        for item in items:
            ok = False
            used = None
            # Detection score keys: EVENT__CATEGORY (case-insensitive fallback).
            for key, threshold in merged.items():
                if key.upper() == ("%s__%s" % (rule.event_type, item.category)).upper():
                    used = key
                    ok = (item.rect.score or 0.0) >= float(threshold)
                    break
            # Classification keys: EVENT__DOMAIN__CLASS.
            if used is None:
                for domain, result in item.classified_results.items():
                    candidate = "%s__%s__%s" % (rule.event_type, domain.upper(), result.class_name.upper())
                    if candidate in merged:
                        used = candidate
                        ok = result.score >= float(merged[candidate])
                        break
            if used is None:
                ok = True  # the real filter passes items with no applicable key
            info.record(self.name, item, ok)
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class MulticropThresholdFilter(FilterBase):
    """Mirrors the active warehouse's reduce-max semantics, including strict >."""

    def run(self, items, rule, info, frame):
        domain = self.params.get("attr_domain_name", "skin")
        class_name = self.params.get("class_name", "skin.uncovered")
        default_thr = float(self.params.get("default_thr", 0.5))
        threshold = float(rule.threshold.get(rule.event_type, default_thr))
        kept = []
        for item in items:
            crops = item.metas.get("multi_crop_part_result", [])
            scores = [
                float(c["score"])
                for c in crops
                if c.get("classname") == class_name and c.get("score") is not None
            ]
            reduced = max(scores) if scores else threshold - 1.0
            item.metas["multi_crop_reduced_score"] = reduced
            item.metas["multi_crop_domain"] = domain
            info.item_metas.setdefault(item.item_id, {})["multi_crop_reduced_score"] = reduced
            ok = reduced > threshold
            info.record(self.name, item, ok, "reduced=%.4f thr=%.4f" % (reduced, threshold))
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept


class WindowDurationFilter(FilterBase):
    """Teaching approximation: a track must have been seen for rule.duration seconds."""

    def __init__(self, name, params):
        super().__init__(name, params)
        self.first_seen: Dict[int, float] = {}

    def run(self, items, rule, info, frame):
        if not self.params.get("with_track", False) or rule.duration <= 0:
            return items
        kept = []
        for item in items:
            if item.track_id not in self.first_seen:
                self.first_seen[item.track_id] = frame.pts
            age = frame.pts - self.first_seen[item.track_id]
            ok = age + 1e-9 >= rule.duration
            info.record(self.name, item, ok, "age=%.2fs duration=%.2fs" % (age, rule.duration))
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept

    def skip(self, frame_id: int, finished_track_ids: Iterable[int]) -> None:
        for track_id in finished_track_ids:
            self.first_seen.pop(track_id, None)

    def reset(self) -> None:
        self.first_seen.clear()


class CooldownFilter(FilterBase):
    """Suppress the same (event, track) for rule.cooldown_duration seconds."""

    def __init__(self, name, params):
        super().__init__(name, params)
        self.last_alarm: Dict[Tuple[str, int], float] = {}

    def run(self, items, rule, info, frame):
        if not self.params.get("with_track", False) or rule.cooldown_duration <= 0:
            return items
        kept = []
        for item in items:
            key = (rule.event_type, item.track_id)
            last = self.last_alarm.get(key)
            ok = last is None or frame.pts - last >= rule.cooldown_duration - 1e-9
            info.record(self.name, item, ok, "last=%s cooldown=%.2fs" % (last, rule.cooldown_duration))
            if ok:
                kept.append(item)
                self.last_alarm[key] = frame.pts
            else:
                item.filtered_by.append(self.name)
        return kept

    def reset(self) -> None:
        self.last_alarm.clear()


class StaticFpBoxFilter(FilterBase):
    """Teaching approximation of a static-false-positive suppressor."""

    def __init__(self, name, params):
        super().__init__(name, params)
        self.history: Dict[int, List[Rect]] = {}

    def run(self, items, rule, info, frame):
        category = self.params.get("category", "fire")
        duration = int(self.params.get("duration_frame", 24))
        min_len = int(self.params.get("min_len", 8))
        var_th = float(self.params.get("var_th", 12))
        kept = []
        for item in items:
            if item.category != category:
                kept.append(item)
                continue
            hist = self.history.setdefault(item.track_id, [])
            hist.append(copy.deepcopy(item.rect))
            if len(hist) > duration:
                hist.pop(0)
            static = False
            if len(hist) >= min_len:
                dx = max(r.x1 for r in hist) - min(r.x1 for r in hist)
                dy = max(r.y1 for r in hist) - min(r.y1 for r in hist)
                static = dx <= var_th and dy <= var_th
            ok = not static
            info.record(self.name, item, ok, "static=%s hist=%d" % (static, len(hist)))
            if ok:
                kept.append(item)
            else:
                item.filtered_by.append(self.name)
        return kept

    def reset(self):
        self.history.clear()


class FlameWithoutHumanFilter(FilterBase):
    """Suppress all candidates when a human category is present in the same frame."""

    def run(self, items, rule, info, frame):
        human = self.params.get("human_category", "body")
        has_human = any(i.category == human for i in items)
        for item in items:
            info.record(self.name, item, not has_human, "has_human=%s" % has_human)
            if has_human:
                item.filtered_by.append(self.name)
        return [] if has_human else items


FILTER_REGISTRY = {
    "itemresult_filter": ItemResultFilter,
    "rect_size_filter": RectSizeFilter,
    "mask_filter": MaskFilter,
    "roi_filter": RoiFilter,
    "threshold_filter": ThresholdFilter,
    "multicrop_threshold_filter": MulticropThresholdFilter,
    "window_duration_filter": WindowDurationFilter,
    "cooldown_filter": CooldownFilter,
    "static_fp_box_filter": StaticFpBoxFilter,
    "[megflow-mclz]flame_wo_human_filter": FlameWithoutHumanFilter,
}


def make_filter(process: Dict[str, Any]) -> FilterBase:
    name = process.get("process_name", "")
    cls = FILTER_REGISTRY.get(name)
    if cls is None:
        raise KeyError(
            "teaching registry has no filter %r; registered: %s"
            % (name, ", ".join(sorted(FILTER_REGISTRY)))
        )
    return cls(name, process.get("params", {}) or {})


# ---------------------------------------------------------------------------
# Alarm node
# ---------------------------------------------------------------------------


@dataclass
class AlarmIntermediateInfo:
    frame_id: int = 0
    pts: float = 0.0
    current_event: str = ""
    current_target: str = ""
    describe: bool = False
    item_filter_status: Dict[int, List[Tuple[str, bool, str]]] = field(default_factory=dict)
    item_metas: Dict[int, Dict[str, Any]] = field(default_factory=dict)

    def record(self, filter_name: str, item: Item, passed: bool, detail: str = "") -> None:
        self.item_filter_status.setdefault(item.item_id, []).append((filter_name, passed, detail))

    def render(self, items: List[Item]) -> List[str]:
        lines = []
        for item in items:
            lines.append(
                "    candidate item=%d category=%s score=%s track=%d"
                % (item.item_id, item.category, item.rect.score, item.track_id)
            )
            for name, passed, detail in self.item_filter_status.get(item.item_id, []):
                lines.append(
                    "      %-42s %s %s"
                    % (name, "PASS" if passed else "DROP", detail)
                )
        return lines


class AlarmV2Sim:
    def __init__(self, config: Dict[str, Any], rule: AlarmRule):
        self.config = config
        self.rule = rule
        self.fps = float(config.get("fps", 1))
        self.alarm = config["alarms"][0]
        self.alarm_filters = [make_filter(p) for p in self.alarm.get("filters", [])]
        self.chain_filters = [make_filter(p) for p in config.get("filters", [])]
        self.processed = 0

    def due(self, frame: Frame) -> bool:
        # Teaching scheduler: process every 1/fps frame when source fps is known.
        source_fps = frame.metas.get("source_fps", 25)
        step = max(1, int(round(source_fps / max(self.fps, 1e-9))))
        return frame.frame_id % step == 0

    def matches_rule(self) -> bool:
        event = self.alarm.get("event_type", {})
        target = self.alarm.get("target_type", {})
        event_ok = event.get("ai-paas", event.get("legacy")) == self.rule.event_type
        target_ok = target.get("ai-paas", target.get("legacy")) == self.rule.target_type
        return event_ok and target_ok

    def run(self, frame: Frame, force: bool = False, describe: bool = False) -> List[Dict[str, Any]]:
        if not self.matches_rule():
            return []
        if not force and not self.due(frame):
            return []
        self.processed += 1
        info = AlarmIntermediateInfo(
            frame_id=frame.frame_id,
            pts=frame.pts,
            current_event=self.rule.event_type,
            current_target=self.rule.target_type,
            describe=describe,
        )
        items = list(frame.items)
        for flt in self.alarm_filters:
            items = flt.run(items, self.rule, info, frame)
        if self.rule.target_min and len(items) < self.rule.target_min:
            items = []
        if self.rule.target_max and len(items) > self.rule.target_max:
            items = items[: self.rule.target_max]
        for flt in self.chain_filters:
            items = flt.run(items, self.rule, info, frame)
        if info.describe:
            print("[describe] event=%s target=%s frame=%d" % (
                self.rule.event_type, self.rule.target_type, frame.frame_id))
            for line in info.render(list(frame.items)):
                print(line)
        return [
            {
                "eventType": self.rule.event_type,
                "targetType": self.rule.target_type,
                "frame_id": frame.frame_id,
                "pts": frame.pts,
                "item_id": item.item_id,
                "category": item.category,
                "track_id": item.track_id,
                "score": item.rect.score,
                "rect": [item.rect.x1, item.rect.y1, item.rect.x2, item.rect.y2],
                "metas": info.item_metas.get(item.item_id, {}),
            }
            for item in items
        ]


# ---------------------------------------------------------------------------
# Source / detector / tracker / pipeline
# ---------------------------------------------------------------------------


class SourceNode:
    def __init__(self, scenario: Dict[str, Any]):
        self.scenario = scenario
        self.width = int(scenario.get("width", 1280))
        self.height = int(scenario.get("height", 720))
        self.source_fps = float(scenario.get("fps", 25))

    def frames(self) -> Iterable[Envelope]:
        for raw in self.scenario.get("frames", []):
            frame = Frame(
                frame_id=int(raw["frame_id"]),
                pts=float(raw.get("pts", raw["frame_id"] / self.source_fps)),
                width=self.width,
                height=self.height,
                metas={"source_fps": self.source_fps},
            )
            for obj in raw.get("objects", []):
                rect = Rect.from_list(obj["rect"])
                if rect.score is None:
                    rect.score = float(obj.get("score", 0.0))
                classified = {
                    domain: Classify(v["class_name"], float(v["score"]))
                    for domain, v in (obj.get("classified_results") or {}).items()
                }
                frame.add_item(
                    category=obj["category"],
                    rect=rect,
                    track_id=int(obj.get("track_id", 0)),
                    classified_results=classified,
                    regressed_results={k: float(v) for k, v in (obj.get("regressed_results") or {}).items()},
                    metas=copy.deepcopy(obj.get("metas", {})),
                )
            yield Envelope(frame=frame)


class IoUTracker:
    """Greedy IoU tracker, image-mode returns input unchanged."""

    def __init__(self, iou_threshold: float = 0.3, max_miss: int = 25):
        self.iou_threshold = iou_threshold
        self.max_miss = max_miss
        self.tracks: Dict[int, Tuple[Rect, int]] = {}
        self.next_id = 1

    def step(self, frame: Frame) -> Frame:
        for item in frame.items:
            best_id, best_iou = None, self.iou_threshold
            for track_id, (rect, _miss) in self.tracks.items():
                score = item.rect.iou(rect)
                if score >= best_iou:
                    best_id, best_iou = track_id, score
            if best_id is None:
                best_id = self.next_id
                self.next_id += 1
            item.track_id = best_id
            self.tracks[best_id] = (copy.deepcopy(item.rect), 0)
        # Age tracks that were not matched.
        seen = {item.track_id for item in frame.items}
        for track_id in list(self.tracks):
            rect, miss = self.tracks[track_id]
            if track_id not in seen:
                miss += 1
                if miss > self.max_miss:
                    del self.tracks[track_id]
                else:
                    self.tracks[track_id] = (rect, miss)
        return frame


class Pipeline:
    def __init__(self, config: Dict[str, Any], rule: AlarmRule, scenario: Dict[str, Any]):
        self.source = SourceNode(scenario)
        self.tracker: Optional[IoUTracker] = None
        if scenario.get("mode", "video") == "video":
            self.tracker = IoUTracker()
        self.alarm = AlarmV2Sim(config, rule)

    def run(self, describe: bool = False) -> Dict[str, Any]:
        all_alarms: List[Dict[str, Any]] = []
        frames = 0
        for envelope in self.source.frames():
            frames += 1
            frame = envelope.frame
            if self.tracker is not None:
                frame = self.tracker.step(frame)
            alarms = self.alarm.run(frame, force=describe, describe=describe)
            for alarm in alarms:
                alarm["frame_id"] = frame.frame_id
            all_alarms.extend(alarms)
        return {
            "frames": frames,
            "processed": self.alarm.processed,
            "alarms": all_alarms,
            "alarm_count": len(all_alarms),
            "pipeline": {
                "event": self.alarm.rule.event_type,
                "target": self.alarm.rule.target_type,
                "filters": [f.name for f in self.alarm.alarm_filters + self.alarm.chain_filters],
                "tracking": self.tracker is not None,
            },
        }


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_pipeline(config_path: str, rule_path: str, scenario_path: str) -> Pipeline:
    config = load_json(config_path)
    settings = load_json(rule_path)
    rule = AlarmRule.from_custom_settings(settings)
    scenario = load_json(scenario_path)
    return Pipeline(config, rule, scenario)
