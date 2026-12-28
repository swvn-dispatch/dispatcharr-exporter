"""Catch-up EPG mapping regression tests."""

import importlib
import pathlib
import sys
import types
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch


class TimeshiftEpgTests(unittest.TestCase):
    def test_effective_epg_is_used_for_all_program_queries(self):
        package = types.ModuleType("timeshift_epg_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = types.SimpleNamespace()
        channels = types.ModuleType("apps.channels.models")
        channels.Channel = MagicMock()
        m3u = types.ModuleType("apps.m3u.models")
        m3u.M3UAccountProfile = MagicMock()
        epg_models = types.ModuleType("apps.epg.models")
        epg_models.ProgramData = MagicMock()
        anchor = datetime(2026, 12, 28, 12)
        program = types.SimpleNamespace(
            title="Programme", sub_title="", description="",
            start_time=datetime(2026, 12, 28, 11, tzinfo=timezone.utc),
            end_time=datetime(2026, 12, 28, 13, tzinfo=timezone.utc),
        )
        queryset = epg_models.ProgramData.objects.filter.return_value
        queryset.first.return_value = program
        queryset.order_by.return_value.first.return_value = None
        helpers = types.ModuleType("apps.timeshift.helpers")
        helpers.parse_catchup_timestamp = lambda value: anchor
        modules = {
            "timeshift_epg_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.channels": types.ModuleType("apps.channels"),
            "apps.channels.models": channels,
            "apps.m3u": types.ModuleType("apps.m3u"),
            "apps.m3u.models": m3u,
            "apps.epg": types.ModuleType("apps.epg"),
            "apps.epg.models": epg_models,
            "apps.timeshift": types.ModuleType("apps.timeshift"),
            "apps.timeshift.helpers": helpers,
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
        }
        with patch.dict(sys.modules, modules):
            timeshift = importlib.import_module("timeshift_epg_exporter.collectors.streams.timeshift")
            shared = importlib.import_module("timeshift_epg_exporter.collectors.streams.shared")
            writer_class = importlib.import_module("timeshift_epg_exporter.metrics.writer").MetricsWriter
            raw, override = object(), object()
            for raw_value, override_value, expected in (
                (raw, override, override),
                (None, override, override),
                (raw, None, raw),
                (None, None, None),
            ):
                with self.subTest(raw=raw_value, override=override_value):
                    channel = types.SimpleNamespace(
                        name="Channel", channel_number=1, channel_group=None, logo=None,
                        epg_data=raw_value, override=types.SimpleNamespace(epg_data=override_value),
                    )
                    channels.Channel.objects.select_related.return_value.get.return_value = channel
                    epg_models.ProgramData.objects.filter.reset_mock()
                    context = types.SimpleNamespace(
                        settings={}, timestamp=100, redis_client=None,
                        timeshift_data={"timeshift_sessions": [{
                            "channel_id": 1, "stats_channel_id": "session",
                            "programme_start": "202612281200", "connections": [],
                        }]},
                    )
                    writer = writer_class()
                    timeshift.collect(context, shared.stream_families(writer), {"all": 0, "timeshift": 0})
                    calls = epg_models.ProgramData.objects.filter.call_args_list
                    self.assertEqual(len(calls), 3 if expected is not None else 0)
                    self.assertTrue(all(call.kwargs["epg"] is expected for call in calls))
                    output = "\n".join(writer.drain())
                    if expected is None:
                        self.assertNotIn("dispatcharr_stream_programming", output)
                    else:
                        self.assertIn('current_title="Catchup-12-28-12:00: Programme"', output)
            selected = channels.Channel.objects.select_related.call_args.args
            self.assertIn("epg_data", selected)
            self.assertIn("override__epg_data", selected)


if __name__ == "__main__":
    unittest.main()
