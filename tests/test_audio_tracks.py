"""Audio track normalization and timeshift integration tests."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch


class AudioTrackTests(unittest.TestCase):
    def setUp(self):
        package = types.ModuleType("audio_test_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = types.SimpleNamespace()
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        channels.Channel.objects.select_related.return_value.get.side_effect = LookupError()
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()
        patcher = patch.dict(sys.modules, {
            "audio_test_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.m3u": types.ModuleType("apps.m3u"),
            "apps.m3u.models": m3u,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.audio = importlib.import_module("audio_test_exporter.collectors.streams.audio")
        self.timeshift = importlib.import_module("audio_test_exporter.collectors.streams.timeshift")
        self.shared = importlib.import_module("audio_test_exporter.collectors.streams.shared")
        self.writer_class = importlib.import_module("audio_test_exporter.metrics.writer").MetricsWriter

    def render(self, data):
        writer = self.writer_class()
        families = self.shared.stream_families(writer)
        self.audio.collect_audio(families, [("type", "live"), ("channel_uuid", "ch")], data)
        return "\n".join(writer.drain())

    def test_legacy_fields_and_malformed_list(self):
        output = self.render({
            "audio_streams": "not json", "audio_codec": "AC3", "audio_language": "ENG",
            "audio_channels": "stereo", "audio_bitrate": "96", "sample_rate": "48000",
        })
        self.assertIn('track="position:0",codec="ac3",language="eng"} 1', output)
        self.assertIn('track="position:0"} 2', output)
        self.assertIn('track="position:0"} 96000', output)
        self.assertIn('track="position:0"} 48000', output)
        self.assertEqual(self.render({}), "")

    def test_track_selectors_bounded_values_and_private_fields(self):
        tracks = [
            {"index": 1, "audio_codec": "aac", "audio_language": "en-US", "audio_channels": "quad",
             "audio_bitrate": "NaN", "sample_rate": "-1", "url": "secret"},
            {"index": 1, "audio_codec": "aac"},
            {"pid": 257, "audio_codec": "codec/secret", "audio_language": "invalid"},
        ] + [{"index": i} for i in range(40)]
        output = self.render({"audio_streams": tracks})
        self.assertEqual(output.count('track="index:1",codec='), 1)
        self.assertIn('track="index:1",codec="aac",language="und"} 1', output)
        self.assertIn('track="pid:257",codec="unknown",language="und"} 1', output)
        self.assertIn('track="index:1"} 4', output)
        self.assertNotIn("secret", output)
        self.assertNotIn("audio_bitrate_bps", output)
        self.assertNotIn("audio_sample_rate_hz", output)
        self.assertNotIn('track="index:39"', output)

    def test_timeshift_session_track_list(self):
        context = types.SimpleNamespace(
            settings={}, timestamp=100, redis_client=None,
            timeshift_data={"timeshift_sessions": [{
                "channel_id": 1, "stats_channel_id": "session", "connections": [],
                "audio_streams": [{"pid": 257, "audio_codec": "eac3", "audio_language": "fra",
                                   "audio_channels": "5.1", "audio_bitrate": 384, "sample_rate": 48000}],
            }]},
        )
        writer = self.writer_class()
        totals = {"all": 0, "timeshift": 0}
        self.timeshift.collect(context, self.shared.stream_families(writer), totals)
        output = "\n".join(writer.drain())
        self.assertEqual(totals, {"all": 1, "timeshift": 1})
        self.assertIn('type="timeshift",channel_uuid="session",channel_number="N/A",track="pid:257",codec="eac3",language="fra"} 1', output)
        self.assertIn('track="pid:257"} 384000', output)


if __name__ == "__main__":
    unittest.main()
