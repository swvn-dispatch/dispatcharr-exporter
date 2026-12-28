"""Bounded per-track audio metrics for live and catch-up streams."""

import json
import math
import re

from ..preview import field

_MAX_TRACKS = 32
_MAX_JSON_LENGTH = 131072
_CODEC = re.compile(r"^[a-z0-9_.+-]{1,32}$")
_LANGUAGE = re.compile(r"^[a-z]{2,3}$")


def _tracks(data):
    raw = data.get("audio_streams", data.get(b"audio_streams"))
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw) if len(raw) <= _MAX_JSON_LENGTH else None
        except (TypeError, ValueError):
            raw = None
    if isinstance(raw, list):
        usable = [item for item in raw[:_MAX_TRACKS] if isinstance(item, dict) and item]
        if usable:
            return usable
    flat = {key: field(data, key) for key in (
        "audio_codec", "audio_channels", "audio_language", "audio_bitrate", "sample_rate",
    )}
    return [flat] if any(flat.values()) else []


def _number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) and number > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _channels(value):
    value = str(value or "").strip().lower()
    known = {"mono": 1, "stereo": 2, "quad": 4, "octagonal": 8, "hexadecagonal": 16}
    if value in known:
        return known[value]
    if re.fullmatch(r"\d{1,2}(?:\.\d{1,2}){1,2}", value):
        result = sum(int(part) for part in value.split("."))
    else:
        match = re.fullmatch(r"(\d{1,2})\s*channels?", value)
        result = int(match.group(1)) if match else 0
    return result if 0 < result <= 64 else None


def collect_audio(families, base_labels, data):
    seen = set()
    for position, track in enumerate(_tracks(data)):
        selector = None
        for name in ("index", "pid"):
            value = track.get(name)
            if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 65535:
                selector = f"{name}:{value}"
                break
        selector = selector or f"position:{position}"
        if selector in seen:
            continue
        seen.add(selector)
        labels = base_labels + [("track", selector)]
        codec = str(track.get("audio_codec") or "").strip().lower()
        language = str(track.get("audio_language") or "").strip().lower()
        codec = codec if _CODEC.fullmatch(codec) else "unknown"
        language = language if _LANGUAGE.fullmatch(language) else "und"
        families["dispatcharr_stream_audio_track_info"].add(labels + [("codec", codec), ("language", language)])
        channels = _channels(track.get("audio_channels"))
        bitrate = _number(track.get("audio_bitrate"))
        sample_rate = _number(track.get("sample_rate"))
        if channels is not None:
            families["dispatcharr_stream_audio_channels"].add(channels, labels)
        if bitrate is not None:
            families["dispatcharr_stream_audio_bitrate_bps"].add(bitrate * 1000, labels)
        if sample_rate is not None:
            families["dispatcharr_stream_audio_sample_rate_hz"].add(sample_rate, labels)
