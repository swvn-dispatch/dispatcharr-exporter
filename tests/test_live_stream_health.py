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
        self.channel = channel
        stream = types.SimpleNamespace(name="Stream", m3u_account=None)
        self.stream = stream
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        channels.Channel.objects.select_related.return_value.get.return_value = channel
        channels.Channel.DoesNotExist = type("ChannelDoesNotExist", (Exception,), {})
        channels.Stream = MagicMock()
        self.stream_model = channels.Stream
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

    def test_audio_tracks_from_byte_and_decoded_live_metadata(self):
        fields = {
            "audio_streams": '[{"index":1,"audio_codec":"AAC","audio_language":"ENG",'
                             '"audio_channels":"5.1","audio_bitrate":192,"sample_rate":48000}]'
        }
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                output = self.collect(fields, decoded)
                self.assertIn('track="index:1",codec="aac",language="eng"} 1', output)
                self.assertIn('track="index:1"} 6', output)
                self.assertIn('track="index:1"} 192000', output)
                self.assertIn('track="index:1"} 48000', output)

    def test_join_prebuffer_observation_validity_and_persistence(self):
        sample = 'dispatcharr_stream_join_prebuffer_seconds{type="live",channel_uuid="channel-uuid",channel_number="42"}'
        for value, expected in ((0, "0"), (12.5, "12.5"), ("2.5", "2.5")):
            with self.subTest(value=value):
                self.stream.stream_stats = {"join_prebuffer_seconds": value}
                self.assertIn(f"{sample} {expected}", self.collect({}))
                self.assertIn(f"{sample} {expected}", self.collect({"state": "buffering"}))
        for stats in (None, {}, [], {"join_prebuffer_seconds": None},
                      {"join_prebuffer_seconds": ""}, {"join_prebuffer_seconds": "invalid"},
                      {"join_prebuffer_seconds": float("nan")}, {"join_prebuffer_seconds": float("inf")},
                      {"join_prebuffer_seconds": -1}, {"join_prebuffer_seconds": True}):
            with self.subTest(stats=stats):
                self.stream.stream_stats = stats
                output = self.collect({})
                self.assertNotIn("dispatcharr_stream_join_prebuffer_seconds", output)
                self.assertIn("dispatcharr_stream_metadata", output)

    def test_join_prebuffer_follows_active_stream_switch(self):
        first = types.SimpleNamespace(name="First", m3u_account=None, stream_stats={"join_prebuffer_seconds": 5})
        second = types.SimpleNamespace(name="Second", m3u_account=None, stream_stats={"join_prebuffer_seconds": 9})
        lookup = self.stream_model.objects.select_related.return_value.get
        lookup.side_effect = lambda id: {7: first, 8: second}[id]
        self.assertIn('channel_number="42"} 5', self.collect({}))
        self.assertIn('channel_number="42"} 9', self.collect({"stream_id": "8"}))
        self.assertEqual([call.kwargs["id"] for call in lookup.call_args_list], [7, 8])

    def test_overridden_channel_labels_logo_and_epg_mapping(self):
        raw_epg = object()
        override_epg = object()
        self.channel.epg_data = raw_epg
        self.channel.override = types.SimpleNamespace(
            name="Override", channel_number=0, channel_group=types.SimpleNamespace(name="Radio"),
            logo=types.SimpleNamespace(id=99), epg_data=override_epg,
        )
        models = types.ModuleType("apps.epg.models")
        models.ProgramData = MagicMock()
        models.ProgramData.objects.filter.return_value.first.return_value = None
        models.ProgramData.objects.filter.return_value.order_by.return_value.first.return_value = None
        timezone = types.ModuleType("django.utils.timezone")
        timezone.now = lambda: 100
        with patch.dict(sys.modules, {
            "apps.epg": types.ModuleType("apps.epg"),
            "apps.epg.models": models,
            "django": types.ModuleType("django"),
            "django.utils": types.ModuleType("django.utils"),
            "django.utils.timezone": timezone,
        }):
            output = self.collect({})
            self.channel.override.epg_data = None
            self.collect({})
        self.assertIn('channel_number="0"', output)
        self.assertIn('channel_name="Override"', output)
        self.assertIn('channel_group="Radio"', output)
        self.assertIn('logo_url="/api/channels/logos/99/cache/"', output)
        calls = models.ProgramData.objects.filter.call_args_list
        self.assertEqual(len(calls), 6)
        for call in calls[:3]:
            self.assertIs(call.kwargs["epg"], override_epg)
        for call in calls[3:]:
            self.assertIs(call.kwargs["epg"], raw_epg)


if __name__ == "__main__":
    unittest.main()
