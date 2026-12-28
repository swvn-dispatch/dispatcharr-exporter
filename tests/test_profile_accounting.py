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
                    },
                    sets={"live:channel:channel-uuid:clients": {"one", "two"}},
                    decode_responses=decoded,
                )
                self.assertEqual(self.accounts._profile_connection_counts(redis), {7: 2})


if __name__ == "__main__":
    unittest.main()
