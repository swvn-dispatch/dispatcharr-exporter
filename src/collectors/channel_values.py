"""Resolve user-facing channel fields using Dispatcharr override semantics."""


def effective(channel, name, default=None):
    override = getattr(channel, "override", None)
    value = getattr(override, name, None) if override is not None else None
    return value if value is not None else getattr(channel, name, default)
