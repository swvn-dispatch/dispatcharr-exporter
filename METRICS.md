# Dispatcharr Exporter Metrics Reference

Complete reference for all metrics exposed by the Dispatcharr Prometheus Exporter plugin.

## Table of Contents

- [Core Metrics](#core-metrics)
- [Exporter Metrics](#exporter-metrics)
- [M3U Account Metrics](#m3u-account-metrics)
- [EPG Source Metrics](#epg-source-metrics)
- [Channel Metrics](#channel-metrics)
- [Stream Metrics](#stream-metrics)
- [Profile Metrics](#profile-metrics)
- [Client Connection Metrics](#client-connection-metrics)
- [User Metrics](#user-metrics)
- [Plugin Metrics](#plugin-metrics)

---

## Core Metrics

### `dispatcharr_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `version` - Dispatcharr version (includes timestamp for dev builds)

**Description:** Provides version information about the Dispatcharr instance.

**Example:**
```
dispatcharr_info{version="v0.1.0-20251222123417"} 1
```

---

## Exporter Metrics

### `dispatcharr_exporter_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `version` - Exporter plugin version

**Description:** Provides version information about the exporter plugin.

**Example:**
```
dispatcharr_exporter_info{version="1.2.0"} 1
```

### `dispatcharr_exporter_settings_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:** Exporter configuration settings (for debugging/support)
- `suppress_access_logs` - Access log suppression (true/false)
- `port` - Metrics server port
- `host` - Metrics server host
- `base_url` - Dispatcharr base URL
- `include_m3u_stats` - M3U stats included (true/false)
- `include_epg_stats` - EPG stats included (true/false)
- `include_client_stats` - Client stats included (true/false)
- `include_source_urls` - Source URLs included (true/false)
- `include_user_stats` - User stats included (true/false)
- `include_plugin_stats` - Plugin stats included (true/false)
- `include_channel_info` - Per-channel info stats included (true/false)

**Description:** Info metric showing all exporter configuration settings.

**Example:**
```
dispatcharr_exporter_settings_info{suppress_access_logs="true",port="9192",host="0.0.0.0",base_url="",include_m3u_stats="true",include_epg_stats="false",include_client_stats="false",include_source_urls="false",include_user_stats="false",include_plugin_stats="false",include_channel_info="false",include_packet_slapper_stats="false",include_stream_usage_stats="false"} 1
```

### `dispatcharr_exporter_port`
**Type:** gauge  
**Value:** The configured port number  
**Labels:** None

**Description:** The port number the metrics server is configured to run on.

**Example:**
```
dispatcharr_exporter_port 9192
```

---

## M3U Account Metrics

*Optional metrics - enabled by default via `include_m3u_stats` setting*

### `dispatcharr_m3u_accounts`
**Type:** gauge  
**Value:** Account count  
**Labels:**
- `status` - "total" or "active"

**Description:** Total number of M3U accounts and active M3U accounts.

**Example:**
```
dispatcharr_m3u_accounts{status="total"} 5
dispatcharr_m3u_accounts{status="active"} 4
```

### `dispatcharr_m3u_account_status`
**Type:** gauge  
**Value:** Count of accounts with this status  
**Labels:**
- `status` - Account status (idle, fetching, parsing, error, success, etc.)

**Description:** Breakdown of M3U account counts by status.

**Example:**
```
dispatcharr_m3u_account_status{status="success"} 3
dispatcharr_m3u_account_status{status="error"} 1
dispatcharr_m3u_account_status{status="idle"} 1
```

### `dispatcharr_m3u_account_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `account_id` - Account database ID
- `account_name` - Account name
- `account_type` - Account type (XC, STD, etc.)
- `status` - Account status
- `is_active` - Active state (true/false)
- `username` - XC username (optional, only if `include_source_urls=true` and account type is XC)
- `server_url` - Server URL (optional, only if `include_source_urls=true`)

**Description:** Metadata for each M3U account. Shares labels with `dispatcharr_m3u_account_stream_count`.

**Example:**
```
dispatcharr_m3u_account_info{account_id="1",account_name="Provider A",account_type="XC",status="success",is_active="true"} 1
```

### `dispatcharr_m3u_account_stream_count`
**Type:** gauge  
**Value:** Number of streams configured for this account  
**Labels:** Same as `dispatcharr_m3u_account_info`

**Description:** Number of streams configured for each M3U account.

**Example:**
```
dispatcharr_m3u_account_stream_count{account_id="1",account_name="Provider A",account_type="XC",status="success",is_active="true"} 150
```

---

## EPG Source Metrics

*Optional metrics - disabled by default via `include_epg_stats` setting*

### `dispatcharr_epg_sources`
**Type:** gauge  
**Value:** Source count  
**Labels:**
- `status` - "total" or "active"

**Description:** Total number of EPG sources and active EPG sources.

**Example:**
```
dispatcharr_epg_sources{status="total"} 3
dispatcharr_epg_sources{status="active"} 2
```

### `dispatcharr_epg_source_status`
**Type:** gauge  
**Value:** Count of sources with this status  
**Labels:**
- `status` - EPG source status

**Description:** Breakdown of EPG source counts by status.

**Example:**
```
dispatcharr_epg_source_status{status="success"} 2
dispatcharr_epg_source_status{status="error"} 1
```

### `dispatcharr_epg_source_priority`
**Type:** gauge  
**Value:** Priority value (lower is higher priority)  
**Labels:**
- `source_id` - EPG source database ID
- `source_name` - EPG source name
- `source_type` - Source type (xmltv, m3u, etc.)
- `status` - Source status
- `is_active` - Active state (true/false)
- `url` - Source URL (optional, only if `include_source_urls=true`)

**Description:** Priority value for each EPG source.

**Example:**
```
dispatcharr_epg_source_priority{source_id="1",source_name="EPG Source 1",source_type="xmltv",status="success",is_active="true"} 1
```

---

## Channel Metrics

### `dispatcharr_channels`
**Type:** gauge  
**Value:** Channel count  
**Labels:**
- `status` - "total"

**Description:** Total number of channels.

**Example:**
```
dispatcharr_channels{status="total"} 250
```

### `dispatcharr_channel_groups`
**Type:** gauge  
**Value:** Channel group count  
**Labels:** None

**Description:** Total number of channel groups.

**Example:**
```
dispatcharr_channel_groups 15
```

### `dispatcharr_channel_info`

*Optional metric - disabled by default via `include_channel_info` setting*

**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `channel_id` - Channel ID
- `channel_number` - Channel number
- `channel_name` - Channel name
- `uuid` - Channel UUID
- `channel_group` - Channel group name (empty string if ungrouped)
- `tvg_id` - TVG guide ID
- `catchup_enabled` - Whether catch-up (timeshift) is enabled (`"true"`/`"false"`; always `"false"` on Dispatcharr builds without the timeshift app)
- `hidden_from_output` - Whether the channel is hidden from HDHR/M3U/EPG/XC output (`"true"`/`"false"`)

**Description:** Static per-channel configuration, emitted for every channel. Name, number, group, and TVG ID reflect user overrides when set.

**Example:**
```
dispatcharr_channel_info{channel_id="12",channel_number="101",channel_name="ESPN",uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_group="Sports",tvg_id="espn.us",catchup_enabled="true",hidden_from_output="false"} 1
```

### `dispatcharr_channel_source_count`

*Optional metric - disabled by default via `include_channel_info` setting*

**Type:** gauge  
**Value:** Number of streams/sources configured for this channel  
**Labels:** `channel_id`, `channel_number`, `channel_name`

**Description:** Count of streams attached to this channel (`channel.streams.count()`), regardless of whether any are currently active.

**Example:**
```
dispatcharr_channel_source_count{channel_id="12",channel_number="101",channel_name="ESPN"} 3
```

### `dispatcharr_channel_catchup_days`

*Optional metric - disabled by default via `include_channel_info` setting*

**Type:** gauge  
**Value:** Number of days of catch-up buffer (0 if catch-up is disabled or unsupported)  
**Labels:** `channel_id`, `channel_number`, `channel_name`

**Description:** Configured catch-up buffer length in days for this channel.

**Example:**
```
dispatcharr_channel_catchup_days{channel_id="12",channel_number="101",channel_name="ESPN"} 7
```

---

## Stream Metrics

Stream metrics cover live channels, previews, VOD, and catch-up sessions, differentiated by the `type` label:
- `type="live"` - Live channel streams
- `type="preview"` - Stream preview workers
- `type="vod"` - VOD streams
- `type="timeshift"` - Catch-up/timeshift sessions (only present on Dispatcharr builds that include the timeshift app; `channel_uuid` is a per-session stats ID, not the real channel UUID — see `real_channel_uuid` in `dispatcharr_stream_metadata`)

All types use the same base label structure:
- `channel_uuid` - Unique stream identifier (channel UUID for live, worker ID for previews, full session_id for VOD, per-session stats ID for timeshift)
- `channel_number` - Channel number for live/timeshift, numeric timestamp for VOD, or `N/A` for previews

Preview workers expose stream ID, name, state, and active client count. They do not expose channel-specific metrics.

VOD streams include additional metadata labels:
- `channel_name` - Content title (movie/episode name)
- `channel_group` - Content category (Action, Comedy, etc.)
- `content_uuid` - Content database UUID
- `content_type` - "movie" or "episode"
- For episodes: `season_number`, `episode_number`, `series_name`

Timeshift streams include additional metadata labels:
- `channel_name`, `channel_group` - Same channel the catch-up session is playing from
- `real_channel_uuid` - The actual channel UUID (since `channel_uuid` above is a per-session stats ID)
- `session_id` - Catch-up session ID
- `video_codec`, `resolution`, `audio_codec`, `stream_type` - Stream metadata
- `state` includes `"paused"` in addition to the usual values when playback is paused

Some metrics are only available for live streams (stream index, available streams, EPG programming). VOD and timeshift streams do not populate stream_profile (transcode profile) as this data is not stored in Redis.

### Value Metrics (Minimal Labels)

All value metrics use minimal identifying labels (`type` plus stream-specific identifiers) for efficient querying and joining.

#### `dispatcharr_active_streams`
**Type:** gauge  
**Value:** Count of active streams  
**Labels:**
- None (total), or
- `type` - "live", "preview", "vod", or "timeshift" (per-type breakdown)

**Description:** Total number of currently active channel, preview, VOD, and timeshift streams. Preview workers are counted individually while their metadata reports an active or starting state. Emitted as a total and per-type breakdown.

**Example:**
```
dispatcharr_active_streams 13
dispatcharr_active_streams{type="live"} 8
dispatcharr_active_streams{type="preview"} 0
dispatcharr_active_streams{type="vod"} 4
dispatcharr_active_streams{type="timeshift"} 1
```

#### Audio track metrics

Live and timeshift streams expose the following metrics when Dispatcharr reports audio metadata:

- `dispatcharr_stream_audio_track_info` is an info gauge with `codec` and `language` labels.
- `dispatcharr_stream_audio_channels` is the number of audio channels when the layout can be resolved.
- `dispatcharr_stream_audio_bitrate_bps` is the reported bitrate in bits per second.
- `dispatcharr_stream_audio_sample_rate_hz` is the reported sample rate in hertz.

Each metric has `type`, `channel_uuid`, `channel_number`, and `track` labels. The `track` selector uses Dispatcharr's stream index, then PID, then the track's list position. Position-based selectors can change when the list order changes. At most 32 tracks are emitted per stream. Codec and two- or three-letter language labels are lowercased; unrecognized languages become `und` and invalid codecs become `unknown`. The exporter does not include arbitrary upstream track fields. Legacy flat audio fields produce one position-based track when no usable list is available. Unavailable or invalid numeric values are omitted, and VOD audio is not inferred.

For a dashboard table showing audio tracks and languages:

```promql
dispatcharr_stream_audio_track_info{type=~"live|timeshift"}
```

For a panel showing track bitrate in kilobits per second:

```promql
dispatcharr_stream_audio_bitrate_bps / 1000
```

#### `dispatcharr_stream_uptime_seconds`
**Type:** counter  
**Value:** Seconds since stream started  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Stream uptime in seconds. Resets when stream restarts.

**Example:**
```
dispatcharr_stream_uptime_seconds{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 3847
dispatcharr_stream_uptime_seconds{type="vod",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 1234
```

#### `dispatcharr_stream_active_clients`
**Type:** gauge  
**Value:** Number of connected clients  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Number of active clients connected to this stream.

**Example:**
```
dispatcharr_stream_active_clients{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 1
dispatcharr_stream_active_clients{type="vod",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 2
```

#### `dispatcharr_stream_fps`
**Type:** gauge  
**Value:** Frames per second  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Current stream frames per second. Live streams only.

**Example:**
```
dispatcharr_stream_fps{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 59.94
```

#### `dispatcharr_stream_buffering_speed`
**Type:** gauge  
**Value:** Speed multiplier (e.g., 1.0 for realtime, 2.0 for 2x speed)  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Live stream speed relative to realtime. With Advanced stream analysis enabled, this is the recent PTS/PCR media-to-wall-clock delivery rate over a window of up to 120 seconds. With it disabled, this is FFmpeg's lifetime processing speed. A value of 1.0 is realtime, values below 1.0 indicate slower delivery, and zero is a valid reading. The speed alone does not determine whether a stream is buffering: advanced analysis uses buffer debt and its configured thresholds. The metric is absent when Dispatcharr has not reported a speed.

**Example:**
```
dispatcharr_stream_buffering_speed{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 1.02
```

#### `dispatcharr_stream_buffer_budget_seconds`
**Type:** gauge

**Value:** Remaining buffer budget in seconds

**Labels:** `type` (always "live"), `channel_uuid`, `channel_number`

**Description:** Remaining New Client Buffer runway reported by Dispatcharr's Advanced stream analysis. Zero means the budget is exhausted. The metric is absent when the measurement is unavailable, including when advanced analysis is disabled or has not established a measurement. When New Client Buffer is configured to zero, Dispatcharr uses a synthetic one-second budget for this display. This value is not a measure of Redis buffer size.

**Example:**
```
dispatcharr_stream_buffer_budget_seconds{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 4.2
```

For example, list channels with an exhausted reported budget:

```promql
dispatcharr_stream_buffer_budget_seconds == 0
```

#### `dispatcharr_stream_join_prebuffer_seconds`
**Type:** gauge

**Value:** Last observed provider join prebuffer in seconds

**Labels:** `type` (always "live"), `channel_uuid`, `channel_number`

**Description:** The last join burst measurement or adopted observation persisted by Dispatcharr for the channel's active source. It is not the current buffer budget and can predate the current session. It remains visible across scrapes while the source is active and the stored observation exists; switching sources changes the reported observation, and removing the stored value or stopping the channel removes the sample. Missing, negative, malformed, and non-finite values are omitted; zero is reported. No observation age is inferred from the shared stream statistics timestamp.

```promql
dispatcharr_stream_join_prebuffer_seconds
```

#### `dispatcharr_stream_video_bitrate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Source video bitrate in bits per second. Live streams only. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_stream_video_bitrate_bps{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 8500000
```

#### `dispatcharr_stream_transcode_bitrate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Transcode output bitrate in bits per second. Live streams only. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_stream_transcode_bitrate_bps{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 5383400
```

#### `dispatcharr_stream_avg_bitrate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number

**Description:** Calculated average bitrate in bits per second (total bytes * 8 / uptime). Available for both live and VOD. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_stream_avg_bitrate_bps{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 5200500
```

#### `dispatcharr_stream_current_bitrate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Current bitrate in bits per second (sum of all connected client transfer rates). Live streams only. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_stream_current_bitrate_bps{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 4820000
```

#### `dispatcharr_stream_total_transfer_mb`
**Type:** counter  
**Value:** Total megabytes transferred  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number

**Description:** Total data transferred by this stream in megabytes. Available for both live and VOD.

**Example:**
```
dispatcharr_stream_total_transfer_mb{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 4096.25
```

### Context Metrics

#### `dispatcharr_stream_channel_number`
**Type:** gauge  
**Value:** The channel number  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Channel number as a numeric value for sorting and filtering. Live streams only.

**Example:**
```
dispatcharr_stream_channel_number{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 1001.0
```

#### `dispatcharr_stream_id`
**Type:** gauge  
**Value:** The stream database ID (live) or 0 (VOD)  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Database ID of the currently active stream (live only). Value changes indicate stream switched. VOD always reports 0.

**Example:**
```
dispatcharr_stream_id{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 2954
dispatcharr_stream_id{type="vod",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 0
```

#### `dispatcharr_stream_index`
**Type:** gauge  
**Value:** The stream index (0-based)  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Position of active stream in channel's stream list. 0 = primary stream, >0 = fallback/backup stream. Live streams only.

**Example:**
```
dispatcharr_stream_index{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 0
```

#### `dispatcharr_stream_available_streams`
**Type:** gauge  
**Value:** Total number of streams configured  
**Labels:**
- `type` - Stream type (always "live")
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Total number of streams configured for this channel. Live streams only.

**Example:**
```
dispatcharr_stream_available_streams{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 3
```

**Example queries:**
```promql
# Remaining backup streams available
dispatcharr_stream_available_streams - dispatcharr_stream_index - 1

# Alert when on last stream
dispatcharr_stream_index >= dispatcharr_stream_available_streams - 1
```

#### `dispatcharr_stream_metadata`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `type` - Stream type: "live", "vod", or "timeshift"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)
- `channel_name` - Channel/content name
- `channel_group` - Channel group or content category (empty string if none)
- `state` - Stream state (active, paused [timeshift only], waiting_for_clients, buffering, error, etc.)
- `video_codec` - Video codec (empty string if unknown)
- `resolution` - Video resolution (empty string if unknown)
- `logo_url` - Logo URL (empty string if none) — populated for all three types
- `provider`, `provider_type`, `profile_id`, `profile_name` - Active M3U provider/profile (live, VOD, and timeshift — for timeshift this reflects the first connection's upstream profile)
- Live/VOD-specific: `stream_profile` (transcode profile; not available for timeshift)
- Live-specific: `stream_id`, `stream_name`
- VOD-specific: `content_uuid`, `content_type` (movie/episode)
- Episode-specific: `season_number`, `episode_number`, `series_name`
- Timeshift-specific: `real_channel_uuid` (actual channel UUID — `channel_uuid` above is a per-session stats ID), `session_id`, `audio_codec`, `stream_type`

**Description:** Full metadata for the active stream. Unknown/unavailable values are empty strings, not "unknown".

**Example (Live):**
```
dispatcharr_stream_metadata{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0",channel_name="CBC Toronto",channel_group="News",stream_id="2954",stream_name="CBC Toronto",provider="Provider A",provider_type="XC",state="active",logo_url="/api/channels/logos/1/cache/",profile_id="3",profile_name="Default",stream_profile="ffmpeg Clean",video_codec="h264",resolution="1920x1080"} 1
```

**Example (VOD Movie):**
```
dispatcharr_stream_metadata{type="vod",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474",content_uuid="d6ec6373-dbd2-4a35-a851-712f88e4768c",channel_name="1660 Vine (2022)",channel_group="Action",content_type="movie",provider="Provider A",provider_type="XC",state="active",logo_url="http://example.com/api/vod/vodlogos/74201/cache/",profile_id="24",profile_name="Default",stream_profile="",video_codec="h264",resolution="1920x1080"} 1
```

**Example (VOD Episode):**
```
dispatcharr_stream_metadata{type="vod",channel_uuid="vod_1771265648475_8156",channel_number="1771265648475",content_uuid="abc123-def456",channel_name="The Big Episode",channel_group="Drama",content_type="episode",season_number="3",episode_number="5",series_name="Great Show",provider="Provider A",provider_type="XC",state="active",logo_url="http://example.com/api/vod/vodlogos/12345/cache/",profile_id="24",profile_name="Default",stream_profile="",video_codec="h264",resolution="1920x1080"} 1
```

**Example (Timeshift):**
```
dispatcharr_stream_metadata{type="timeshift",channel_uuid="177_T72IALNSc6edl9XWKJYr8g",channel_number="101",channel_name="UK | TNT Sports 1",channel_group="Sports",real_channel_uuid="495bcfd9-af66-473e-8fe8-dc546ca10a66",session_id="T72IALNSc6edl9XWKJYr8g",state="active",logo_url="/api/channels/logos/1/cache/",video_codec="h264",resolution="1920x1080",audio_codec="aac",stream_type="MPEG-TS",provider="Provider A",provider_type="XC",profile_id="3",profile_name="Default"} 1
```

#### `dispatcharr_stream_programming`
**Type:** gauge  
**Value:** Current program/content progress (0.0 to 1.0), or 0.0 if no current program  
**Labels:**
- `type` - Stream type: "live", "vod", or "timeshift"
- `channel_uuid` - Channel UUID (real channel UUID for live, VOD session ID for VOD, per-session stats ID for timeshift)
- `channel_number` - Channel number (or VOD session timestamp)
- `previous_title` - Previous program title (empty string if none; not used for VOD)
- `previous_subtitle` - Previous program subtitle/episode (empty string if none; not used for VOD)
- `previous_description` - Previous program description (empty string if none; not used for VOD)
- `previous_start_time` - Previous program start time in ISO format (empty string if none; not used for VOD)
- `previous_end_time` - Previous program end time in ISO format (empty string if none; not used for VOD)
- `current_title` - Current program title (empty string if none)
  - **Live TV**: EPG program title
  - **VOD Movies**: Movie name
  - **VOD Episodes**: Series name
  - **Timeshift**: EPG program title, prefixed `"Catchup-MM-DD-HH:MM: "` where the timestamp is the catch-up position being watched, e.g. `"Catchup-07-18-14:30: The Evening News"`
- `current_subtitle` - Current program subtitle/episode (empty string if none)
  - **Live TV**: EPG episode/subtitle
  - **VOD Movies**: "Year - Genre" (e.g., "1999 - Action, Sci-Fi")
  - **VOD Episodes**: "S02E05 - Episode Name"
- `current_description` - Current program description (empty string if none)
  - **Live TV**: EPG program description
  - **VOD**: Movie or episode description
- `current_start_time` - Current program start time in ISO format (empty string if none)
  - **Live TV**: EPG program start time
  - **VOD**: Connection start time (when viewing began)
- `current_end_time` - Current program end time in ISO format (empty string if none)
  - **Live TV**: EPG program end time
  - **VOD**: Estimated completion time (start time + duration)
- `next_title` - Next program title (empty string if none; not used for VOD)
- `next_subtitle` - Next program subtitle/episode (empty string if none; not used for VOD)
- `next_description` - Next program description (empty string if none; not used for VOD)
- `next_start_time` - Next program start time in ISO format (empty string if none; not used for VOD)
- `next_end_time` - Next program end time in ISO format (empty string if none; not used for VOD)

**Description:** 
- **Live TV**: EPG program schedule information for the active stream. Only present if channel has EPG data assigned. The metric value represents how far into the current program we are (0.0 = just started, 1.0 = about to end). Labels provide previous, current, and next program information.
- **VOD**: Rich content metadata including title, description, year, genre, rating, and viewing progress. The metric value represents how far into the content the viewer is (based on elapsed time vs. duration).
- **Timeshift**: Same EPG schedule lookup as live TV, but anchored to the catch-up position being watched (the timestamp requested in the catch-up URL) rather than real time — so it reflects what's playing in the recording, not what's live on the channel right now. Requires the channel to have EPG data assigned. The current program's title is prefixed to make it visually obvious this is a catch-up view, not live.

> **Note for Live TV:** This metric only works with actual EPG data. Channels using placeholder or dummy EPG sources will not have this metric.

**Example (Live TV with EPG):**
```
dispatcharr_stream_programming{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0",previous_title="Afternoon News",previous_subtitle="",previous_description="Local and national news coverage",previous_start_time="2026-01-02T17:00:00+00:00",previous_end_time="2026-01-02T18:00:00+00:00",current_title="The Evening News",current_subtitle="Special Report",current_description="Breaking news and analysis",current_start_time="2026-01-02T18:00:00+00:00",current_end_time="2026-01-02T19:00:00+00:00",next_title="Prime Time Drama",next_subtitle="Season 3 Episode 5",next_description="An exciting episode",next_start_time="2026-01-02T19:00:00+00:00",next_end_time="2026-01-02T20:00:00+00:00"} 0.5833
```

**Example (Timeshift with EPG):**
```
dispatcharr_stream_programming{type="timeshift",channel_uuid="177_T72IALNSc6edl9XWKJYr8g",channel_number="101",previous_title="Afternoon News",previous_subtitle="",previous_description="Local and national news coverage",previous_start_time="2026-07-18T17:00:00+00:00",previous_end_time="2026-07-18T18:00:00+00:00",current_title="Catchup-07-18-14:30: The Evening News",current_subtitle="Special Report",current_description="Breaking news and analysis",current_start_time="2026-07-18T18:00:00+00:00",current_end_time="2026-07-18T19:00:00+00:00",next_title="Prime Time Drama",next_subtitle="Season 3 Episode 5",next_description="An exciting episode",next_start_time="2026-07-18T19:00:00+00:00",next_end_time="2026-07-18T20:00:00+00:00"} 0.5833
```

**Example (VOD Movie):**
```
dispatcharr_stream_programming{type="vod",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474",previous_title="",previous_subtitle="",previous_description="",previous_start_time="",previous_end_time="",current_title="The Matrix",current_subtitle="1999 - Action, Sci-Fi",current_description="A computer hacker learns from mysterious rebels about the true nature of his reality and his role in the war against its controllers.",current_start_time="2026-02-16T19:30:45+00:00",current_end_time="2026-02-16T21:46:45+00:00",next_title="",next_subtitle="",next_description="",next_start_time="",next_end_time=""} 0.4200
```

**Example (VOD Episode):**
```
dispatcharr_stream_programming{type="vod",channel_uuid="vod_1771265648475_8156",channel_number="1771265648475",previous_title="",previous_subtitle="",previous_description="",previous_start_time="",previous_end_time="",current_title="Breaking Bad",current_subtitle="S03E05 - Más",current_description="Gus increases his efforts to lure Walt back into business, forcing a rift between Walt and Jesse.",current_start_time="2026-02-16T20:15:22+00:00",current_end_time="2026-02-16T21:02:22+00:00",next_title="",next_subtitle="",next_description="",next_start_time="",next_end_time=""} 0.1852
```

**Example queries:**
```promql
# Time remaining in current program/content (minutes) - Live TV
(1 - dispatcharr_stream_programming{type="live"}) * 
  (timestamp(dispatcharr_stream_programming{type="live",current_end_time!=""}) - 
   timestamp(dispatcharr_stream_programming{type="live",current_start_time!=""})) / 60

# Time remaining in VOD content (minutes)
(1 - dispatcharr_stream_programming{type="vod"}) * 
  (timestamp(dispatcharr_stream_programming{type="vod",current_end_time!=""}) - 
   timestamp(dispatcharr_stream_programming{type="vod",current_start_time!=""})) / 60

# Combine title and subtitle for display (works for both live and VOD)
label_join(
  dispatcharr_stream_programming,
  "program_full",
  " ",
  "current_title",
  "current_subtitle"
)

# Filter VOD by genre (from current_subtitle for movies)
dispatcharr_stream_programming{type="vod",current_subtitle=~".*Action.*"}

# Join with stream metadata for enriched dashboard
dispatcharr_stream_programming
* on(type, channel_uuid, channel_number) group_left(channel_name, logo_url, state)
  dispatcharr_stream_metadata
```

---

## Client Connection Metrics

*Optional metrics - disabled by default via `include_client_stats` setting*

### `dispatcharr_active_clients`
**Type:** gauge  
**Value:** Count of active client connections  
**Labels:** None

**Description:** Total number of currently active client connections across channel, preview, VOD, and timeshift streams.

**Example:**
```
dispatcharr_active_clients 15
```

### `dispatcharr_client_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `type` - Connection type: `"live"`, `"preview"`, `"vod"`, or `"timeshift"` (catch-up)
- `client_id` - Unique client connection ID
- `channel_uuid` - Channel UUID (live), preview worker ID (preview), session ID (VOD), or per-session stats ID (timeshift). Matches `dispatcharr_stream_metadata` for joins.
- `channel_number` - Channel number
- `ip_address` - Client IP address
- `user_agent` - Client user agent string
- `worker_id` - Dispatcharr worker ID handling the connection (live/VOD only; always `"unknown"` for timeshift, since the catch-up stats aggregator doesn't expose it)
- `channel_name` - Channel/content name (VOD/timeshift only)
- `real_channel_uuid` - Actual channel UUID (timeshift only — `channel_uuid` above is a per-session stats ID, not the real channel UUID)
- `session_id` - Catch-up session ID (timeshift only)
- `user_id`, `username` - Resolved Dispatcharr account (VOD/timeshift only)

**Description:** Metadata for each connected client, across live channel playback, previews, VOD, and catch-up sessions. Join with `dispatcharr_stream_metadata` on `channel_uuid` and `type` to get stream metadata.

**Example:**
```
dispatcharr_client_info{type="live",client_id="client_1735492847123_4567",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0",ip_address="192.168.1.100",user_agent="VLC/3.0.16 LibVLC/3.0.16",worker_id="worker_1"} 1
dispatcharr_client_info{type="timeshift",client_id="xyz",channel_uuid="177_T72IALNSc6edl9XWKJYr8g",channel_number="101",channel_name="ESPN",real_channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",session_id="T72IALNSc6edl9XWKJYr8g",ip_address="10.0.0.5",user_agent="VLC/3.0",worker_id="unknown",user_id="1",username="alice"} 1
```

### `dispatcharr_client_connection_duration_seconds`
**Type:** gauge  
**Value:** Duration in seconds since client connected  
**Labels:**
- `client_id` - Unique client connection ID
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** How long this client has been connected to the stream.

**Example:**
```
dispatcharr_client_connection_duration_seconds{client_id="client_1735492847123_4567",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 3847
```

### `dispatcharr_client_bytes_sent`
**Type:** counter  
**Value:** Total bytes sent to client  
**Labels:**
- `client_id` - Unique client connection ID
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Cumulative bytes transferred to this client connection.

**Example:**
```
dispatcharr_client_bytes_sent{client_id="client_1735492847123_4567",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 524288000
```

### `dispatcharr_client_avg_transfer_rate_bps`
**Type:** gauge  
**Value:** Average transfer rate in bits per second  
**Labels:**
- `client_id` - Unique client connection ID
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Average data transfer rate to this client over the connection lifetime. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_client_avg_transfer_rate_bps{client_id="client_1735492847123_4567",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 41604000
```

### `dispatcharr_client_current_transfer_rate_bps`
**Type:** gauge  
**Value:** Current transfer rate in bits per second  
**Labels:**
- `client_id` - Unique client connection ID
- `channel_uuid` - Channel UUID
- `channel_number` - Channel number

**Description:** Current/recent data transfer rate to this client. Use Grafana's "bits/sec" unit for automatic formatting.

**Example:**
```
dispatcharr_client_current_transfer_rate_bps{client_id="client_1735492847123_4567",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 43201600
```

---

## Profile Metrics

*Optional metrics - enabled by default via `include_m3u_stats` setting*

### `dispatcharr_profile_connections`
**Type:** gauge  
**Value:** Current connection count  
**Labels:**
- `profile_id` - Profile database ID
- `profile_name` - Profile name
- `account_name` - M3U account name

**Description:** Estimated current provider connections for this M3U profile. Includes live channel assignments, stream preview reservations, active VOD sessions, and timeshift pool entries with an active reservation. Each preview assignment and timeshift pool entry counts once, regardless of viewer or hold count. Preview reservations are counted until Dispatcharr removes their assignment keys, including delayed shutdown; stale assignment keys may temporarily overstate usage.

**Example:**
```
dispatcharr_profile_connections{profile_id="3",profile_name="Default",account_name="Provider A"} 5
```

### `dispatcharr_profile_max_connections`
**Type:** gauge  
**Value:** Maximum allowed connections  
**Labels:**
- `profile_id` - Profile database ID
- `profile_name` - Profile name
- `account_name` - M3U account name

**Description:** Maximum allowed connections for this M3U profile (0 = unlimited).

**Example:**
```
dispatcharr_profile_max_connections{profile_id="3",profile_name="Default",account_name="Provider A"} 10
```

### `dispatcharr_profile_connection_usage`
**Type:** gauge  
**Value:** Usage ratio (0.0 to 1.0)  
**Labels:**
- `profile_id` - Profile database ID
- `profile_name` - Profile name
- `account_name` - M3U account name

**Description:** Connection usage ratio (current/max). Only present if max_connections > 0.

**Example:**
```
dispatcharr_profile_connection_usage{profile_id="3",profile_name="Default",account_name="Provider A"} 0.5
```

### `dispatcharr_profile_days_to_expiry`
**Type:** gauge\
**Value:** Whole days remaining until expiry\
**Labels:**
- `profile_id` - Profile database ID
- `profile_name` - Profile name
- `account_name` - M3U account name

**Description:** Days until the XC profile expires. A value of `0` means the profile has expired or has less than a full day remaining. A value of `-1` means no valid expiry is set.

### `dispatcharr_stream_profile_connections`
**Type:** gauge  
**Value:** Current connection count  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number

**Description:** Current connections for the M3U profile used by this specific stream. Only emitted if the stream has an associated profile.

**Example:**
```
dispatcharr_stream_profile_connections{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 3
```

### `dispatcharr_stream_profile_max_connections`
**Type:** gauge  
**Value:** Maximum allowed connections  
**Labels:**
- `type` - Stream type: "live" or "vod"
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number

**Description:** Maximum allowed connections for the M3U profile used by this stream. Only emitted if the stream has an associated profile.

**Example:**
```
dispatcharr_stream_profile_max_connections{type="live",channel_uuid="12572661-bc4b-4937-8501-665c8a4ca1e1",channel_number="1001.0"} 10
```

---

## Client Connection Metrics

*Optional metrics - disabled by default via `include_client_stats` setting*

Client metrics are differentiated by the `type` label:
- `type="live"` - Clients streaming live channels
- `type="preview"` - Clients viewing stream previews
- `type="vod"` - Clients streaming VOD content
- `type="timeshift"` - Clients viewing catch-up sessions

### `dispatcharr_active_clients`
**Type:** gauge  
**Value:** Client count  
**Labels:** None

**Description:** Total number of active client connections across live, preview, VOD, and timeshift streams.

**Example:**
```
dispatcharr_active_clients 5
```

### `dispatcharr_client_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `type` - Connection type: "live" or "vod"
- `client_id` - Unique client identifier
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)
- `user_id` - Dispatcharr user ID (empty string if unauthenticated)
- `username` - Username (empty string if unauthenticated)
- `ip_address` - Client IP address
- `user_agent` - Client user agent string
- `worker_id` - Dispatcharr worker ID
- VOD-specific: `content_uuid`, `channel_name`, `content_type`

**Description:** Metadata about each active client connection. Note: VOD sessions are counted as single clients even if they have multiple active HTTP streams.

**Example:**
```
dispatcharr_client_info{type="live",client_id="client_1771267188580_6007",channel_uuid="8c9d9b93-b626-42ce-a82f-2509fd8e606d",channel_number="101.0",user_id="1",username="alice",ip_address="192.168.1.100",user_agent="VLC/3.0.21 LibVLC/3.0.21",worker_id="7a98b87ad2e3:164"} 1
dispatcharr_client_info{type="vod",client_id="vod_1771265648474_7145",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474",user_id="2",username="bob",content_uuid="d6ec6373-dbd2-4a35-a851-712f88e4768c",channel_name="1660 Vine (2022)",content_type="movie",ip_address="192.168.1.121",user_agent="Mozilla/5.0",worker_id="7a98b87ad2e3-164"} 1
```

### `dispatcharr_client_connection_duration_seconds`
**Type:** gauge  
**Value:** Duration in seconds  
**Labels:**
- `type` - Connection type: "live" or "vod"
- `client_id` - Unique client identifier
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** How long the client has been connected.

**Example:**
```
dispatcharr_client_connection_duration_seconds{type="live",client_id="client_1771267188580_6007",channel_uuid="8c9d9b93-b626-42ce-a82f-2509fd8e606d",channel_number="101.0"} 22
dispatcharr_client_connection_duration_seconds{type="vod",client_id="vod_1771265648474_7145",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 13
```

### `dispatcharr_client_bytes_sent`
**Type:** counter  
**Value:** Total bytes sent  
**Labels:**
- `type` - Connection type: "live" or "vod"
- `client_id` - Unique client identifier
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Total bytes transferred to the client.

**Example:**
```
dispatcharr_client_bytes_sent{type="live",client_id="client_1771267188580_6007",channel_uuid="8c9d9b93-b626-42ce-a82f-2509fd8e606d",channel_number="101.0"} 16887288
dispatcharr_client_bytes_sent{type="vod",client_id="vod_1771265648474_7145",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 35635200
```

### `dispatcharr_client_avg_transfer_rate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Connection type: "live" or "vod"
- `client_id` - Unique client identifier
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Average transfer rate to the client.

**Example:**
```
dispatcharr_client_avg_transfer_rate_bps{type="live",client_id="client_1771267188580_6007",channel_uuid="8c9d9b93-b626-42ce-a82f-2509fd8e606d",channel_number="101.0"} 6634400.0
dispatcharr_client_avg_transfer_rate_bps{type="vod",client_id="vod_1771265648474_7145",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 21929353.84
```

### `dispatcharr_client_current_transfer_rate_bps`
**Type:** gauge  
**Value:** Bitrate in bits per second  
**Labels:**
- `type` - Connection type: "live" or "vod"
- `client_id` - Unique client identifier
- `channel_uuid` - Stream identifier
- `channel_number` - Stream number (numeric)

**Description:** Current transfer rate to the client. For live channels, this is the real-time rate from Redis. For VOD, this uses the average rate (since VOD bitrate is typically stable).

**Example:**
```
dispatcharr_client_current_transfer_rate_bps{type="live",client_id="client_1771267188580_6007",channel_uuid="8c9d9b93-b626-42ce-a82f-2509fd8e606d",channel_number="101.0"} 9025062.4
dispatcharr_client_current_transfer_rate_bps{type="vod",client_id="vod_1771265648474_7145",channel_uuid="vod_1771265648474_7145",channel_number="1771265648474"} 21929353.84
```

---

## User Metrics

*Optional metrics - disabled by default via `include_user_stats` setting*

These metrics expose user account information. Only enable on private networks.

### `dispatcharr_user_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `user_id` - Dispatcharr user ID
- `username` - Username
- `user_level` - Role: `"streamer"` (0), `"standard"` (1), or `"admin"` (10+)
- `is_staff` - Django staff flag (`"true"` / `"false"`)

**Description:** Per-user static information. Join with other user metrics on `user_id`.

**Example:**
```
dispatcharr_user_info{user_id="1",username="alice",user_level="admin",is_staff="true"} 1
dispatcharr_user_info{user_id="2",username="bob",user_level="streamer",is_staff="false"} 1
```

### `dispatcharr_user_date_joined_timestamp`
**Type:** gauge  
**Value:** Unix timestamp of when the user account was created  
**Labels:**
- `user_id` - Dispatcharr user ID
- `username` - Username

**Description:** Unix timestamp of when the user account was created. Use with `time() - dispatcharr_user_date_joined_timestamp` to calculate account age.

**Example:**
```
dispatcharr_user_date_joined_timestamp{user_id="1",username="alice"} 1700000000
dispatcharr_user_date_joined_timestamp{user_id="2",username="bob"} 1710000000
```

### `dispatcharr_user_stream_limit`
**Type:** gauge  
**Value:** Configured concurrent stream limit (0 = unlimited)  
**Labels:**
- `user_id` - Dispatcharr user ID
- `username` - Username

**Description:** The maximum number of concurrent streams configured for each user. A value of `0` means no limit is enforced.

**Example:**
```
dispatcharr_user_stream_limit{user_id="1",username="alice"} 0
dispatcharr_user_stream_limit{user_id="2",username="bob"} 2
```

### `dispatcharr_user_active_streams`
**Type:** gauge  
**Value:** Current active stream count  
**Labels:**
- `user_id` - Dispatcharr user ID
- `username` - Username

**Description:** Number of streams currently active for each user, counting both live channel clients and active VOD sessions.

**Example:**
```
dispatcharr_user_active_streams{user_id="1",username="alice"} 1
dispatcharr_user_active_streams{user_id="2",username="bob"} 2
```

**Example queries:**
```promql
# Stream usage ratio per user (requires stream_limit > 0)
dispatcharr_user_active_streams / dispatcharr_user_stream_limit > 0

# Users at or over their stream limit
dispatcharr_user_active_streams >= dispatcharr_user_stream_limit
  and dispatcharr_user_stream_limit > 0

# Account age in days
(time() - dispatcharr_user_date_joined_timestamp) / 86400
```

---

## Plugin Metrics

*Optional metrics - disabled by default via `include_plugin_stats` setting*

### `dispatcharr_plugins`
**Type:** gauge  
**Value:** Plugin count  
**Labels:**
- `status` - "total", "enabled", "deprecated", or "managed"

**Example:**
```
dispatcharr_plugins{status="total"} 5
dispatcharr_plugins{status="enabled"} 3
dispatcharr_plugins{status="deprecated"} 0
dispatcharr_plugins{status="managed"} 2
```

### `dispatcharr_plugin_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `key` - Plugin key
- `name` - Plugin name
- `version` - Installed plugin version
- `enabled` - Whether the plugin is enabled (`"true"` / `"false"`)
- `deprecated` - Whether the plugin is marked deprecated (`"true"` / `"false"`)
- `is_managed` - Whether the plugin was installed from a repo (`"true"` / `"false"`)

**Example:**
```
dispatcharr_plugin_info{key="dispatcharr_exporter",name="Dispatcharr Exporter",version="3.1.0",enabled="true",deprecated="false",is_managed="true"} 1
```

### `dispatcharr_plugin_service_state`

**Type:** gauge

**Value:** Always 1, with labels `key` and `state`. States are `starting`, `running`, `stopping`, `stopped`, `failed`, `exited`, and `unknown`.

**Description:** The last service state reported by Dispatcharr. Health records expire, so `unknown` can mean a plugin has no persistent service, is disabled, is prevented from starting by safe mode, or has no current usable health record. It does not mean healthy or failed. No runtime metrics are emitted when Redis is unavailable.

```promql
dispatcharr_plugin_service_state{state=~"failed|exited"}
```

### `dispatcharr_plugin_service_failures`

**Type:** gauge

**Value:** Failure count in the current service health record, labeled by plugin `key`. This is not a lifetime counter and may reset or disappear as leadership and records change.

### `dispatcharr_plugin_service_health_timestamp_seconds`

**Type:** gauge

**Value:** Unix timestamp of the service health record, labeled by plugin `key`. The failures and timestamp metrics are omitted if Dispatcharr has not reported valid values.

### `dispatcharr_plugin_task_history_entries`

**Type:** gauge

**Value:** Number of retained task history entries, labeled by plugin `key` and `status` (`running`, `ok`, `partial`, `error`, or `unknown`).

**Description:** A snapshot of Dispatcharr's capped, expiring, best-effort task history, not a lifetime counter. Only statuses present in the retained history are emitted. A missing series does not establish that a task never ran or that history was successfully read. Task IDs, messages, results, and parameters are not exported.

### `dispatcharr_plugin_task_history_last_started_timestamp_seconds`

**Type:** gauge

**Value:** Unix start timestamp of the newest retained task with a valid start time, labeled by plugin `key`. It is absent when no usable retained task is available and can disappear when history expires.

### `dispatcharr_plugin_repos`
**Type:** gauge  
**Value:** Plugin repository count  
**Labels:**
- `status` - "total", "enabled", or "official"

### `dispatcharr_plugin_repo_info`
**Type:** gauge  
**Value:** Always 1  
**Labels:**
- `name` - Repository name
- `is_official` - Whether this is the official Dispatcharr plugin repo (`"true"` / `"false"`)
- `enabled` - Whether the repo is enabled (`"true"` / `"false"`)
- `signature_verified` - Manifest signature verification status (`"true"` / `"false"` / `"none"`)
- `last_fetch_status` - Result of the last manifest fetch attempt
- `url` - Repository manifest URL (only included when `include_source_urls` is enabled)

### `dispatcharr_plugin_repo_last_fetch_timestamp`
**Type:** gauge  
**Value:** Unix timestamp of the last manifest fetch for this repository  
**Labels:** `name`, `is_official`

---

## Common PromQL Query Patterns

### Basic Queries
```promql
# All active streams (live + VOD)
dispatcharr_active_streams

# Only live streams
count(dispatcharr_stream_active_clients{type="live"})

# Only VOD streams
count(dispatcharr_stream_active_clients{type="vod"})

# All active clients (live + VOD)
dispatcharr_active_clients

# FPS for specific channel
dispatcharr_stream_fps{channel_uuid="..."}

# Detect fallback (backup stream active) - live only
dispatcharr_stream_index > 0

# Sort channels by number
sort(dispatcharr_stream_channel_number)

# Client connection durations
dispatcharr_client_connection_duration_seconds

# Clients connected for over 1 hour
dispatcharr_client_connection_duration_seconds > 3600
```

### Working with Live + VOD Unified Metrics
```promql
# Total active streams across both types
sum(dispatcharr_stream_active_clients)

# Total active streams by type
sum by (type) (dispatcharr_stream_active_clients)

# Total bitrate across all streams (live + VOD)
sum(dispatcharr_stream_avg_bitrate_bps)

# Average bitrate by type
avg by (type) (dispatcharr_stream_avg_bitrate_bps)

# Profile connections including both live and VOD
dispatcharr_profile_connections

# Join VOD metadata to get content name
dispatcharr_stream_uptime_seconds{type="vod"}
  * on(channel_uuid, channel_number) group_left(channel_name, content_type)
  dispatcharr_stream_metadata
```

### Client Queries
```promql
# Total bytes sent to all clients (live + VOD)
sum(dispatcharr_client_bytes_sent)

# Total bytes sent per stream
sum by (type, channel_uuid, channel_number) (dispatcharr_client_bytes_sent)

# Average transfer rate across all clients (in bps)
avg(dispatcharr_client_avg_transfer_rate_bps)

# Average transfer rate in Mbps for display
avg(dispatcharr_client_avg_transfer_rate_bps) / 1000000

# Client connection duration with IP and user agent
dispatcharr_client_connection_duration_seconds
  * on(type, client_id, channel_uuid, channel_number) group_left(ip_address, user_agent)
  dispatcharr_client_info

# Client info with stream metadata (double join)
dispatcharr_client_info
  * on(type, channel_uuid, channel_number) group_left(channel_name, provider, content_type)
  dispatcharr_stream_metadata

# VOD client connections with content name
dispatcharr_client_info{type="vod"}
  * on(channel_uuid, channel_number) group_left(channel_name)
  dispatcharr_stream_metadata
```

### Enriched Queries (with joins)
```promql
# FPS with provider information (live only)
dispatcharr_stream_fps
  * on(channel_uuid, channel_number) group_left(provider, stream_name)
  dispatcharr_stream_metadata{type="live"}

# Total transfer with full metadata
dispatcharr_stream_total_transfer_mb
  * on(type, channel_uuid, channel_number) group_left(logo_url, resolution, video_codec, channel_name)
  dispatcharr_stream_metadata

# Stream uptime with index (live only)
dispatcharr_stream_uptime_seconds{type="live"}
  + on(channel_uuid, channel_number)
  dispatcharr_stream_index

# VOD streams with category
dispatcharr_stream_uptime_seconds{type="vod"}
  * on(channel_uuid, channel_number) group_left(channel_group, content_type)
  dispatcharr_stream_metadata
```

### Alerts
```promql
# Alert on stream fallback
dispatcharr_stream_index > 0

# Alert on high profile usage
dispatcharr_profile_connection_usage > 0.9

# Alert on M3U account errors
dispatcharr_m3u_account_status{status="error"} > 0

```
