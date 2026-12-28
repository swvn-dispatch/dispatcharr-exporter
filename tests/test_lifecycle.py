"""Manifest, settings, and managed service regression tests."""

import json
import importlib
import pathlib
import sys
import threading
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
collector_stub = types.ModuleType("src.collector")
collector_stub.PrometheusMetricsCollector = type("PrometheusMetricsCollector", (), {})
with patch.dict(sys.modules, {"src.collector": collector_stub}):
    from src import Plugin
    from src.config import PLUGIN_FIELDS
    from src.server import MetricsServer


class LifecycleTests(unittest.TestCase):
    def test_manifest_and_sections(self):
        manifest = json.loads((pathlib.Path(__file__).resolve().parents[1] / "src/plugin.json").read_text())
        self.assertEqual(manifest["manifest_version"], 2)
        self.assertEqual(manifest["min_dispatcharr_version"], "v0.35.0")
        self.assertEqual(manifest["actions"], [])
        self.assertIn("persistent_service", manifest["capabilities"])
        self.assertIn("network_listener", manifest["capabilities"])
        fields = {field["id"]: field for field in PLUGIN_FIELDS}
        self.assertNotIn("auto_start", fields)
        self.assertEqual(fields["server_settings"]["label"], "Server Settings")
        self.assertEqual(fields["stats_settings"]["label"], "Metric Settings")
        self.assertEqual(fields["server_settings_note"]["type"], "info")
        self.assertEqual(fields["server_settings_note"]["section"], "server_settings")
        self.assertIn("next metrics scrape", fields["stats_settings_note"]["description"])
        self.assertEqual(fields["stats_settings_note"]["section"], "stats_settings")
        self.assertEqual(fields["port"]["section"], "server_settings")
        self.assertEqual(fields["include_m3u_stats"]["section"], "stats_settings")
        for name, label in (("packet_slapper", "Packet Slapper"), ("stream_usage", "Stream Usage")):
            section = f"include_{name}_stats_section"
            self.assertTrue(fields[section]["collapsed"])
            self.assertEqual(fields[f"{section}_note"]["type"], "info")
            self.assertEqual(fields[f"{section}_note"]["section"], section)
            self.assertIn("next metrics scrape", fields[f"{section}_note"]["description"])
            self.assertEqual(fields[section]["label"], f"Integration: {label}")
            self.assertEqual(fields[f"include_{name}_stats"]["section"], section)
            self.assertEqual(fields[f"include_{name}_stats"]["label"], f"Enable {label} Integration")

    def test_leadership_and_current_settings(self):
        plugin = Plugin()
        self.assertIsNone(plugin.server)
        calls = []
        context = {"settings": {"port": 1111}, "get_settings": lambda: {"port": 2222, "auto_start": False},
                   "start_service": lambda target, name: calls.append((target, name))}
        plugin.on_leader_acquired(context)
        self.assertEqual(plugin.server.port, 2222)
        plugin.on_leader_acquired(context)
        self.assertEqual(len(calls), 1)
        plugin.on_leader_lost(context)
        plugin.on_leader_acquired(context)
        self.assertEqual(len(calls), 2)
        plugin.stop(context)
        self.assertIsNone(plugin.server)

    def test_startup_does_not_perform_exporter_version_check(self):
        old_version = types.ModuleType("version")
        old_version.__version__ = "0.1.0"
        old_version.__timestamp__ = None
        plugin = Plugin()
        calls = []
        with patch.dict(sys.modules, {"version": old_version}):
            plugin.on_leader_acquired({"settings": {}, "start_service": lambda target, name: calls.append(name)})
        self.assertEqual(calls, ["metrics"])
        self.assertIsNotNone(plugin.server)

    def test_dispatcharr_version_reporting_is_preserved(self):
        package = types.ModuleType("src")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        collectors = types.ModuleType("src.collectors")
        collectors.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src/collectors")]
        version = types.ModuleType("version")
        version.__version__ = "0.35.1"
        version.__timestamp__ = None
        with patch.dict(sys.modules, {"src": package, "src.collectors": collectors, "version": version}):
            exporter = importlib.import_module("src.collectors.exporter")
            from src.metrics.writer import MetricsWriter
            writer = MetricsWriter()
            exporter.collect_exporter_metrics(types.SimpleNamespace(settings={}), writer)
        self.assertIn('dispatcharr_info{version="0.35.1"} 1', writer.drain())

    def test_registration_failure_and_snapshot_fallback(self):
        plugin = Plugin()
        def fail(*args, **kwargs):
            raise RuntimeError("failed")
        with self.assertRaises(RuntimeError):
            plugin.on_leader_acquired({"settings": {"port": 1234}, "start_service": fail})
        self.assertIsNone(plugin.server)
        plugin.on_leader_acquired({"settings": {"port": 1234}, "start_service": lambda *a, **k: None})
        self.assertEqual(plugin.server.port, 1234)

    def test_service_stops_and_propagates_bind_failure(self):
        event = threading.Event()
        servers = []
        class FakeServer:
            def __init__(self, **kwargs):
                self.kwargs = kwargs
                self.stopped = False
                servers.append(self)
            def start(self):
                if self.kwargs["listener"][1] == 1:
                    raise OSError("in use")
            def stop(self, timeout):
                self.stopped = True
        gevent = types.ModuleType("gevent")
        gevent.sleep = lambda _: event.set()
        pywsgi = types.ModuleType("gevent.pywsgi")
        pywsgi.WSGIServer = FakeServer
        with patch.dict(sys.modules, {"gevent": gevent, "gevent.pywsgi": pywsgi}):
            MetricsServer(None, port=1234).run(event)
            self.assertTrue(servers[-1].stopped)
            self.assertIsNone(servers[-1].kwargs["log"])
            event.clear()
            with self.assertRaises(OSError):
                MetricsServer(None, port=1, settings={"suppress_access_logs": False}).run(event)
            self.assertTrue(servers[-1].stopped)
            self.assertNotIn("log", servers[-1].kwargs)

    def test_scrape_reads_fresh_stats_but_keeps_server_settings(self):
        settings = {"include_epg_stats": False, "port": 9192}
        seen = []
        collector = types.SimpleNamespace(collect_metrics=lambda settings: seen.append(settings) or "ok")
        server = MetricsServer(collector, port=9192, settings={}, get_settings=lambda: dict(settings))
        response = []
        with patch.dict(sys.modules, {"django": None}):
            server.wsgi_app({"PATH_INFO": "/metrics"}, lambda status, headers: response.append(status))
            settings.update({"include_epg_stats": True, "port": 9999, "suppress_access_logs": False})
            server.wsgi_app({"PATH_INFO": "/metrics"}, lambda status, headers: response.append(status))
        self.assertEqual(response, ["200 OK", "200 OK"])
        self.assertFalse(seen[0]["include_epg_stats"])
        self.assertTrue(seen[1]["include_epg_stats"])
        self.assertEqual(seen[1]["port"], 9192)
        self.assertTrue(seen[1]["suppress_access_logs"])


if __name__ == "__main__":
    unittest.main()
