"""Regression tests for live stream speed and buffer budget metrics."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from fakes import FakeRedis


class LiveStreamHealthTests(unittest.TestCase):
    def setUp(self):
        root = pathlib.Path(__file__).resolve().parents[1] / "src"
        package = types.ModuleType("live_health_exporter")
        package.__path__ = [str(root)]

        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = type("ChannelMetadataField", (), {
            name: name.lower() for name in (
                "STREAM_ID", "INIT_TIME", "STREAM_PROFILE", "VIDEO_CODEC",
                "RESOLUTION", "SOURCE_FPS", "VIDEO_BITRATE", "FFMPEG_OUTPUT_BITRATE",
                "FFMPEG_SPEED", "CUSHION_REMAINING", "TOTAL_BYTES", "STATE", "M3U_PROFILE",
            )
        })
        channel = types.SimpleNamespace(
            id=1, uuid="channel-uuid", name="Channel", channel_number=42,
            channel_group=None, logo=None, epg_data=None, streams=MagicMock(),
            get_stream_profile=lambda: None,
        )
        channel.streams.count.return_value = 1
        stream = types.SimpleNamespace(name="Stream", m3u_account=None)
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        channels.Channel.objects.select_related.return_value.get.return_value = channel
        channels.Channel.DoesNotExist = type("ChannelDoesNotExist", (Exception,), {})
        channels.Stream = MagicMock()
        channels.Stream.objects.select_related.return_value.get.return_value = stream
        channels.Stream.DoesNotExist = type("StreamDoesNotExist", (Exception,), {})
        channels.ChannelStream = MagicMock()
        channels.ChannelStream.objects.get.return_value.order = 0
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()

        self.modules = patch.dict(sys.modules, {
            "live_health_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.m3u": types.ModuleType("apps.m3u"),
            "apps.m3u.models": m3u,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        })
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.live = importlib.import_module("live_health_exporter.collectors.streams.live")
        self.shared = importlib.import_module("live_health_exporter.collectors.streams.shared")
        self.writer_class = importlib.import_module("live_health_exporter.metrics.writer").MetricsWriter

    def collect(self, fields, decoded=True):
        redis = FakeRedis(
            values={"channel_stream:1": "7"},
            hashes={"live:channel:channel-uuid:metadata": fields},
            decode_responses=decoded,
        )
        context = types.SimpleNamespace(redis_client=redis, settings={}, timestamp=100)
        writer = self.writer_class()
        self.live.collect(context, self.shared.stream_families(writer), {"all": 0, "live": 0})
        return "\n".join(writer.drain())

    def test_budget_and_speed_include_zero_with_decoded_and_byte_redis(self):
        for decoded in (True, False):
            with self.subTest(decoded=decoded):
                output = self.collect({"ffmpeg_speed": "0", "cushion_remaining": "0"}, decoded)
                self.assertIn('dispatcharr_stream_buffering_speed{type="live",channel_uuid="channel-uuid",channel_number="42"} 0', output)
                self.assertIn('dispatcharr_stream_buffer_budget_seconds{type="live",channel_uuid="channel-uuid",channel_number="42"} 0', output)

    def test_positive_values_and_legacy_speed_suffix(self):
        output = self.collect({"ffmpeg_speed": "1.02x", "cushion_remaining": "4.2"})
        self.assertIn('channel_number="42"} 1.02', output)
        self.assertIn('channel_number="42"} 4.2', output)

    def test_unavailable_or_invalid_values_are_not_emitted(self):
        for fields in ({}, {"ffmpeg_speed": "", "cushion_remaining": ""},
                       {"ffmpeg_speed": "invalid", "cushion_remaining": "NaN"}):
            with self.subTest(fields=fields):
                output = self.collect(fields)
                self.assertNotIn("dispatcharr_stream_buffering_speed", output)
                self.assertNotIn("dispatcharr_stream_buffer_budget_seconds", output)
                self.assertIn("dispatcharr_stream_metadata", output)

    def test_budget_disappears_when_upstream_stops_reporting_it(self):
        self.assertIn("dispatcharr_stream_buffer_budget_seconds", self.collect({"cushion_remaining": "6"}))
        self.assertNotIn("dispatcharr_stream_buffer_budget_seconds", self.collect({"ffmpeg_speed": "1"}))


if __name__ == "__main__":
    unittest.main()
