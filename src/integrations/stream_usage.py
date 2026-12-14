"""Prometheus metrics published by the Stream Usage plugin."""
import json
import logging

from .base import Integration

REDIS_KEY = 'stream_usage:prometheus:latest'
MAX_PAYLOAD_BYTES = 64 * 1024
logger = logging.getLogger(__name__)


def collect_metrics(context, writer):
    if context.redis_client is None:
        return
    try:
        raw = context.redis_client.get(REDIS_KEY)
        if not raw or not isinstance(raw, (bytes, str)) or len(raw) > MAX_PAYLOAD_BYTES:
            return
        state = json.loads(raw)
        if not isinstance(state, dict) or state.get('v') != 1:
            return
        totals = state['totals']
        periods = state['periods']
        users = state['users']
        channels = state['channels']
        timestamp = state['last_poll']
        if not isinstance(totals, dict) or not isinstance(periods, dict) or not isinstance(users, dict) or not isinstance(channels, dict):
            return
        if not isinstance(timestamp, (int, float)) or isinstance(timestamp, bool):
            return
        for direction in ('out', 'in'):
            value = totals.get(direction)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                return
            for period in ('hour', 'today', 'week', 'month'):
                val = periods.get(period, {}).get(direction)
                if not isinstance(val, int) or isinstance(val, bool) or val < 0:
                    return
            for group, label in ((users, 'username'), (channels, 'channel')):
                entries = group.get(direction, [])
                if not isinstance(entries, list) or len(entries) > 101:
                    return
                for entry in entries:
                    if (not isinstance(entry, dict) or not isinstance(entry.get(label), str)
                            or not isinstance(entry.get('bytes'), int) or entry['bytes'] < 0):
                        return
    except Exception as exc:
        logger.warning('Error reading Stream Usage metrics: %s', exc)
        return

    total_metric = writer.counter('dispatcharr_usage_bytes_total', 'Lifetime sampled stream bytes')
    user_metric = writer.counter('dispatcharr_usage_user_bytes_total', 'Lifetime sampled bytes by user')
    channel_metric = writer.counter('dispatcharr_usage_channel_bytes_total', 'Lifetime sampled bytes by channel')
    period_metric = writer.gauge('dispatcharr_usage_period_bytes', 'Sampled bytes in period')
    for direction in ('out', 'in'):
        total_metric.add(totals[direction], [('direction', direction)])
        for entry in users.get(direction, []):
            user_metric.add(entry['bytes'], [('username', entry['username']), ('direction', direction)])
        for entry in channels.get(direction, []):
            channel_metric.add(entry['bytes'], [('channel', entry['channel']), ('direction', direction)])
        for period in ('hour', 'today', 'week', 'month'):
            period_metric.add(periods[period][direction], [('period', period), ('direction', direction)])
    writer.gauge('dispatcharr_usage_last_poll_timestamp_seconds', 'Last Stream Usage poll Unix timestamp').add(timestamp)
    writer.separator()

    watch = totals.get('watch')
    if _is_nonnegative_int(watch):
        writer.counter('dispatcharr_usage_watch_seconds_total', 'Lifetime sampled watch seconds').add(watch)
    _collect_watch_list(writer, users.get('watch'), 'username',
                        'dispatcharr_usage_user_watch_seconds_total', 'Lifetime sampled watch seconds by user')
    _collect_watch_list(writer, channels.get('watch'), 'channel',
                        'dispatcharr_usage_channel_watch_seconds_total', 'Lifetime sampled watch seconds by channel')
    _collect_cap(writer, state.get('cap'))
    writer.separator()


def _is_nonnegative_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _collect_watch_list(writer, entries, label, name, help_text):
    if not isinstance(entries, list) or len(entries) > 101:
        return
    if not all(isinstance(entry, dict) and isinstance(entry.get(label), str)
               and _is_nonnegative_int(entry.get('seconds')) for entry in entries):
        return

    metric = writer.counter(name, help_text)
    for entry in entries:
        metric.add(entry['seconds'], [(label, entry[label])])


def _collect_cap(writer, cap):
    if not isinstance(cap, dict):
        return
    gauges = (
        ('limit_bytes', 'dispatcharr_usage_cap_bytes', 'Monthly stream usage cap in bytes'),
        ('warn_bytes', 'dispatcharr_usage_cap_warn_bytes', 'Monthly stream usage warning threshold in bytes'),
        ('used_bytes', 'dispatcharr_usage_cap_used_bytes', 'Month-to-date sampled bytes counted toward the cap'),
        ('state_code', 'dispatcharr_usage_cap_state', 'Monthly stream usage cap state (0 ok, 1 pace, 2 warn, 3 over)'),
    )
    if not all(_is_nonnegative_int(cap.get(key)) for key, _, _ in gauges) or cap['state_code'] > 3:
        return
    if 'projected_bytes' not in cap:
        return
    projected = cap['projected_bytes']
    if projected is not None and not _is_nonnegative_int(projected):
        return

    for key, name, help_text in gauges:
        writer.gauge(name, help_text).add(cap[key])
    if projected is not None:
        writer.gauge('dispatcharr_usage_cap_projected_bytes', 'Projected month-end stream usage in bytes').add(projected)


INTEGRATION = Integration(
    name='Stream Usage',
    description='Include streaming byte totals, watch time, and monthly cap metrics from the Stream Usage plugin.',
    collect_metrics=collect_metrics,
)
