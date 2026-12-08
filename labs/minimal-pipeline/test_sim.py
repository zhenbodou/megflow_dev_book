#!/usr/bin/env python3
"""Tests for the teaching simulator. Run: python3 -m unittest -v test_sim.py"""

import json
import tempfile
import unittest
from pathlib import Path

from megflow_sim import (
    AlarmIntermediateInfo,
    AlarmRule,
    Classify,
    Frame,
    MulticropThresholdFilter,
    Rect,
    build_pipeline,
    make_filter,
)

HERE = Path(__file__).resolve().parent


class TeachingPipelineTest(unittest.TestCase):
    def test_skin_video_duration_and_cooldown(self):
        result = build_pipeline(
            str(HERE / "cards/teaching_skin.json"),
            str(HERE / "rules/teaching_skin_rule.json"),
            str(HERE / "scenarios/skin_video.json"),
        ).run()
        frames = [a["frame_id"] for a in result["alarms"]]
        # multicrop threshold first passes at frame 1; duration starts there;
        # first alarm at frame 3 (1.0 s later); cooldown suppresses 4-6;
        # frame 7 fails the attribute threshold; frame 9 alarms again.
        self.assertEqual(frames, [3, 9])

    def test_multicrop_uses_max_and_strict_greater(self):
        frame = Frame(frame_id=0, pts=0.0, width=100, height=100)
        item = frame.add_item(
            "body",
            Rect(0, 0, 50, 50, 0.9),
            metas={
                "multi_crop_part_result": [
                    {"classname": "skin.uncovered", "score": 0.72},
                    {"classname": "skin.uncovered", "score": 0.91},
                ]
            },
        )
        rule = AlarmRule("UNCOVERED_SKIN", "PERSON", threshold={"UNCOVERED_SKIN": 0.5})
        flt = MulticropThresholdFilter(
            "multicrop_threshold_filter",
            {"attr_domain_name": "skin", "class_name": "skin.uncovered", "default_thr": 0.5},
        )
        info = AlarmIntermediateInfo()
        kept = flt.run([item], rule, info, frame)
        self.assertEqual(kept, [item])
        self.assertEqual(info.item_metas[item.item_id]["multi_crop_reduced_score"], 0.91)

        # Strict greater-than: exactly at the threshold is dropped.
        rule2 = AlarmRule("UNCOVERED_SKIN", "PERSON", threshold={"UNCOVERED_SKIN": 0.91})
        info2 = AlarmIntermediateInfo()
        self.assertEqual(flt.run([item], rule2, info2, frame), [])

        result = build_pipeline(
            str(HERE / "cards/teaching_skin.json"),
            str(HERE / "rules/teaching_skin_rule.json"),
            str(HERE / "scenarios/skin_video.json"),
        ).run()
        self.assertEqual(result["alarms"][0]["metas"]["multi_crop_reduced_score"], 0.90)

    def test_vehicle_is_dropped_by_itemresult_filter(self):
        result = build_pipeline(
            str(HERE / "cards/teaching_skin.json"),
            str(HERE / "rules/teaching_skin_rule.json"),
            str(HERE / "scenarios/skin_video.json"),
        ).run()
        self.assertTrue(all(a["category"] == "body" for a in result["alarms"]))

    def test_image_card_has_no_temporal_filters(self):
        result = build_pipeline(
            str(HERE / "cards/teaching_skin_image.json"),
            str(HERE / "rules/teaching_skin_rule.json"),
            str(HERE / "scenarios/skin_image.json"),
        ).run()
        self.assertEqual(result["alarm_count"], 1)
        self.assertFalse(result["pipeline"]["tracking"])
        self.assertNotIn("window_duration_filter", result["pipeline"]["filters"])

    def test_fire_is_suppressed_when_body_is_present(self):
        result = build_pipeline(
            str(HERE / "cards/teaching_fire.json"),
            str(HERE / "rules/teaching_fire_rule.json"),
            str(HERE / "scenarios/fire_video.json"),
        ).run()
        frames = [a["frame_id"] for a in result["alarms"]]
        self.assertEqual(frames, [0, 1, 3, 6, 7])
        self.assertNotIn(2, frames)  # score below 0.86
        self.assertNotIn(4, frames)  # body present
        self.assertNotIn(5, frames)  # body present

    def test_event_target_mismatch_yields_no_alarm(self):
        with open(HERE / "rules/teaching_skin_rule.json", encoding="utf-8") as handle:
            settings = json.load(handle)
        settings["customSettings"]["rulesParams"][0]["eventType"] = "WRONG_EVENT"
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(settings, handle)
            path = handle.name
        try:
            result = build_pipeline(
                str(HERE / "cards/teaching_skin.json"), path, str(HERE / "scenarios/skin_video.json")
            ).run()
        finally:
            Path(path).unlink()
        # The teaching simulator, like the real threshold filter, keys the
        # threshold by event type; a wrong event leaves no applicable key and
        # therefore no alarm in this card.
        self.assertEqual(result["alarm_count"], 0)

    def test_unknown_filter_fails_fast(self):
        with self.assertRaises(KeyError):
            make_filter({"process_name": "not_registered", "params": {}})

    def test_rule_parses_multi_line_into_areas(self):
        rule = AlarmRule.from_custom_settings(
            {
                "rulesParams": [
                    {
                        "eventType": "UNCLEANED_CAR",
                        "areas": [
                            {
                                "areaId": 1,
                                "areaType": "MULTI_LINE",
                                "multiPoints": [
                                    {"points": [{"x": 0, "y": 0.3}, {"x": 1, "y": 0.3}]},
                                    {"points": [{"x": 0, "y": 0.7}, {"x": 1, "y": 0.7}]},
                                ],
                            }
                        ],
                        "extendParams": {"targetTypes": ["CAR"]},
                    }
                ]
            }
        )
        self.assertEqual(rule.event_type, "UNCLEANED_CAR")
        self.assertEqual(len(rule.multi_lines), 2)


if __name__ == "__main__":
    unittest.main()
