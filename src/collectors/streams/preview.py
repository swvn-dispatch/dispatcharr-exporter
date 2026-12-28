"""Metrics for stream previews, which do not have channel assignments."""

import logging
from uuid import UUID

from ..preview import field, preview_stream, text
from .shared import CHANNEL_KEY_PREFIX

logger = logging.getLogger(__name__)
_ACTIVE_STATES = {"initializing", "connecting", "waiting_for_clients", "buffering", "active"}


def collect(context, families, totals):
    try:
        _collect(context, families, totals)
    except Exception as exc:
        logger.debug("Error scanning preview workers: %s", exc)


def _collect(context, families, totals):
    seen = set()
    for key in context.redis_client.scan_iter(match=f"{CHANNEL_KEY_PREFIX}:channel:*:metadata"):
        try:
            parts = text(key).split(":")
            if len(parts) != 4 or parts[2] in seen:
                continue
            worker_id = parts[2]
            seen.add(worker_id)
            try:
                if str(UUID(worker_id)) == worker_id.lower():
                    continue
            except ValueError:
                pass
            data = context.redis_client.hgetall(key) or {}
            state = field(data, "state")
            if state not in _ACTIVE_STATES:
                continue
            stream = preview_stream(worker_id)
            if stream is None:
                continue
            base = [("type", "preview"), ("channel_uuid", worker_id), ("channel_number", "N/A")]
            totals["all"] += 1
            totals["preview"] += 1
            families["dispatcharr_stream_active_clients"].add(
                context.redis_client.scard(f"{CHANNEL_KEY_PREFIX}:channel:{worker_id}:clients") or 0, base
            )
            families["dispatcharr_stream_id"].add(stream.id, base)
            families["dispatcharr_stream_metadata"].add(
                1, base + [("stream_id", stream.id), ("stream_name", stream.name), ("state", state)]
            )
        except Exception as exc:
            logger.debug("Error processing preview worker %s: %s", key, exc)
