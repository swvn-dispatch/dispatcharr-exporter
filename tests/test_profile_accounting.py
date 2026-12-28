"""Regression tests for profile connection accounting."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from fakes import FakeRedis


class ProfileAccountingTests(unittest.TestCase):
    def setUp(self):
        package = types.ModuleType("profile_accounting_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = types.SimpleNamespace(M3U_PROFILE="m3u_profile")
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        channels.Channel.objects.get.return_value.uuid = "channel-uuid"
        modules = {
            "profile_accounting_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        }
        patcher = patch.dict(sys.modules, modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.accounts = importlib.import_module("profile_accounting_exporter.collectors.accounts")
        self.clients = importlib.import_module("profile_accounting_exporter.collectors.clients")

    def test_live_and_active_vod_are_counted_once_per_key(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                redis = FakeRedis(
                    values={"channel_stream:1": "10"},
                    hashes={
                        "live:channel:channel-uuid:metadata": {"m3u_profile": "7"},
                        "vod_persistent_connection:active": {"m3u_profile_id": "7", "active_streams": "2"},
                        "vod_persistent_connection:idle": {"m3u_profile_id": "7", "active_streams": "0"},
                        "vod_persistent_connection:missing": {"active_streams": "1"},
                        "timeshift:pool:session": {"profile_id": "7", "hold:one": "1"},
                    },
                    sets={"live:channel:channel-uuid:clients": {"one", "two"}},
                    decode_responses=decoded,
                )
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 3})

    def test_timeshift_counts_reserved_pool_entries_not_holds_or_idle_entries(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                hashes = {
                    "timeshift:pool:shared": {"profile_id": "7", "hold:a": "1", "hold:b": "1"},
                    "timeshift:pool:other": {"profile_id": "8", "hold:c": "1"},
                    "timeshift:pool:idle": {"profile_id": "7"},
                    "timeshift:pool:old-active": {"profile_id": "7", "busy": "1"},
                    "timeshift:pool:old-idle": {"profile_id": "7", "busy": "0"},
                    "timeshift:pool:missing": {"hold:a": "1"},
                    "timeshift:pool:invalid": {"profile_id": "invalid", "hold:a": "1"},
                    "timeshift:pool:shared:lock": {"profile_id": "7", "hold:a": "1"},
                }
                redis = FakeRedis(hashes=hashes, decode_responses=decoded)
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 2, 8: 1})
                del hashes["timeshift:pool:shared"]["hold:a"]
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 2, 8: 1})
                del hashes["timeshift:pool:shared"]["hold:b"]
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 1, 8: 1})

    def test_preview_reservations_count_once_until_assignment_removed(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                values = {
                    "channel_stream:1": "10",
                    "stream_profile:10": "7",
                    "stream_profile:10:preview": "7",
                    "stream_profile:10:p7": "7",
                    "stream_profile:10:p8": "8",
                    "stream_profile:11:preview": "0",
                    "stream_profile:12:preview": "invalid",
                    "stream_profile:13:p8": "7",
                    "stream_profile:14:p0": "7",
                    "stream_profile:15:preview:extra": "7",
                }
                redis = FakeRedis(
                    values=values,
                    hashes={"live:channel:channel-uuid:metadata": {"m3u_profile": "7"}},
                    sets={
                        "live:channel:hash:clients": {"viewer-a", "viewer-b"},
                        "live:channel:hash.p7:clients": {"viewer-c", "viewer-d"},
                    },
                    decode_responses=decoded,
                )
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 3, 8: 1})
                # A viewer disconnect or missing worker metadata does not release a slot.
                redis.sets.clear()
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 3, 8: 1})
                del values["stream_profile:10:preview"]
                del values["stream_profile:10:p7"]
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 1, 8: 1})

    def test_duplicate_redis_scan_does_not_double_count_preview(self):
        class DuplicateScanRedis(FakeRedis):
            def scan_iter(self, match="*"):
                keys = list(super().scan_iter(match=match))
                return iter(keys + keys)

        redis = DuplicateScanRedis(values={"stream_profile:10:preview": "7"})
        self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 1})

    def test_timeshift_reservation_updates_profile_connection_usage(self):
        profile = types.SimpleNamespace(
            id=7, name="Default", max_streams=4,
            m3u_account=types.SimpleNamespace(name="Provider", account_type="M3U"),
        )
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()
        m3u.M3UAccountProfile.objects.all.return_value = [profile]
        redis = FakeRedis(hashes={"timeshift:pool:session": {"profile_id": "7", "hold:a": "1"}})
        context = types.SimpleNamespace(redis_client=redis, timestamp=100)
        writer_class = importlib.import_module("profile_accounting_exporter.metrics.writer").MetricsWriter
        writer = writer_class()
        with patch.dict(sys.modules, {"apps.m3u": types.ModuleType("apps.m3u"), "apps.m3u.models": m3u}):
            self.accounts.collect_profile_metrics(context, writer)
        output = "\n".join(writer.drain())
        self.assertIn('dispatcharr_profile_connections{profile_id="7",profile_name="Default",account_name="Provider"} 1', output)
        self.assertIn('dispatcharr_profile_connection_usage{profile_id="7",profile_name="Default",account_name="Provider"} 0.25', output)

    def test_preview_reservation_updates_profile_connection_usage(self):
        profile = types.SimpleNamespace(
            id=7, name="Default", max_streams=4,
            m3u_account=types.SimpleNamespace(name="Provider", account_type="M3U"),
        )
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()
        m3u.M3UAccountProfile.objects.all.return_value = [profile]
        redis = FakeRedis(values={"stream_profile:10:preview": "7"})
        context = types.SimpleNamespace(redis_client=redis, timestamp=100)
        writer_class = importlib.import_module("profile_accounting_exporter.metrics.writer").MetricsWriter
        writer = writer_class()
        with patch.dict(sys.modules, {"apps.m3u": types.ModuleType("apps.m3u"), "apps.m3u.models": m3u}):
            self.accounts.collect_profile_metrics(context, writer)
        output = "\n".join(writer.drain())
        self.assertIn('dispatcharr_profile_connections{profile_id="7",profile_name="Default",account_name="Provider"} 1', output)
        self.assertIn('dispatcharr_profile_connection_usage{profile_id="7",profile_name="Default",account_name="Provider"} 0.25', output)

    def test_client_totals_keep_live_vod_and_timeshift_distinct(self):
        for decoded in (False, True):
            with self.subTest(decoded=decoded):
                redis = FakeRedis(
                    hashes={
                        "live:channel:00000000-0000-0000-0000-000000000001:clients:one": {"user_id": "0", "output_format": "hls"},
                        "live:channel:00000000-0000-0000-0000-000000000001:clients:two": {"user_id": "0", "output_format": "mpegts"},
                        "vod_persistent_connection:active": {"active_streams": "2"},
                        "vod_persistent_connection:idle": {"active_streams": "0"},
                    },
                    sets={"live:channel:00000000-0000-0000-0000-000000000001:clients": {"one", "two"}},
                    decode_responses=decoded,
                )
                context = types.SimpleNamespace(
                    redis_client=redis, timestamp=100,
                    timeshift_data={"timeshift_sessions": [{
                        "channel_id": 1, "stats_channel_id": "catchup",
                        "connections": [{"client_id": "a"}, {"client_id": "b"}],
                    }]},
                )
                channel = MagicMock()
                channel.objects.get.return_value.channel_number = 42
                families = {name: MagicMock() for name in
                            ("info", "duration", "bytes", "average", "current")}
                live = self.clients._collect_live(context, families, channel, {})
                vod = self.clients._collect_vod(context, families, {})
                timeshift = self.clients._collect_timeshift(context, families, channel)
                self.assertEqual((live, vod, timeshift), (2, 1, 2))
                self.assertEqual(families["info"].add.call_count, 5)


if __name__ == "__main__":
    unittest.main()
