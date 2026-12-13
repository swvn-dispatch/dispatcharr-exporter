"""Stream Usage integration payload and metric rendering tests."""
import json
import pathlib
import sys
import unittest
from types import SimpleNamespace

from stream_usage_payloads import PAYLOADS

import types
root = pathlib.Path(__file__).resolve().parents[1] / 'src'
for name, directory in (('exporter', root), ('exporter.integrations', root / 'integrations'),
                        ('exporter.metrics', root / 'metrics')):
    package = types.ModuleType(name)
    package.__path__ = [str(directory)]
    sys.modules[name] = package
import importlib.util
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
load('exporter.utils', root / 'utils.py')
writer_module = load('exporter.metrics.writer', root / 'metrics/writer.py')
load('exporter.integrations.base', root / 'integrations/base.py')
usage_module = load('exporter.integrations.stream_usage', root / 'integrations/stream_usage.py')
collect_metrics, REDIS_KEY = usage_module.collect_metrics, usage_module.REDIS_KEY
MetricsWriter = writer_module.MetricsWriter


class Redis:
    def __init__(self, raw):
        self.raw = raw

    def get(self, key):
        assert key == REDIS_KEY
        return self.raw


def valid_state():
    return {'v': 1, 'last_poll': 100, 'totals': {'out': 80, 'in': 30},
            'periods': {p: {'out': 80, 'in': 30} for p in ('hour', 'today', 'week', 'month')},
            'users': {'out': [{'username': 'viewer', 'bytes': 80}], 'in': []},
            'channels': {'out': [{'channel': 'News', 'bytes': 80}], 'in': []}}


def render(raw, redis=True):
    writer = MetricsWriter()
    collect_metrics(SimpleNamespace(redis_client=Redis(raw) if redis else None), writer)
    return writer.drain()


