"""Resolve live-proxy stream preview worker identifiers."""

import re


def preview_stream(worker_id):
    """Return the stream for a default or profile-scoped preview worker."""
    from apps.channels.models import Stream

    stream_hash = re.sub(r"\.p[1-9]\d*$", "", worker_id)
    return Stream.objects.filter(stream_hash=stream_hash).first()


def text(value):
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


def field(data, name, default=""):
    value = data.get(name, data.get(name.encode(), default))
    return text(value) if value is not None else default
