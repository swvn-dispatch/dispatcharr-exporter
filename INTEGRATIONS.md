# External Metrics Integrations

`src/integrations/` contains opt-in metrics that are produced by other plugins
or external services. Native Dispatcharr model and Redis collections live under
`src/collectors/`, even when their exporter setting is optional. The top-level
`src/collector.py` only creates the scrape context and runs the registries.

## Available integrations

### Packet Slapper

[Packet Slapper](https://github.com/write-erase/packet-slapper) runs scheduled
or on-demand Ookla speedtests from Dispatcharr. Enable its **Publish results for
Prometheus** setting, then enable this exporter's **Include Speedtest
Statistics** setting (`include_speedtest_stats`). Nothing is emitted until
Packet Slapper has published a run.

Packet Slapper writes its latest state to `packet_slapper:prometheus:latest`.
A failed speedtest updates only the `last_attempt_*` metrics. Result metrics
retain the values from the last successful run.

| Metric | Type | Description |
| --- | --- | --- |
| `dispatcharr_speedtest_last_attempt_timestamp_seconds` | gauge | Unix timestamp of the latest attempted speedtest. |
| `dispatcharr_speedtest_last_attempt_success` | gauge | `1` after a successful attempt, `0` after a failed attempt. |
| `dispatcharr_speedtest_last_success_timestamp_seconds` | gauge | Unix timestamp of the latest successful speedtest. |
| `dispatcharr_speedtest_last_skip_timestamp_seconds` | gauge | Unix timestamp of the latest scheduled speedtest skipped because a stream was being watched. Skips are not attempts. Omitted until a run has been skipped. |
| `dispatcharr_speedtest_download_mbps` | gauge | Download speed in megabits per second. |
| `dispatcharr_speedtest_upload_mbps` | gauge | Upload speed in megabits per second. |
| `dispatcharr_speedtest_latency_ms` | gauge | Idle ping latency in milliseconds. |
| `dispatcharr_speedtest_jitter_ms` | gauge | Idle ping jitter in milliseconds. |
| `dispatcharr_speedtest_packet_loss_percent` | gauge | Packet loss percentage. Omitted when Ookla does not report it. |
| `dispatcharr_speedtest_download_latency_ms` | gauge | Ping latency while downloading (loaded latency, bufferbloat) in milliseconds. Omitted when Ookla does not report it. |
| `dispatcharr_speedtest_upload_latency_ms` | gauge | Ping latency while uploading (loaded latency, bufferbloat) in milliseconds. Omitted when Ookla does not report it. |
| `dispatcharr_speedtest_server_info` | gauge | Always `1`, with `isp`, `server_name`, `server_location`, `server_country`, and `server_host` labels. |
| `dispatcharr_speedtest_bufferbloat_ms` | gauge | How much ping rose under load (bufferbloat) in milliseconds. |
| `dispatcharr_speedtest_bufferbloat_grade_info` | gauge | Always `1`, with a `grade` label from `A+` to `F`. |
| `dispatcharr_speedtest_via_vpn` | gauge | `1` when the test went through a VPN interface, `0` otherwise. |
| `dispatcharr_speedtest_capacity_remote_viewers` | gauge | Remote viewers the upload speed can carry at Packet Slapper's **Stream bitrate** setting, keeping 20% spare. Omitted when that setting is `0`. |
| `dispatcharr_speedtest_capacity_provider_streams` | gauge | Provider streams the download speed can carry, calculated the same way. |
| `dispatcharr_speedtest_alert_active` | gauge | `1` while a Packet Slapper alert is active, `0` otherwise, with an `alert` label: `vpn`, `download`, `upload`, `loss`, `loaded`, `bloat`, `usual`, or `failed`. Updated after every attempt, including failed ones. |
| `dispatcharr_speedtest_outage_active` | gauge | `1` while Packet Slapper sees the internet connection as down, `0` otherwise. Requires **Alert: outages** in Packet Slapper. Updated when an outage starts or ends, not only after a test. |
| `dispatcharr_speedtest_outage_since_timestamp_seconds` | gauge | Unix timestamp when the outage in progress started. Omitted when there is none. |
| `dispatcharr_speedtest_outages_last_7d` | gauge | Outages of 2 minutes or more in the last 7 days. |
| `dispatcharr_speedtest_last_outage_duration_seconds` | gauge | Length of the latest finished outage in seconds. Omitted until there has been one. |
| `dispatcharr_speedtest_last_outage_end_timestamp_seconds` | gauge | Unix timestamp when the latest finished outage ended. Omitted until there has been one. |

The bufferbloat, VPN, capacity, alert, and outage metrics require Packet Slapper 2.7.0 or later. With older versions they are omitted.

```promql
# Alert when the latest speedtest failed
dispatcharr_speedtest_last_attempt_success == 0

# Alert when no successful speedtest has occurred for three hours
time() - dispatcharr_speedtest_last_success_timestamp_seconds > 3 * 3600

# ...unless a scheduled run was skipped in the last hour because someone was watching
time() - dispatcharr_speedtest_last_success_timestamp_seconds > 3 * 3600
  unless time() - dispatcharr_speedtest_last_skip_timestamp_seconds < 3600

# Alert on bufferbloat: loaded ping far above idle ping
dispatcharr_speedtest_download_latency_ms > 3 * dispatcharr_speedtest_latency_ms

# Alert while the internet connection is down
dispatcharr_speedtest_outage_active == 1

# If Dispatcharr should always use a VPN: alert when the latest test did not
dispatcharr_speedtest_via_vpn == 0

# Show which Packet Slapper alerts are active
dispatcharr_speedtest_alert_active == 1
```

### Stream Usage

Enable **Publish for Exporter** in the Stream Usage plugin, then enable this
exporter's **Include Stream Usage Statistics** setting (`include_stream_usage_stats`).
The plugin polls live Redis session counters every 60 seconds by default and
publishes JSON schema version 1 to `stream_usage:prometheus:latest`. Its SQLite
history and lifetime counters survive restarts and plugin updates. Resetting
counters restarts the Prometheus lifetime series. Exported user and channel
labels are pinned up to the configured top N; later labels are grouped into
`other` so its counter never decreases. The UI and API rank monthly usage
independently.

| Metric | Type | Description |
| --- | --- | --- |
| `dispatcharr_usage_bytes_total{direction}` | counter | Lifetime sampled bytes in/out. |
| `dispatcharr_usage_user_bytes_total{username,direction}` | counter | Lifetime bytes by user; top N and `other`. |
| `dispatcharr_usage_channel_bytes_total{channel,direction}` | counter | Lifetime bytes by channel; top N and `other`. |
| `dispatcharr_usage_period_bytes{period,direction}` | gauge | Rolling hour/week and calendar today/month bytes. |
| `dispatcharr_usage_last_poll_timestamp_seconds` | gauge | Unix time of the latest poll. |
| `dispatcharr_usage_watch_seconds_total` | counter | Lifetime sampled watch seconds. |
| `dispatcharr_usage_user_watch_seconds_total{username}` | counter | Lifetime watch seconds by user (top N and `other`). |
| `dispatcharr_usage_channel_watch_seconds_total{channel}` | counter | Lifetime watch seconds by channel (top N and `other`). |
| `dispatcharr_usage_cap_bytes` | gauge | Configured monthly cap in bytes. |
| `dispatcharr_usage_cap_warn_bytes` | gauge | Configured monthly warning threshold in bytes. |
| `dispatcharr_usage_cap_used_bytes` | gauge | Sampled month-to-date bytes for the configured cap directions. |
| `dispatcharr_usage_cap_projected_bytes` | gauge | Projected month-end usage in bytes, when available. |
| `dispatcharr_usage_cap_state` | gauge | `0` ok, `1` pace, `2` warn, `3` over. |

Sessions shorter than a poll can be missed. Redis counters may disappear before
the next poll, so the numbers are estimates. Labels contain usernames only, never
IPs or credentials.

Watch-time and cap metrics require Stream Usage 0.3.1 or later. The plugin can
omit per-user and per-channel watch lists to keep the snapshot within its size
limit. A larger snapshot can also omit the watch total and cap block. Cap metrics
require a configured monthly cap. The projection is available after the first
24 hours of the plugin's calendar month. Cap usage estimates the traffic sampled
by the plugin.

This rule fires when usage is projected to exceed the cap, reaches the warning
threshold, or reaches the cap itself.

```yaml
groups:
  - name: dispatcharr-stream-usage
    rules:
      - alert: DispatcharrStreamUsageCap
        expr: dispatcharr_usage_cap_state >= 1
        annotations:
          summary: 'Stream usage cap state {{ $value }} (1 pace, 2 warn, 3 over)'
```

## Integrating

### Adding an integration

1. Add a module under `src/integrations/` that exports an `Integration` object
   and a `collect_metrics(context, writer)` function.
2. Give the integration a stable name and description. The registry generates
   its disabled-by-default `include_<name>_stats` boolean automatically. Its
   UI labels, including any extra integration-specific fields, are prefixed
   with `[Integration: <name>]` to distinguish them from exporter settings.
3. Register the object in `src/integrations/__init__.py`. Its generated enable
   control and any extra fields are added to the Dispatcharr plugin UI.
4. Document its setting in `README.md` and its full metric reference here.

The registry invokes an integration only when its required enable control is
true, and isolates failures so a bad external payload cannot fail the
`/metrics` response or another integration.

Use the shared `MetricsWriter` passed to the collector. Integrations must not
assemble Prometheus text directly or return raw metric lines.

### Producer contract

Producers should publish a stable, namespaced Redis key and a JSON object. The
integration must tolerate an absent key, bytes or decoded string values,
malformed or oversized data, unavailable Redis, and producer upgrades. Add a
schema version before making incompatible changes to an established payload.

Do not assume a key has a TTL. If values survive restarts, publish timestamps so
Prometheus users can alert on stale data. Producers and consumers must both be
explicitly enabled when the data is optional.

### Prometheus requirements

Use `MetricsWriter` family builders for HELP and TYPE declarations, numeric
validation, deterministic labels, and escaping. Avoid labels that expose
credentials or other sensitive data. Keep producer-specific Redis keys, payload
parsing, and metric values in that producer's module.
