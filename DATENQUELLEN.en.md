[Deutsch](DATENQUELLEN.md) · English

# Data sources and what the readings tell you

## Codex logs

The collector reads JSONL files and supported Zstandard archives in `~/.codex/sessions` and `~/.codex/archived_sessions`. Available fields vary by Codex version and session type.

| Source | How the collector uses it |
| --- | --- |
| `session_meta` | The first metadata record identifies the thread. A child file can contain additional metadata from its parent later in the file. Several threads may share a `session_id`. |
| `turn_context`, `task_started` | Model, reasoning effort, and turn ID when available. Each turn with measured usage counts as a task for reporting purposes. |
| `token_usage_record` | Usage for one response in `usage`, including separately reported components. The `response_id` identifies copies of the same response. Older versions sometimes omit the model from individual records. |
| `event_msg.token_count` | Cumulative totals, usage for the last response, and account-wide limits when available. |
| `session_index.jsonl` | A local index with IDs, titles, and update times. The collector reads it only if you explicitly enable title sharing. |
| `state_5.sqlite` | The internal schema varies by version. The collector does not require this database. |

The collector suggests project names from the last directory component or a recognized local Git worktree reference. Automatically created folders under `Codex/YYYY-MM-DD` appear as **No project** because their names can contain parts of a prompt. A pseudonymous path ID lets you correct mappings. Different projects can have the same name, so review the mappings in the dashboard.

## Counting rules and independent verification

1. Modern logs report usage for each response. The collector uses those measurements and matches each one to the overlapping quota notification that follows. In some real logs, the cumulative counters in the two formats diverge over long sessions. The collector therefore also checks the most recent individual usage value.
2. With the older format, the collector counts positive increases in the cumulative total. If the last individual usage value matches the increase, its component counts apply. Otherwise the collector reports the component differences it can calculate. Unchanged or decreasing counters add no usage. An isolated first reading can cover several earlier responses. The collector assigns that reading to the time it was observed.
3. For subagents, reviews, and forks, the collector excludes inherited opening balances. It ignores individual records belonging to another thread. For older forks, it checks timestamps and compares the first cumulative value with the individual usage value. Incomplete copies and counter restarts can remain ambiguous without reliable IDs and timestamps.
4. The collector derives the event ID from the response ID. For older events, it uses the thread, cumulative total, and usage. The server and local buffer both recognize repeated IDs. When devices report the same event, the first device to report it gets the attribution. Copied records cannot reliably establish where execution took place.
5. The total consists of input and output tokens. It already includes cached and reasoning tokens. Missing components remain unknown. The application never infers quota percentages from token counts.

To repeat the independent check locally, run `PYTHONPATH=. python3 tests/check_archive.py` from the project directory. It reads only compressed archives. The check compares files individually, so it counts separate copies that the production import would merge. Future log formats may require manual review.

## Quotas and the official interface

The monitor distinguishes the 10,080-minute weekly window from the 300-minute short window. An account may report only one of them. Older readings cannot establish whether a window is still active.