class IntegrationTests(unittest.TestCase):
    def test_legacy_payload_matches_baseline(self):
        expected = [
            '# HELP dispatcharr_usage_bytes_total Lifetime sampled stream bytes',
            '# TYPE dispatcharr_usage_bytes_total counter',
            '# HELP dispatcharr_usage_user_bytes_total Lifetime sampled bytes by user',
            '# TYPE dispatcharr_usage_user_bytes_total counter',
            '# HELP dispatcharr_usage_channel_bytes_total Lifetime sampled bytes by channel',
            '# TYPE dispatcharr_usage_channel_bytes_total counter',
            '# HELP dispatcharr_usage_period_bytes Sampled bytes in period',
            '# TYPE dispatcharr_usage_period_bytes gauge',
            '# HELP dispatcharr_usage_last_poll_timestamp_seconds Last Stream Usage poll Unix timestamp',
            '# TYPE dispatcharr_usage_last_poll_timestamp_seconds gauge',
            'dispatcharr_usage_bytes_total{direction="out"} 300',
            'dispatcharr_usage_user_bytes_total{username="viewer",direction="out"} 300',
            'dispatcharr_usage_channel_bytes_total{channel="News",direction="out"} 300',
            *[f'dispatcharr_usage_period_bytes{{period="{period}",direction="out"}} 300'
              for period in ('hour', 'today', 'week', 'month')],
            'dispatcharr_usage_bytes_total{direction="in"} 100',
            'dispatcharr_usage_channel_bytes_total{channel="News",direction="in"} 100',
            *[f'dispatcharr_usage_period_bytes{{period="{period}",direction="in"}} 100'
              for period in ('hour', 'today', 'week', 'month')],
            'dispatcharr_usage_last_poll_timestamp_seconds 1794182400',
            '',
        ]
        self.assertEqual(render(PAYLOADS['legacy']), expected)

    def test_watch_and_cap_payload(self):
        lines = render(PAYLOADS['pace'])
        legacy = render(PAYLOADS['legacy'])
        self.assertEqual(lines[:len(legacy)], legacy)
        expected = (
            ('dispatcharr_usage_watch_seconds_total', 'counter', '', 60),
            ('dispatcharr_usage_user_watch_seconds_total', 'counter', '{username="viewer"}', 60),
            ('dispatcharr_usage_channel_watch_seconds_total', 'counter', '{channel="News"}', 60),
            ('dispatcharr_usage_cap_bytes', 'gauge', '', 1000),
            ('dispatcharr_usage_cap_warn_bytes', 'gauge', '', 800),
            ('dispatcharr_usage_cap_used_bytes', 'gauge', '', 400),
            ('dispatcharr_usage_cap_projected_bytes', 'gauge', '', 1500),
            ('dispatcharr_usage_cap_state', 'gauge', '', 1),
        )
        for name, kind, labels, value in expected:
            with self.subTest(metric=name):
                self.assertIn(f'# TYPE {name} {kind}', lines)
                self.assertIn(f'{name}{labels} {value}', lines)

    def test_watch_total_survives_missing_lists(self):
        raw = PAYLOADS['watch_lists_dropped']
        self.assertGreater(len(raw), 60 * 1024)
        self.assertLessEqual(len(raw), 64 * 1024)
        lines = '\n'.join(render(raw))
        self.assertIn('dispatcharr_usage_bytes_total{direction="out"} 10', lines)
        self.assertIn('dispatcharr_usage_watch_seconds_total 10', lines)
        self.assertIn('dispatcharr_usage_cap_bytes 1000', lines)
        self.assertNotIn('dispatcharr_usage_user_watch_seconds_total', lines)
        self.assertNotIn('dispatcharr_usage_channel_watch_seconds_total', lines)

    def test_malformed_optional_sections_are_independent(self):
        for group, key, metric, values in (
            ('totals', 'watch', 'dispatcharr_usage_watch_seconds_total', (True, -1, '60')),
            ('users', 'watch', 'dispatcharr_usage_user_watch_seconds_total', (
                {'username': 'viewer', 'seconds': 60},
                [{'username': 'viewer', 'seconds': 60}, {'username': 'other', 'seconds': True}],
                [{'username': str(index), 'seconds': 1} for index in range(102)],
            )),
            ('channels', 'watch', 'dispatcharr_usage_channel_watch_seconds_total', (
                [{'channel': 'News', 'bytes': 60}], [{'seconds': 60}],
            )),
            (None, 'cap', 'dispatcharr_usage_cap_', ([], {'limit_bytes': 1000})),
        ):
            for value in values:
                with self.subTest(group=group, key=key, value_type=type(value).__name__):
                    state = json.loads(PAYLOADS['pace'])
                    section = state if group is None else state[group]
                    section[key] = value
                    expected = [line for line in render(PAYLOADS['pace']) if metric not in line]
                    self.assertEqual(render(json.dumps(state)), expected)

    def test_malformed_cap_fields_skip_all_cap_gauges(self):
        for key, value in (
            ('limit_bytes', -1), ('warn_bytes', '800'), ('used_bytes', True),
            ('projected_bytes', 1500.5), ('state_code', 4), ('state_code', False),
        ):
            with self.subTest(key=key, value=value):
                state = json.loads(PAYLOADS['pace'])
                state['cap'][key] = value
                expected = [line for line in render(PAYLOADS['pace']) if 'dispatcharr_usage_cap_' not in line]
                self.assertEqual(render(json.dumps(state)), expected)

    def test_null_projection_only_omits_projection(self):
        lines = '\n'.join(render(PAYLOADS['null_projection']))
        self.assertIn('dispatcharr_usage_cap_bytes 1000', lines)
        self.assertIn('dispatcharr_usage_cap_warn_bytes 800', lines)
        self.assertIn('dispatcharr_usage_cap_used_bytes 400', lines)
        self.assertIn('dispatcharr_usage_cap_state 0', lines)
        self.assertNotIn('dispatcharr_usage_cap_projected_bytes', lines)

    def test_payload_limit_and_producer_fallback(self):
        at_limit = PAYLOADS['at_limit']
        self.assertEqual(len(at_limit), 65536)
        at_limit_lines = render(at_limit)
        self.assertIn('dispatcharr_usage_cap_bytes 1000', at_limit_lines)
        self.assertIn('dispatcharr_usage_watch_seconds_total 0', at_limit_lines)
        self.assertEqual(render(at_limit + b' '), [])

        fallback = PAYLOADS['cap_dropped']
        self.assertLess(len(fallback), 65536)
        lines = '\n'.join(render(fallback))
        self.assertIn('dispatcharr_usage_bytes_total{direction="out"} 1', lines)
        self.assertNotIn('dispatcharr_usage_cap_', lines)
        self.assertNotIn('watch_seconds_total', lines)

        self.assertEqual(len(PAYLOADS['over_limit']), 65537)
        self.assertEqual(render(PAYLOADS['over_limit']), [])

    def test_cap_warning_threshold_changes_gauge_and_state(self):
        for fixture, used, threshold, state in (
            ('warn_70', 800, 700, 2), ('warn_90', 800, 900, 0), ('over', 1000, 800, 3),
        ):
            with self.subTest(fixture=fixture):
                lines = render(PAYLOADS[fixture])
                self.assertIn(f'dispatcharr_usage_cap_used_bytes {used}', lines)
                self.assertIn(f'dispatcharr_usage_cap_warn_bytes {threshold}', lines)
                self.assertIn(f'dispatcharr_usage_cap_state {state}', lines)

    def test_documented_alert_matches_pace_below_warning_threshold(self):
        docs = (root.parent / 'INTEGRATIONS.md').read_text()
        _, metric, comparison, threshold = next(
            line.split() for line in docs.splitlines() if 'expr: dispatcharr_usage_cap_state' in line
        )
        samples = dict(line.split() for line in render(PAYLOADS['pace'])
                       if line.startswith('dispatcharr_usage_cap_'))
        self.assertEqual(comparison, '>=')
        self.assertEqual(int(samples[metric]), 1)
        self.assertGreaterEqual(int(samples[metric]), int(threshold))
        self.assertLess(int(samples['dispatcharr_usage_cap_used_bytes']), int(samples['dispatcharr_usage_cap_warn_bytes']))
        self.assertGreater(int(samples['dispatcharr_usage_cap_projected_bytes']), int(samples['dispatcharr_usage_cap_bytes']))

    def test_metrics_and_bad_payload(self):
        state = valid_state()
        rendered = '\n'.join(render(json.dumps(state).encode()))
        self.assertIn('dispatcharr_usage_bytes_total{direction="out"} 80', rendered)
        self.assertIn('dispatcharr_usage_user_bytes_total{username="viewer",direction="out"} 80', rendered)
        self.assertIn('dispatcharr_usage_channel_bytes_total{channel="News",direction="out"} 80', rendered)
        self.assertIn('dispatcharr_usage_period_bytes{period="month",direction="in"} 30', rendered)
        self.assertIn('dispatcharr_usage_last_poll_timestamp_seconds 100', rendered)
        for raw in (None, b'{bad', b'x'*65537, json.dumps({**state, 'v': 2}).encode()):
            self.assertEqual(render(raw), [])

    def test_malformed_field_drops_whole_snapshot(self):
        # One bad value anywhere, including after valid entries, must not leave partial series behind.
        for mutate in (lambda s: s['totals'].update(out=-1),
                       lambda s: s['totals'].update(out=True),
                       lambda s: s['periods']['month'].update({'in': '30'}),
                       lambda s: s['users']['out'].append({'username': 'second', 'bytes': -5}),
                       lambda s: s['channels']['out'].append({'bytes': 10}),
                       lambda s: s['channels'].update({'in': [{'channel': f'c{i}', 'bytes': 1} for i in range(102)]}),
                       lambda s: s.update(last_poll='100')):
            state = valid_state()
            mutate(state)
            self.assertEqual(render(json.dumps(state).encode()), [])

    def test_missing_section_or_redis(self):
        for section in ('totals', 'periods', 'users', 'channels', 'last_poll'):
            state = valid_state()
            del state[section]
            with self.assertLogs(usage_module.logger, 'WARNING'):
                self.assertEqual(render(json.dumps(state).encode()), [])
        self.assertEqual(render(json.dumps(valid_state()).encode(), redis=False), [])

    def test_decoded_redis_string(self):
        rendered = '\n'.join(render(json.dumps(valid_state())))
        self.assertIn('dispatcharr_usage_bytes_total{direction="in"} 30', rendered)


if __name__ == '__main__':
    unittest.main()
