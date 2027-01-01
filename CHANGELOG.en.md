[Deutsch](CHANGELOG.md) · English

# 0.1.0 · December 30, 2026

The first local release includes a compact, single-page overview, eight detail sections, two color schemes and a system mode. It supports JSONL and Zstandard, incremental sync, account-wide limits, project corrections, cost comparisons, internal notifications and news. It also includes Docker Compose, a versioned database, TLS, an optional macOS collector and a tested restore procedure.

## Local mode

- New installations with `--local` accept data only from the computer running the server. Without this flag, device pairing remains available. Updates preserve the current mode. [Switch an existing installation to local mode](INSTALLATION.en.md#switch-to-local-mode)
- In local mode, the agent selector replaces the device filter. **Settings → Agents** shows detected sources and provides switches for Codex, Hermes, Claude Code and separate provider filters for Codex and Hermes.

## December 30, 2026 · Desktop and planning

A wide two-column layout, direct navigation, graphite and green tones, a shared weekly rule with date exceptions, daily targets and cumulative weekly totals. The monitor stores settings in the existing JSON record. The collector protocol is unchanged.

## December 30, 2026 · Interactive overview

The home page shows the daily target, weekly usage and reset side by side. New features include a gauge created in Blender, editable usage days with undo, a calendar preview, a local simulation, a plan chart and a breakdown chart. The date filter starts on “Today”. Saved calendar data and the collector remain compatible.

## December 30, 2026 · Breaks in the weekly plan

Enter a duration or fixed times to reduce the weight of individual days before the reset. The preview shows available time and daily budget. You can save and undo breaks for a specific date, a weekday or every day. Existing full-day exceptions remain valid. The optional `schedule.breaks` field uses the existing settings record and requires no database migration.

## December 30, 2026 · Both limits at a glance

The overview shows the five-hour and weekly limits side by side, with separate gauges, reset times down to the second and the latest readings. Expired readings move to the history. “Limits and resets” shows the selected limit first. You can inspect the complete history, an individual window or the last five hours of the current weekly window.

## December 30, 2026 · Mac mini and MacBook Pro

A device filter narrows the projects, chats, tokens and estimated API costs shown. The weekly plan and limits still cover the whole account. Folders with the same name on different Macs appear separately by default. The devices page shows last contact, project and chat counts, daily usage and pairing instructions. The new macOS package includes a setup script you can double-click. It verifies the local CA and uses a time-limited, single-use code.

The calendar now offers a reserve and previews of three allocation strategies. Existing settings remain valid. On a Pro plan without an active short window, the overview charts measured usage against the weekly limit over the past five hours. The [comparison of six apps](VERGLEICH.en.md) explains the selection. No database migration was necessary.

## December 30, 2026 · Global special resets

The overview shows the 24-hour and 48-hour forecasts from [codex-reset.com](https://codex-reset.com/). “Limits and resets” now includes the global report history, separately reported credits and service status. The “Special resets” news filter and an optional notification supplement local account readings. Weekly planning remains independent of the forecast. The server uses the existing news cache.

## December 31, 2026 · Passkeys for the shared account

WebAuthn adds passkey support alongside password sign-in. Registration applies to the shared monitor account. Settings show when each passkey was created and last used. Revoking a passkey ends all associated sessions. Migration 002 adds registration and session tracking. The existing IP address remains available for data sources and password access.

## December 31, 2026 · Model statistics

The new “Models” page covers the entire recorded period with rankings, monthly trends, token shares and details for each model. “Chats only” limits the results to user chats. The overview remembers the “Models · All time” selection under “Breakdown”. The analysis uses existing readings.

## December 31, 2026 · Settings and network access

The gear opens settings for network access, sign-in, appearance, notifications and backups. On the Mac mini, the monitor shows both HTTPS addresses and checks connectivity. Users can change access and port settings after confirming their password. The base port remains available locally.

## December 31, 2026 · Agents and MCP

“Agents & MCP” shows Hermes usage by profile, provider, model, task and subagent. A second view summarizes directly logged MCP calls from Codex and Hermes. Search by service, tool, assigned project or profile. Disabled tools can remain visible. Automatic collection is active on the Mac mini.

## December 31, 2026 · Direct navigation and compact weekly plan

The first fixed sidebar provided access to all 12 sections available at the time. Four destinations were directly accessible at the bottom on small screens. The overview includes totals for models, Hermes and MCP. The browser remembers the selected breakdown. Seven day buttons provide direct access to breaks. The MCP search and active filters can be reset together.

## December 31, 2026 · API cost comparison

The overview estimates model costs for four periods. The costs page shows what share of tokens could be priced and compares the monthly estimate with a €100 subscription. Twelve built-in standard rates, a fixed example exchange rate from the ECB, separate cache prices and an approximation for long requests supplement custom prices with effective dates.

## December 31, 2026 · News

News opens with a filtered selection from the past 30 days. The counter tracks unread featured items from the past seven days. Search covers the local archive. Additional features include source and topic filters, grouped special reset reports and direct links to model usage. News and notifications share read status. Bulk actions support undo.

## December 31, 2026 · Appearance and charts

New Blender gauges and an app icon, coordinated colors for both modes, a more prominent daily budget and animated charts. The browser remembers the local animation preference. Gaps in the history chart remain unfilled. When the date changes, the usage chart retains the previous period until new data arrives. The sidebar once again has its own width in dark mode.

## December 31, 2026 · Overview and controls

The overview adjusts the height of the weekly plan and charts to fit the window. The desktop header stays visible. Separate timestamps distinguish the latest data fetch from the quota reading. On a phone, tapping “Usage” next to the date jumps directly to the charts.

Open hours with readings by clicking or using the keyboard. “Full day” returns to the hourly view. When you change the date range, a loading indicator identifies pending values. You can correct invalid date ranges in the form. The limits page prioritizes personal readings and history. Earlier limits are available on demand.

## December 31, 2026 · Interactive overview

- Select a range in the token usage chart with a mouse, touchscreen or keyboard. Token counts, estimated API costs and the breakdown then reflect that selection.
- Click a ring segment to highlight its contribution to the bars. Resetting the selection preserves the all-time model view.
- The clock in the weekly plan opens a preview of the daily break duration. The daily budget and allocation update as you move the slider. Saved changes support undo.

## December 31, 2026 · Direct controls without dropdowns

- Buttons, charts, sortable headings and inline suggestions replace 23 dropdowns and two suggestion menus.
- Select a date range in two clicks on the calendar. Use the arrows to move between active hours. Choose among five breakdown views directly on the ring.
- Compare budget strategies with small bar charts, filter topics and sources directly, and switch currencies and colors in place.
- Button groups support arrow keys, Home and End. Long lists support search. Small screens display date ranges in a grid.

## December 31, 2026 · Themes

- Six interactive previews in the header and under “Settings → Appearance”. Each theme supports light, dark and system modes.
- Charts, rings, the weekly plan, navigation and forms immediately adopt the new colors. The status indicator for an operational service stays green.
- The browser stores the selection locally and syncs it across open tabs at the same address. The existing brightness setting is retained. The default theme is “Classic”.

## December 31, 2026 · Custom themes

- Create named themes from any preset, with separate colors for light and dark modes. Use the pencil icon to edit or delete a saved theme.
- Each variant has 13 colors, a color field, a hue slider, hexadecimal input and a contrast indicator. Both the current page and the thumbnail immediately reflect changes. Individual colors can be reset.
- Drafts stay in the open editor. Other tabs adopt the selection only after you save. The editor flags conflicts when the same theme is edited concurrently.

## Installation and updates from GitHub

- Quick start downloads the source from GitHub and builds the UI in a container. On new installations, `--local` binds the server to this computer. By default, the server listens only on the local machine.
- When switching versions, the updater verifies the backup in a temporary database. Existing configuration and device credentials are preserved.
- “Devices” provides installation commands you can copy for macOS, Linux and Windows. The terminal prompts for the one-time code.

## German and English interface and documentation

- Choose German or English under “Settings → Appearance → Language”. German is the default. Each browser stores the selection separately for each origin.
- The time zone remains `Europe/Berlin`. The selected currency stays the same. Third-party news and data appear in their original language.
- The documentation links directly between its German and English editions.

## Live agents

- **Live** (`#live`) replaces the header dialog. The page sits just below Overview and comes second in the mobile bar. A badge counts active agents on the selected devices. The server keeps only the latest snapshot per device in memory.
- A filterable event log shows up to 24 tool events per session from the past 30 minutes beside the timeline. On narrow screens the log appears below the chart. Pausing freezes only the display.
- `watch` checks activity every 5 seconds. New macOS installations and quick-start upgrades use a persistent LaunchAgent. See [instructions for older installations](COLLECTOR-SETUP.en.md#live-agents).
- Codex is enabled by default. Hermes and local Claude Code activity can be enabled independently.

## Agent topology

Open **Topologies** just below **Live** or tap **Graph** on mobile to see sessions and subagents grouped by source in local mode or by device in multi-device mode. Dashed lines lead to the last reported tool and, for Hermes, the most recently recorded API.

**Topologies** (`#topologien`) now has its own page. The graph fills the available width until you enable the event log. **Open in Live** follows the selected session on the timeline.
