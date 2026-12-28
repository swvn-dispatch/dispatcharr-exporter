"""Preview worker and viewer metric regression tests."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from fakes import FakeRedis


class PreviewMetricTests(unittest.TestCase):
    def setUp(self):
        package = types.ModuleType("preview_test_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = types.SimpleNamespace()
        channels = types.ModuleType("apps.channels.models")
        channels.Stream = MagicMock()
        self.stream = types.SimpleNamespace(id=10, name="Preview")
        channels.Stream.objects.filter.side_effect = lambda stream_hash: types.SimpleNamespace(
            first=lambda: self.stream if stream_hash == "abc123" else None
        )
        self.Channel = MagicMock()
        self.Channel.DoesNotExist = type("ChannelDoesNotExist", (Exception,), {})
        self.Channel.objects.get.side_effect = self.Channel.DoesNotExist()
        channels.Channel = self.Channel
        patcher = patch.dict(sys.modules, {
            "preview_test_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.preview = importlib.import_module("preview_test_exporter.collectors.streams.preview")
        self.clients = importlib.import_module("preview_test_exporter.collectors.clients")

    def test_workers_and_viewers_follow_separate_lifecycles(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                redis = FakeRedis(
                    hashes={
                        "live:channel:abc123:metadata": {"state": "active"},
                        "live:channel:abc123.p7:metadata": {"state": "waiting_for_clients"},
                        "live:channel:abc123.p8:metadata": {"state": "stopped"},
                        "live:channel:unknown:metadata": {"state": "active"},
                        "live:channel:abc123:clients:a": {"user_id": "0"},
                        "live:channel:abc123:clients:b": {"user_id": "0"},
                        "live:channel:abc123.p7:clients:c": {"user_id": "0"},
                    },
                    sets={
                        "live:channel:abc123:clients": {"a", "b"},
                        "live:channel:abc123.p7:clients": {"c"},
                    },
                    decode_responses=decoded,
                )
                context = types.SimpleNamespace(redis_client=redis, timestamp=100)
                families = {name: MagicMock() for name in (
                    "dispatcharr_stream_active_clients", "dispatcharr_stream_id",
                    "dispatcharr_stream_metadata",
                )}
                totals = {"all": 0, "preview": 0}
                self.preview.collect(context, families, totals)
                self.assertEqual(totals, {"all": 2, "preview": 2})
                calls = families["dispatcharr_stream_active_clients"].add.call_args_list
                self.assertEqual(sorted(call.args[0] for call in calls), [1, 2])
                client_families = {name: MagicMock() for name in
                                   ("info", "duration", "bytes", "average", "current")}
                self.assertEqual(self.clients._collect_live(context, client_families, self.Channel, {}), 3)
                for call in client_families["info"].add.call_args_list:
                    self.assertIn(("type", "preview"), call.args[0])
                    self.assertIn(dict(call.args[0])["channel_uuid"], ("abc123", "abc123.p7"))
                del redis.hashes["live:channel:abc123:metadata"]
                totals = {"all": 0, "preview": 0}
                self.preview.collect(context, families, totals)
                self.assertEqual(totals["preview"], 1)


if __name__ == "__main__":
    unittest.main()
