"""Dispatcharr plugin and plugin-repository metric collection."""

import json
import logging
import math

logger = logging.getLogger(__name__)

_SERVICE_STATES = {"starting", "running", "stopping", "stopped", "failed", "exited"}
_TASK_STATES = {"running", "ok", "partial", "error"}


def _nonnegative_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _collect_plugin_runtime(redis_client, plugin_key, writer):
    """Collect best-effort service and bounded task history for one plugin."""
    if redis_client is None:
        return
    labels = [("key", plugin_key)]
    try:
        raw = redis_client.get(f"plugin:{plugin_key}:service_health")
        try:
            health = json.loads(raw) if raw else {}
        except (TypeError, ValueError):
            health = {}
        if not isinstance(health, dict):
            health = {}
        state = health.get("state")
        if not isinstance(state, str) or state not in _SERVICE_STATES:
            state = "unknown"
        writer.gauge(
            "dispatcharr_plugin_service_state",
            "Last reported persistent service state (unknown if no usable health record)",
        ).add(1, labels + [("state", state)])
        failures = _nonnegative_number(health.get("failures"))
        if failures is not None:
            writer.gauge(
                "dispatcharr_plugin_service_failures",
                "Failures in the current persistent service health record",
            ).add(failures, labels)
        updated = _nonnegative_number(health.get("updated_at"))
        if updated is not None:
            writer.gauge(
                "dispatcharr_plugin_service_health_timestamp_seconds",
                "Unix timestamp of the persistent service health record",
            ).add(updated / 1000, labels)
    except Exception as exc:
        logger.debug("Error reading service health for plugin %s: %s", plugin_key, exc)

    try:
        from apps.plugins.task_history import HISTORY_MAX_ENTRIES

        task_ids = redis_client.zrevrange(f"plugin_task_history:{plugin_key}", 0, HISTORY_MAX_ENTRIES - 1)
        if not task_ids:
            return
        records = redis_client.hmget(f"plugin_task_history_data:{plugin_key}", task_ids)
        counts = {}
        latest_start = None
        for raw in records:
            try:
                task = json.loads(raw) if raw else None
            except (TypeError, ValueError):
                continue
            if not isinstance(task, dict) or not (task.get("action_id") or task.get("action_label")):
                continue
            state = task.get("status")
            if not isinstance(state, str) or state not in _TASK_STATES:
                state = "unknown"
            counts[state] = counts.get(state, 0) + 1
            started = _nonnegative_number(task.get("startedAt"))
            if started is not None:
                latest_start = max(latest_start or 0, started)
        retained = writer.gauge(
            "dispatcharr_plugin_task_history_entries",
            "Retained plugin task history entries by status, not a lifetime counter",
        )
        for state, count in counts.items():
            retained.add(count, labels + [("status", state)])
        if latest_start is not None:
            writer.gauge(
                "dispatcharr_plugin_task_history_last_started_timestamp_seconds",
                "Unix start timestamp of the newest retained plugin task",
            ).add(latest_start / 1000, labels)
    except Exception as exc:
        logger.debug("Error reading task history for plugin %s: %s", plugin_key, exc)


def collect_plugin_metrics(context, writer) -> None:
    """Write installed plugin and repository health metrics."""
    try:
        from apps.plugins.models import PluginConfig, PluginRepo
    except ImportError:
        return

    include_urls = context.settings.get("include_source_urls", False)
    try:
        plugins = PluginConfig.objects.all()
        totals = writer.gauge("dispatcharr_plugins", "Total number of installed plugins")
        totals.add(plugins.count(), [("status", "total")])
        totals.add(plugins.filter(enabled=True).count(), [("status", "enabled")])
        totals.add(plugins.filter(deprecated=True).count(), [("status", "deprecated")])
        totals.add(plugins.filter(source_repo__isnull=False).count(), [("status", "managed")])
        plugin_info = writer.info("dispatcharr_plugin_info", "Installed plugin metadata")
        for plugin in plugins:
            plugin_info.add([
                ("key", plugin.key),
                ("name", plugin.name),
                ("version", plugin.version),
                ("enabled", str(plugin.enabled).lower()),
                ("deprecated", str(plugin.deprecated).lower()),
                ("is_managed", str(plugin.is_managed).lower()),
            ])
            _collect_plugin_runtime(context.redis_client, plugin.key, writer)

        repos = PluginRepo.objects.all()
        repo_totals = writer.gauge("dispatcharr_plugin_repos", "Total number of configured plugin repositories")
        repo_totals.add(repos.count(), [("status", "total")])
        repo_totals.add(repos.filter(enabled=True).count(), [("status", "enabled")])
        repo_totals.add(repos.filter(is_official=True).count(), [("status", "official")])
        repo_info = writer.info("dispatcharr_plugin_repo_info", "Plugin repository metadata")
        last_fetch = writer.gauge(
            "dispatcharr_plugin_repo_last_fetch_timestamp",
            "Unix timestamp of the last manifest fetch for this plugin repository",
        )
        for repo in repos:
            labels = [
                ("name", repo.name),
                ("is_official", str(repo.is_official).lower()),
                ("enabled", str(repo.enabled).lower()),
                ("signature_verified", str(repo.signature_verified).lower()),
                ("last_fetch_status", repo.last_fetch_status),
            ]
            if include_urls:
                labels.append(("url", repo.url))
            repo_info.add(labels)
            if repo.last_fetched:
                last_fetch.add(repo.last_fetched.timestamp(), [
                    ("name", repo.name),
                    ("is_official", str(repo.is_official).lower()),
                ])
    except Exception as exc:
        logger.error("Error collecting plugin metrics: %s", exc)
    writer.separator()
