"""Regression tests for plugin service and bounded task history metrics."""

import importlib
import json
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


class RuntimeRedis:
    def __init__(self, health=None, tasks=None):
        self.health = health
        self.tasks = tasks or []
        self.range_calls = []

    def get(self, key):
        return self.health

    def zrevrange(self, key, start, end):
        self.range_calls.append((key, start, end))
        return list(range(len(self.tasks[:end + 1])))

    def hmget(self, key, ids):
        return [self.tasks[index] for index in ids]


class PluginRuntimeMetricsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = pathlib.Path(__file__).resolve().parents[1] / "src"
        package = types.ModuleType("plugin_metrics_exporter")
        package.__path__ = [str(root)]
        collectors = types.ModuleType("plugin_metrics_exporter.collectors")
        collectors.__path__ = [str(root / "collectors")]
        cls.modules = patch.dict(sys.modules, {
            "plugin_metrics_exporter": package,
            "plugin_metrics_exporter.collectors": collectors,
            "apps": types.ModuleType("apps"),
            "apps.plugins": types.ModuleType("apps.plugins"),
            "apps.plugins.task_history": types.SimpleNamespace(HISTORY_MAX_ENTRIES=3),
        })
        cls.modules.start()
        cls.plugins = importlib.import_module("plugin_metrics_exporter.collectors.plugins")
        cls.writer_class = importlib.import_module("plugin_metrics_exporter.metrics.writer").MetricsWriter

    @classmethod
    def tearDownClass(cls):
        cls.modules.stop()

    def collect(self, redis):
        writer = self.writer_class()
        self.plugins._collect_plugin_runtime(redis, "example", writer)
        return "\n".join(writer.drain())

    def test_running_service_and_bounded_task_history(self):
        redis = RuntimeRedis(
            health=json.dumps({"state": "running", "failures": 2, "updated_at": 1700000000123}).encode(),
            tasks=[
                json.dumps({"action_id": "a", "status": "ok", "startedAt": 1700000000000, "result": {"secret": "do-not-export"}}),
                json.dumps({"action_label": "b", "status": "error", "startedAt": 1699999999000}),
                json.dumps({"action_id": "c", "status": "ok", "startedAt": 1699999998000}),
                json.dumps({"action_id": "d", "status": "partial", "startedAt": 1700000001000}),
            ],
        )
        output = self.collect(redis)
        self.assertEqual(redis.range_calls, [("plugin_task_history:example", 0, 2)])
        self.assertIn('dispatcharr_plugin_service_state{key="example",state="running"} 1', output)
        self.assertIn('dispatcharr_plugin_service_failures{key="example"} 2', output)
        self.assertIn('dispatcharr_plugin_service_health_timestamp_seconds{key="example"} 1700000000.123', output)
        self.assertIn('dispatcharr_plugin_task_history_entries{key="example",status="ok"} 2', output)
        self.assertIn('dispatcharr_plugin_task_history_entries{key="example",status="error"} 1', output)
        self.assertIn('dispatcharr_plugin_task_history_last_started_timestamp_seconds{key="example"} 1700000000', output)
        self.assertNotIn("partial", output)
        self.assertNotIn("do-not-export", output)

    def test_missing_or_invalid_health_is_unknown_not_healthy(self):
        for health in (None, "{", "[]", '{"state":"untrusted"}'):
            with self.subTest(health=health):
                output = self.collect(RuntimeRedis(health=health))
                self.assertIn('dispatcharr_plugin_service_state{key="example",state="unknown"} 1', output)
                self.assertNotIn("dispatcharr_plugin_service_failures", output)
                self.assertNotIn("dispatcharr_plugin_task_history_entries", output)

    def test_malformed_records_are_isolated_and_labels_are_bounded(self):
        redis = RuntimeRedis(
            health='{"state":"failed","failures":-1,"updated_at":"NaN"}',
            tasks=['not json', '{"status":"ok"}', '{"action_id":"x","status":"arbitrary","startedAt":true}'],
        )
        output = self.collect(redis)
        self.assertIn('dispatcharr_plugin_service_state{key="example",state="failed"} 1', output)
        self.assertIn('dispatcharr_plugin_task_history_entries{key="example",status="unknown"} 1', output)
        self.assertNotIn("arbitrary", output)
        self.assertNotIn("dispatcharr_plugin_service_failures", output)
        self.assertNotIn("dispatcharr_plugin_service_health_timestamp_seconds", output)
        self.assertNotIn("dispatcharr_plugin_task_history_last_started_timestamp_seconds", output)

    def test_redis_failures_do_not_produce_false_unknown_or_break_collection(self):
        class BrokenRedis(RuntimeRedis):
            def get(self, key):
                raise OSError("unavailable")

            def zrevrange(self, key, start, end):
                raise OSError("unavailable")

        self.assertEqual(self.collect(BrokenRedis()), "")
        self.assertEqual(self.collect(None), "")

    def test_runtime_metrics_are_integrated_with_plugin_inventory(self):
        class QuerySet(list):
            def count(self):
                return len(self)

            def filter(self, **kwargs):
                return self

        plugin = types.SimpleNamespace(
            key="example", name="Example", version="1", enabled=False,
            deprecated=False, is_managed=False,
        )
        models = types.ModuleType("apps.plugins.models")
        models.PluginConfig = types.SimpleNamespace(objects=types.SimpleNamespace(all=lambda: QuerySet([plugin])))
        models.PluginRepo = types.SimpleNamespace(objects=types.SimpleNamespace(all=lambda: QuerySet()))
        context = types.SimpleNamespace(settings={}, redis_client=RuntimeRedis())
        writer = self.writer_class()
        with patch.dict(sys.modules, {"apps.plugins.models": models}):
            self.plugins.collect_plugin_metrics(context, writer)
        output = "\n".join(writer.drain())
        self.assertIn('dispatcharr_plugin_info{key="example"', output)
        self.assertIn('dispatcharr_plugin_service_state{key="example",state="unknown"} 1', output)


if __name__ == "__main__":
    unittest.main()
