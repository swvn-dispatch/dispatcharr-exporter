"""Effective channel metadata regression tests."""

import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch


class ChannelOverrideTests(unittest.TestCase):
    def setUp(self):
        package = types.ModuleType("channel_override_exporter")
        package.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "src")]
        db_models = types.ModuleType("django.db.models")
        db_models.Count = lambda name: name
        constants = types.ModuleType("apps.proxy.live_proxy.constants")
        constants.ChannelMetadataField = types.SimpleNamespace()
        patcher = patch.dict(sys.modules, {
            "channel_override_exporter": package,
            "apps": types.ModuleType("apps"),
            "apps.proxy": types.ModuleType("apps.proxy"),
            "apps.proxy.live_proxy": types.ModuleType("apps.proxy.live_proxy"),
            "apps.proxy.live_proxy.constants": constants,
            "django": types.ModuleType("django"),
            "django.db": types.ModuleType("django.db"),
            "django.db.models": db_models,
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.channels = importlib.import_module("channel_override_exporter.collectors.channels")
        self.effective = importlib.import_module("channel_override_exporter.collectors.channel_values").effective
        self.writer_class = importlib.import_module("channel_override_exporter.metrics.writer").MetricsWriter

    def test_channel_info_uses_overrides_and_falls_back_per_field(self):
        raw_group = types.SimpleNamespace(name="Original")
        override_group = types.SimpleNamespace(name="Override Group")
        overridden = types.SimpleNamespace(
            id=1, uuid="one", channel_number=10, name="Raw", channel_group=raw_group,
            tvg_id="raw-id", source_count=2, is_catchup=False, catchup_days=0,
            override=types.SimpleNamespace(name="", channel_number=0, channel_group=override_group, tvg_id="new-id"),
        )
        ordinary = types.SimpleNamespace(
            id=2, uuid="two", channel_number=20, name="Ordinary", channel_group=raw_group,
            tvg_id="ordinary-id", source_count=1, is_catchup=False, catchup_days=0,
        )
        queryset = MagicMock()
        queryset.exists.return_value = True
        queryset.__iter__.return_value = iter([overridden, ordinary])
        channel_model = MagicMock()
        channel_model.objects.select_related.return_value.annotate.return_value.order_by.return_value = queryset
        writer = self.writer_class()
        self.channels._collect_channel_info_metrics(channel_model, writer)
        output = "\n".join(writer.drain())
        self.assertIn('channel_id="1",channel_number="0",channel_name=""', output)
        self.assertIn('channel_group="Override Group",tvg_id="new-id"', output)
        self.assertIn('channel_id="2",channel_number="20",channel_name="Ordinary"', output)
        self.assertIn('channel_group="Original",tvg_id="ordinary-id"', output)
        overridden.override.channel_group = None
        self.assertIs(self.effective(overridden, "channel_group"), raw_group)


if __name__ == "__main__":
    unittest.main()
