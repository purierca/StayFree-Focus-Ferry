"""Regression cases for StayFree's synced units, targets and overlapping sessions."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/focus_ferry/metrics.py"
spec = importlib.util.spec_from_file_location("metrics", path)
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


class MetricsTests(unittest.TestCase):
    def test_overlap_sources_and_budget(self):
        def usage(device):
            return {"sessions": [{"timestamp": 100, "duration": 180, "install_id": device}]}

        raw = {"websites": {"example.org": usage("pc")}, "windows_apps": {"Browser": usage("pc")},
               "android_apps": {"app.social": usage("phone")}}
        rule = {"id": 4, "limit_type": 2, "is_enabled": True, "category_ids": [9],
                "daily_limit_duration": 600}
        config = {"categories": [{"id": "9", "name": "Social", "websites": ["example.org"],
                                   "android_apps": ["app.social"]}], "generic_usage_limits": [rule]}
        result = metrics.summarize(raw, 160, 280, config, [])
        values = result["values"]
        self.assertEqual(result["minutes"], 4)
        self.assertEqual(values["app", "Browser"][1], 2)
        self.assertEqual(values["source", "Web", "example.org", "pc"][1], 2)
        self.assertEqual(values["category", "9"][1], 4)
        self.assertEqual(values["rule", "4"][1], "Daily limit")
        self.assertEqual(values["budget", "4"][1], 10)
        self.assertEqual(values["remaining", "4"][1], 6)

    def test_unknown_membership(self):
        rule = {"id": 4, "limit_type": 2, "is_enabled": True, "category_ids": [77],
                "daily_limit_duration": 600}
        values = metrics.summarize({}, 0, 60, {"generic_usage_limits": [rule]}, [])["values"]
        self.assertIsNone(values["remaining", "4"][1])
