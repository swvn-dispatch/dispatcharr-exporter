"""Prometheus metrics published by the Packet Slapper plugin."""

import json
import logging
from .base import Integration

REDIS_KEY = "packet_slapper:prometheus:latest"
MAX_PAYLOAD_BYTES = 64 * 1024
logger = logging.getLogger(__name__)


def collect_metrics(context, writer) -> None:
    """Write the latest Packet Slapper speedtest metrics.

    Packet Slapper owns the Redis payload. A missing or unreadable payload is
    treated as unavailable integration data and emits no metrics.
    """
    if context.redis_client is None:
        return

    try:
        raw = context.redis_client.get(REDIS_KEY)
        if not raw:
            return
        if not isinstance(raw, (bytes, str)):
            logger.warning("Ignoring Packet Slapper speedtest payload with unsupported type %s", type(raw).__name__)
            return
        if len(raw) > MAX_PAYLOAD_BYTES:
            logger.warning("Ignoring oversized Packet Slapper speedtest payload")
            return
        state = json.loads(raw)
        if not isinstance(state, dict):
            return
    except Exception as exc:
        logger.warning("Error reading Packet Slapper speedtest metrics: %s", exc)
        return

    writer.gauge(
        "dispatcharr_speedtest_last_attempt_timestamp_seconds",
        "Unix timestamp of the latest attempted speedtest",
    ).add(state.get("last_attempt_timestamp_seconds"))
    writer.gauge(
        "dispatcharr_speedtest_last_attempt_success",
        "Whether the latest speedtest succeeded (1 success, 0 failure)",
    ).add(state.get("last_attempt_success"))
    writer.gauge(
        "dispatcharr_speedtest_last_success_timestamp_seconds",
        "Unix timestamp of the latest successful speedtest",
    ).add(state.get("last_success_timestamp_seconds"))
    writer.gauge(
        "dispatcharr_speedtest_last_skip_timestamp_seconds",
        "Unix timestamp of the latest scheduled speedtest skipped because someone was watching",
    ).add(state.get("last_skip_timestamp_seconds"))

    result = state.get("result")
    if isinstance(result, dict) and result:
        for field, suffix, help_text in (
            ("download_mbps", "download_mbps", "Latest successful download speed in megabits per second"),
            ("upload_mbps", "upload_mbps", "Latest successful upload speed in megabits per second"),
            ("latency_ms", "latency_ms", "Latest successful idle ping latency in milliseconds"),
            ("jitter_ms", "jitter_ms", "Latest successful idle ping jitter in milliseconds"),
            ("packet_loss", "packet_loss_percent", "Latest successful packet loss percentage"),
            ("download_latency_ms", "download_latency_ms",
             "Latest successful ping latency while downloading (loaded latency) in milliseconds"),
            ("upload_latency_ms", "upload_latency_ms",
             "Latest successful ping latency while uploading (loaded latency) in milliseconds"),
            ("bufferbloat_ms", "bufferbloat_ms",
             "Latest successful rise in ping under load (bufferbloat) in milliseconds"),
            ("via_vpn", "via_vpn", "1 when the latest successful speedtest went through a VPN interface"),
            ("capacity_viewers", "capacity_remote_viewers",
             "Remote viewers the latest upload speed can carry at the configured stream bitrate"),
            ("capacity_streams", "capacity_provider_streams",
             "Provider streams the latest download speed can carry at the configured stream bitrate"),
        ):
            writer.gauge(f"dispatcharr_speedtest_{suffix}", help_text).add(result.get(field))

        grade = result.get("bufferbloat_grade")
        if isinstance(grade, str) and grade:
            writer.info(
                "dispatcharr_speedtest_bufferbloat_grade_info",
                "Bufferbloat grade (A+ to F) of the latest successful speedtest",
            ).add([("grade", grade)])

        writer.info(
            "dispatcharr_speedtest_server_info",
            "ISP and Ookla server of the latest successful speedtest",
        ).add([
            (field, result.get(field))
            for field in ("isp", "server_name", "server_location", "server_country", "server_host")
        ])

    alerts = state.get("alerts")
    if isinstance(alerts, dict):
        family = writer.gauge(
            "dispatcharr_speedtest_alert_active",
            "1 while the Packet Slapper alert is active, 0 otherwise",
        )
        for name, active in sorted(alerts.items()):
            if isinstance(name, str) and name:
                family.add(active, [("alert", name)])

    outage = state.get("outage")
    if isinstance(outage, dict):
        for field, suffix, help_text in (
            ("active", "outage_active", "1 while Packet Slapper sees the internet connection as down"),
            ("since_timestamp_seconds", "outage_since_timestamp_seconds",
             "Unix timestamp when the outage in progress started"),
            ("last_7d", "outages_last_7d", "Outages of 2 minutes or more in the last 7 days"),
            ("last_duration_seconds", "last_outage_duration_seconds", "Length of the latest finished outage in seconds"),
            ("last_end_timestamp_seconds", "last_outage_end_timestamp_seconds",
             "Unix timestamp when the latest finished outage ended"),
        ):
            writer.gauge(f"dispatcharr_speedtest_{suffix}", help_text).add(outage.get(field))

    writer.separator()


INTEGRATION = Integration(
    name="Packet Slapper",
    description=(
        "Include speedtest results from the Packet Slapper plugin."
    ),
    collect_metrics=collect_metrics,
)
