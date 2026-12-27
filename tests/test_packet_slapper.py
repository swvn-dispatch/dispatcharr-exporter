"""Unit tests for the Packet Slapper speedtest integration."""

import importlib.util
import json
import pathlib
import sys
import types
import unittest

from fakes import FakeRedis


def _load():
    root = pathlib.Path(__file__).resolve().parents[1] / "src"
    for name, path in (
        ("exporter", root),
        ("exporter.metrics", root / "metrics"),
        ("exporter.integrations", root / "integrations"),
    ):
        package = types.ModuleType(name)
        package.__path__ = [str(path)]
        sys.modules[name] = package

    for name, path in (
        ("exporter.utils", root / "utils.py"),
        ("exporter.metrics.writer", root / "metrics" / "writer.py"),
        ("exporter.integrations.base", root / "integrations" / "base.py"),
        ("exporter.integrations.packet_slapper", root / "integrations" / "packet_slapper.py"),
    ):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)

    return (
        sys.modules["exporter.metrics.writer"].MetricsWriter,
        sys.modules["exporter.integrations.packet_slapper"],
    )


MetricsWriter, packet_slapper = _load()


def _scrape(state):
    context = types.SimpleNamespace(
        redis_client=FakeRedis(values={packet_slapper.REDIS_KEY: json.dumps(state)}),
    )
    writer = MetricsWriter()
    packet_slapper.collect_metrics(context, writer)
    return "\n".join(writer.drain())


RESULT = {
    "download_mbps": 912.4,
    "upload_mbps": 41.8,
    "latency_ms": 9.1,
    "jitter_ms": 0.7,
    "packet_loss": 0.0,
    "download_latency_ms": 45.2,
    "upload_latency_ms": 120,
    "isp": "Example ISP",
    "server_name": "Example",
    "server_location": "Chicago, IL",
    "server_country": "United States",
    "server_host": "speedtest.example.net",
}


class PacketSlapperTests(unittest.TestCase):
    def test_loaded_latency_metrics(self):
        rendered = _scrape({
            "last_attempt_timestamp_seconds": 1761350400,
            "last_attempt_success": 1,
            "last_success_timestamp_seconds": 1761350400,
            "result": RESULT,
        })
        self.assertIn("# TYPE dispatcharr_speedtest_download_latency_ms gauge", rendered)
        self.assertIn("dispatcharr_speedtest_download_latency_ms 45.2", rendered)
        self.assertIn("dispatcharr_speedtest_upload_latency_ms 120", rendered)
        self.assertIn("dispatcharr_speedtest_download_mbps 912.4", rendered)

    def test_last_skip_timestamp(self):
        rendered = _scrape({
            "last_attempt_timestamp_seconds": 1761350400,
            "last_attempt_success": 1,
            "last_success_timestamp_seconds": 1761350400,
            "last_skip_timestamp_seconds": 1761354000,
            "result": RESULT,
        })
        self.assertIn("dispatcharr_speedtest_last_skip_timestamp_seconds 1761354000", rendered)

    def test_skip_before_any_attempt(self):
        rendered = _scrape({"last_skip_timestamp_seconds": 1761354000})
        self.assertIn("dispatcharr_speedtest_last_skip_timestamp_seconds 1761354000", rendered)
        self.assertNotIn("dispatcharr_speedtest_download_mbps", rendered)

    def test_older_payload_omits_new_metrics(self):
        old = {key: value for key, value in RESULT.items()
               if key not in ("download_latency_ms", "upload_latency_ms")}
        rendered = _scrape({
            "last_attempt_timestamp_seconds": 1761350400,
            "last_attempt_success": 1,
            "last_success_timestamp_seconds": 1761350400,
            "result": old,
        })
        self.assertIn("dispatcharr_speedtest_latency_ms 9.1", rendered)
        self.assertNotIn("download_latency_ms", rendered)
        self.assertNotIn("upload_latency_ms", rendered)
        self.assertNotIn("last_skip_timestamp_seconds", rendered)

    def test_unreported_loaded_latency_is_omitted(self):
        result = dict(RESULT, download_latency_ms=None, upload_latency_ms=None)
        rendered = _scrape({"last_attempt_success": 1, "result": result})
        self.assertNotIn("download_latency_ms", rendered)
        self.assertNotIn("upload_latency_ms", rendered)

    def test_bufferbloat_vpn_and_room_for(self):
        result = dict(RESULT, bufferbloat_ms=111.3, bufferbloat_grade="C", via_vpn=True,
                      capacity_viewers=3, capacity_streams=90)
        rendered = _scrape({"last_attempt_success": 1, "result": result})
        self.assertIn("dispatcharr_speedtest_bufferbloat_ms 111.3", rendered)
        self.assertIn('dispatcharr_speedtest_bufferbloat_grade_info{grade="C"} 1', rendered)
        self.assertIn("dispatcharr_speedtest_via_vpn 1", rendered)
        self.assertIn("dispatcharr_speedtest_capacity_remote_viewers 3", rendered)
        self.assertIn("dispatcharr_speedtest_capacity_provider_streams 90", rendered)

    def test_not_via_vpn_is_zero(self):
        rendered = _scrape({"last_attempt_success": 1, "result": dict(RESULT, via_vpn=False)})
        self.assertIn("dispatcharr_speedtest_via_vpn 0", rendered)

    def test_alerts(self):
        rendered = _scrape({
            "last_attempt_success": 1,
            "result": RESULT,
            "alerts": {"vpn": 0, "upload": 1, "failed": 0},
        })
        self.assertIn("# TYPE dispatcharr_speedtest_alert_active gauge", rendered)
        self.assertIn('dispatcharr_speedtest_alert_active{alert="upload"} 1', rendered)
        self.assertIn('dispatcharr_speedtest_alert_active{alert="vpn"} 0', rendered)
        self.assertIn('dispatcharr_speedtest_alert_active{alert="failed"} 0', rendered)

    def test_outage_in_progress(self):
        rendered = _scrape({"outage": {
            "active": 1, "since_timestamp_seconds": 1761350400, "last_7d": 2,
            "last_duration_seconds": 900, "last_end_timestamp_seconds": 1761340000,
        }})
        self.assertIn("dispatcharr_speedtest_outage_active 1", rendered)
        self.assertIn("dispatcharr_speedtest_outage_since_timestamp_seconds 1761350400", rendered)
        self.assertIn("dispatcharr_speedtest_outages_last_7d 2", rendered)
        self.assertIn("dispatcharr_speedtest_last_outage_duration_seconds 900", rendered)
        self.assertIn("dispatcharr_speedtest_last_outage_end_timestamp_seconds 1761340000", rendered)

    def test_no_outage_yet(self):
        rendered = _scrape({"outage": {
            "active": 0, "since_timestamp_seconds": None, "last_7d": 0,
            "last_duration_seconds": None, "last_end_timestamp_seconds": None,
        }})
        self.assertIn("dispatcharr_speedtest_outage_active 0", rendered)
        self.assertIn("dispatcharr_speedtest_outages_last_7d 0", rendered)
        self.assertNotIn("outage_since_timestamp_seconds", rendered)
        self.assertNotIn("last_outage_duration_seconds", rendered)

    def test_older_packet_slapper_has_none_of_the_new_metrics(self):
        rendered = _scrape({"last_attempt_success": 1, "result": RESULT})
        for name in ("bufferbloat", "via_vpn", "capacity_", "alert_active", "outage"):
            self.assertNotIn(name, rendered)


if __name__ == "__main__":
    unittest.main()