The [official App Server documentation](https://developers.openai.com/codex/app-server/) describes `account/rateLimits/read`, the `account/rateLimits/updated` notification, and the `account/usage/read` summary. The optional `--live` flag uses only initialization and `account/rateLimits/read` over local standard input and output. It handles the multi-limit view `rateLimitsByLimitId` or the single view `rateLimits`, including `rateLimitResetCredits.availableCount` when reported. Availability depends on the CLI version and sign-in state. The monitor never redeems credits or adds an account-wide usage summary to local token totals.

The collector sends timestamps as Unix seconds. The server stores one reading per limit per second. Within a file, the collector keeps the last observation in that second. Across devices, the first confirmed reading wins. The collector skips windows without a reliable duration or percentage. It does not import credits separately when there is no corresponding window.

## Privacy and data quality

Regular Codex synchronization sends only pseudonymous IDs, the short project name, an optional short title, timestamp, type, model, reasoning effort, token fields, quota data, and numeric quality counters. Pairing also uses a device name you choose and a setup code. During synchronization, the collector sends its device credential only to your own monitor. The transmission schema excludes Codex credentials, messages, Git URLs, and tool outputs. Hashes let the monitor recognize repeated records but cannot guarantee anonymity.

The collector uses file size, modification time, and file ID to skip unchanged files. It rereads changed files locally. This costs more than tracking a byte offset for large active files, but it also handles rewritten and archived files. For Codex usage and quotas, the collector sends only records whose IDs the server has yet to acknowledge. Optional agent reporting separately sends a snapshot of the fields described below.

| Quality counter in the collector | Meaning |
| --- | --- |
| `Dateien`, `Geerbt`, `Wiederholungen` | Files read and inherited or repeated observations skipped to prevent double counting |
| `Ohne Summe`, `Erststände`, `Differenzen`, `Rücksprünge` | Missing totals, initial readings, calculated differences, or decreases in historical counters |
| `Fehler` | Corrupt or inconsistent lines. The collector writes a short hash of the filename and up to three line numbers per file to standard error. |
| `Lesefehler`, `zstd fehlt`, `Quelle fehlt` | Unavailable files, missing decompression support, or a missing sessions folder |
| `Live`, `Live-Fehler` | Unix timestamp of a successful optional live query or a failed query |

A record can still supply quota readings even if its usage total is unreliable. The monitor leaves usage unknown for chats without attributable measurements. These readings cannot establish invoice amounts, exact costs per plugin, plugin calls, or actual API charges.

The collector records sessions without measurements as metadata with unknown token fields. They appear in the chat list by session start time. The overview and billing analysis omit them. As soon as a corresponding usage measurement arrives, the chat list shows the measured session. The independent check uses only the fixed set of archived records.

## Global special resets and Codex services

[Codex Reset](https://codex-reset.com/) is an independent public source. The server reads three datasets through its [documented JSON API](https://codex-reset.com/developers/). The [OpenAPI specification](https://codex-reset.com/openapi.json) describes the flags for confirmations, previews, and additional credits.

| Endpoint | What the monitor displays |
| --- | --- |
| [Forecast](https://codex-reset.com/api/forecast) | Estimated chance of a global special reset within the next 24 and 48 hours, confidence, update time, most recently reported reset, and any active notice. The 48-hour period includes the first 24 hours. |
| [Timeline](https://codex-reset.com/api/timeline) | The five most recent confirmed global announcements with links and Berlin timestamps. The latest reported grant of extra reset credits appears separately below. The timestamps refer to announcements. Individual accounts may receive the reset later. |
| [Status](https://codex-reset.com/api/status-history) | The overall Codex status and the status of each tracked service, as reported by Codex Reset. “Unknown” means no usable status is available for that service. Check [OpenAI Status](https://status.openai.com/) for comparison. |

The server uses fixed HTTPS URLs and identifies itself as a private Codex Monitor instance. The provider sees the public IP address and the User-Agent. Browsers and individual collectors do not need to query these sources. The server sends no account or device IDs, projects, conversations, tokens, or settings. Links to the provider and original announcements open only when you choose to follow them.

The server checks in the background every 30 seconds whether a refresh is due. It normally refreshes the forecast and timeline about every 90 seconds and the status about every five minutes. After an HTTP 429 response, it pauses requests according to `Retry-After`. If a request fails, the last timeline remains in the local cache. The monitor marks expired forecasts and status reports as stale. It checks the source timestamps, the expiration time of the published copy, and any errors from the most recent request.

The authenticated local endpoint `/api/data` returns these datasets under `codex_reset`, with `source` linking to [codex-reset.com](https://codex-reset.com/). The server stores public data in the existing news cache and keeps it separate from personal measurements.

## Live agents

The server keeps only the latest snapshot per device in memory. After a restart, the next upload repopulates the view. **Live** and **Topologies** cover the past 30 minutes. A session stops counting as running after 20 seconds without a collector report or 120 seconds without a session event. Local events alone cannot confirm that a process has ended.

`GET /api/activity` returns the current session snapshot. Use `GET /api/activity?actions=true` to include up to 24 of the most recent tool events per session from the past 30 minutes. Only calls with an ID and timestamp qualify as individual tool events. The log also shows session starts and latest status updates when available. Each event contains a pseudonymous ID, tool name and timestamp. Arguments, outputs and chat text are excluded. Hermes uses the timestamp of the tool message. This limited history cannot provide a complete audit trail.

Local mode uses [agent settings](ui/README.en.md#local-agents). Codex tool events are enabled initially. Regular Codex usage and limit tracking always stays active. With Codex enabled, the local collector reads only `threads.id` and `threads.model_provider` from `state_5.sqlite` for provider detection (up to 25,000 entries). It maps pseudonymous session IDs locally and sends only recognized provider names or the shared label `custom`. Sessions without a match stay visible. A model provider identifies neither an API key nor a billing method.

The Hermes provider filter only affects the display. For tools, the last API reported for the session applies.

In multi-device mode, Codex is enabled by default. `--agents` or `agents.enabled` adds Codex tool events and Hermes. `--claude` or `claude.enabled` reads only local Claude Code project logs in `~/.claude/projects` or `$CLAUDE_CONFIG_DIR/projects`.

In either mode, Grok appears only when Hermes reports it through xAI. Live snapshots exclude chat content. Their token counts never affect billing or quotas. See [collector setup](COLLECTOR-SETUP.en.md#live-agents).

## Hermes and MCP

When agent reporting is enabled, the collector reads the local `state.db` in the Hermes directory and the databases under `profiles`. The table `session_model_usage` contains a cumulative reading for each combination of session, provider, model, and task. The session’s `source` field identifies subagent activity. The profile databases cannot reliably tie usage to a specific API key. The monitor shows only the service and a recognized hostname or the category **Local** or **Custom endpoint**.

Hermes MCP statistics use only technical fields from entries with the `tool` role and a name in the form `mcp__service__tool`. The collector merges copies created during compaction within a session using the tool call ID or UID. Without either identifier, it cannot reliably merge duplicates. The collector does not query the content of tool entries. An entry alone cannot establish that the intended operation succeeded.

For Codex, structured records come from the `thread_items` table in `thread_history_1.sqlite`, filtered to type `mcpToolCall`. Direct function calls from session files supplement that history. The call ID links the two sources. Status from the history record takes precedence. Calls to a programming environment can contain further requests. The monitor counts only individually documented MCP calls. It does not search scripts or outputs for possible calls.

Current tool availability comes from the global Codex MCP settings and the MCP rules for each Hermes profile. The display accounts for explicit blocks and tool lists. Missing entries, failed executions, and long periods of inactivity do not establish that a tool is disabled. You can show its historical calls again at any time.
