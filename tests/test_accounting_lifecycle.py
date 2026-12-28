"""Cross-collector accounting tests using Dispatcharr-shaped Redis fixtures."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from fakes import FakeRedis

CHANNEL_UUID = "00000000-0000-0000-0000-000000000001"


class AccountingLifecycleTests(unittest.TestCase):
    def setUp(self):
        package = types.ModuleType("accounting_lifecycle_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = type("ChannelMetadataField", (), {
            name: name.lower() for name in (
                "STREAM_ID", "INIT_TIME", "STREAM_PROFILE", "VIDEO_CODEC", "RESOLUTION",
                "SOURCE_FPS", "VIDEO_BITRATE", "FFMPEG_OUTPUT_BITRATE", "FFMPEG_SPEED",
                "CUSHION_REMAINING", "TOTAL_BYTES", "STATE", "M3U_PROFILE",
            )
        })
        account = types.SimpleNamespace(name="Provider", account_type="M3U")
        profile = types.SimpleNamespace(id=7, name="Default", max_streams=10, m3u_account=account)
        channel = types.SimpleNamespace(
            id=1, uuid=CHANNEL_UUID, name="Channel", channel_number=42, channel_group=None,
            logo=None, epg_data=None, streams=MagicMock(), get_stream_profile=lambda: None,
        )
        channel.streams.count.return_value = 1
        preview = types.SimpleNamespace(id=10, name="Preview")
        live = types.SimpleNamespace(id=20, name="Live", m3u_account=account)
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        channels.Channel.DoesNotExist = type("ChannelDoesNotExist", (Exception,), {})

        def get_channel(**kwargs):
            if kwargs.get("id") == 1 or kwargs.get("uuid") == CHANNEL_UUID:
                return channel
            raise channels.Channel.DoesNotExist()

        channels.Channel.objects.get.side_effect = get_channel
        channels.Channel.objects.select_related.return_value.get.side_effect = get_channel
        channels.Stream = MagicMock()
        channels.Stream.DoesNotExist = type("StreamDoesNotExist", (Exception,), {})
        channels.Stream.objects.select_related.return_value.get.return_value = live
        channels.Stream.objects.filter.side_effect = lambda stream_hash: types.SimpleNamespace(
            first=lambda: preview if stream_hash == "previewhash" else None
        )
        channels.ChannelStream = MagicMock()
        channels.ChannelStream.objects.get.return_value.order = 0
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()
        m3u.M3UAccountProfile.objects.all.return_value = [profile]
        m3u.M3UAccountProfile.objects.get.return_value = profile
        m3u.M3UAccountProfile.objects.select_related.return_value.get.return_value = profile
        vod = types.ModuleType("apps.vod.models")
        vod.Movie = type("Movie", (), {"DoesNotExist": type("MovieMissing", (Exception,), {})})
        vod.Episode = type("Episode", (), {"DoesNotExist": type("EpisodeMissing", (Exception,), {})})
        patcher = patch.dict(sys.modules, {
            "accounting_lifecycle_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.m3u": types.ModuleType("apps.m3u"),
            "apps.m3u.models": m3u,
            "apps.vod": types.ModuleType("apps.vod"),
            "apps.vod.models": vod,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.streams = importlib.import_module("accounting_lifecycle_exporter.collectors.streams")
        self.clients = importlib.import_module("accounting_lifecycle_exporter.collectors.clients")
        self.accounts = importlib.import_module("accounting_lifecycle_exporter.collectors.accounts")
        self.writer_class = importlib.import_module("accounting_lifecycle_exporter.metrics.writer").MetricsWriter

    def test_combined_counts_across_shared_viewer_and_slot_lifecycles(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                redis = FakeRedis(
                    values={"channel_stream:1": "20", "stream_profile:10:preview": "7"},
                    hashes={
                        f"live:channel:{CHANNEL_UUID}:metadata": {"m3u_profile": "7", "state": "active"},
                        "live:channel:previewhash:metadata": {"state": "active"},
                        f"live:channel:{CHANNEL_UUID}:clients:hls": {"output_format": "hls", "user_id": "0"},
                        "live:channel:previewhash:clients:a": {"user_id": "0"},
                        "live:channel:previewhash:clients:b": {"user_id": "0"},
                        "vod_persistent_connection:vod_1": {"m3u_profile_id": "7", "active_streams": "1"},
                        "timeshift:pool:catchup": {"profile_id": "7", "hold:a": "1", "hold:b": "1"},
                    },
                    sets={
                        f"live:channel:{CHANNEL_UUID}:clients": {"hls"},
                        "live:channel:previewhash:clients": {"a", "b"},
                    },
                    decode_responses=decoded,
                )
                context = types.SimpleNamespace(
                    redis_client=redis, settings={}, timestamp=100,
                    timeshift_data={"timeshift_sessions": [{
                        "channel_id": 1, "stats_channel_id": "catchup",
                        "connections": [{"client_id": "catchup-client"}],
                    }]},
                )

                def scrape():
                    writer = self.writer_class()
                    self.streams.collect_stream_metrics(context, writer)
                    self.clients.collect_client_metrics(context, writer)
                    self.accounts.collect_profile_metrics(context, writer)
                    return "\n".join(writer.drain())

                def check(output, streams, clients, reservations):
                    self.assertIn(f"dispatcharr_active_streams {streams}\n", output + "\n")
                    self.assertIn(f"dispatcharr_active_clients {clients}\n", output + "\n")
                    self.assertIn(
                        f'dispatcharr_profile_connections{{profile_id="7",profile_name="Default",account_name="Provider"}} {reservations}',
                        output,
                    )

                check(scrape(), 4, 5, 4)
                redis.sets["live:channel:previewhash:clients"].remove("a")
                del redis.hashes["timeshift:pool:catchup"]["hold:a"]
                check(scrape(), 4, 4, 4)
                del redis.hashes["live:channel:previewhash:metadata"]
                del redis.values["stream_profile:10:preview"]
                redis.sets["live:channel:previewhash:clients"].clear()
                del redis.hashes["timeshift:pool:catchup"]["hold:b"]
                context.timeshift_data = {"timeshift_sessions": []}
                check(scrape(), 2, 2, 2)


if __name__ == "__main__":
    unittest.main()
