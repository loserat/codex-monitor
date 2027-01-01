[Deutsch](README.md) · English

# Codex Monitor · User interface 0.1.0

## Using the dashboard

On desktop, the left sidebar lists 13 pages in local mode. Multi-device mode adds **Devices** as the 14th page. On a phone, the bottom bar shows “Today”, “Live”, “Graph”, “Limits”, “Hermes”, “MCP” and “More”. Open “More” to reach the other pages.

The tick on each ring marks the fraction of time remaining at the last reading. The coloured arc shows the quota left. “Limits and resets” compares usage to elapsed time. The weekly plan still accounts for breaks and the reserve.

### Language

To switch from the default German interface to English, open **Einstellungen → Darstellung → Sprache** and select **English**. In English, open **Settings → Appearance → Language** to choose **Deutsch** or **English**. On a phone, look for settings under “Mehr” or “More”.

Each browser saves the language separately for each origin, defined by the protocol, host and port. If you switch between the IP address and the local server name, you can choose a different language for each.

The time zone stays on `Europe/Berlin`. Changing the language leaves the selected currency and saved amounts unchanged. Third-party news and data remain in their original language.

### Themes

Open the color palette in the upper right or go to “Settings → Appearance”. The six previews show Classic, Cobalt, Iris, Copper, Forest and Graphite. Use the arrow keys to move between cards. Press Enter or click a card to apply its colors. In settings, the picker stays open so you can compare colors directly.

“System” follows your device’s light or dark mode. “Light” and “Dark” stay fixed. On desktop, the sun or moon icon switches directly between the two modes while keeping your chosen theme.

Your browser saves the theme and display mode locally. Changes appear in other tabs open at the same address in the same browser profile. Other devices, browser profiles and addresses keep their own settings. For the original color scheme, choose “Classic”.

### Create a custom theme

1. Choose an existing theme as your starting point. Open the palette in the upper right and click “+ Custom theme”. You can also start in “Settings → Appearance”.
2. Enter a name. The editor’s “Light” and “Dark” controls switch between the two variants of your draft. The monitor keeps its current display mode.
3. Click one of the 13 colors. Move the dot in the color field to adjust brightness and saturation. Use the slider below it to adjust hue. You can also enter a six-digit hex code such as `#236ACE`. In the color field, use the arrow keys to move the dot. Hold Shift for larger steps.
4. Check the preview. “Accent” controls the first chart series, among other elements. “Links” also changes the color of key figures and buttons. The contrast value applies to the pair of colors on display. The curved arrow restores the color you are editing.
5. “Save” applies both variants. “Cancel” or Escape discards the draft. Other tabs see only saved changes.

The pencil icon next to a custom theme opens it for editing, renaming or deletion. To copy it, select it and open “+ Custom theme”. Deleting the active theme switches the monitor to “Classic”. Clearing site data also deletes locally stored themes.

### Direct controls

- **Date range** · The four metric cards select today, yesterday, the current week or the current month. The chart’s upper-right controls offer 7, 30 and 90 days or “All time”. Open the calendar icon and select start and end dates in either order. To pick a single day, click once and choose “Apply”. The arrows let you switch months while selecting dates.
- **Hours** · Choose a bar in the daily chart or select “Last active hour”. The arrows next to the time jump to the previous or next hour with readings.
- **Breakdown** · From left to right, the icons represent projects, models, session types, devices (multi-device mode only) and the complete model history. The active option has a label. Use the arrow keys to move within the group.
- **Projects and chats** · Click a column heading to sort the table. Click again to reverse the order. Use “Choose columns” to show additional metrics. When assigning projects, tap a suggestion or type your own name.
- **Long lists** · When many sources or profiles are available, “Filter …” narrows the visible buttons. If only one result remains, press Enter to select it.
- **Planning** · Small bar charts under “Calendar” and “Budget & reserve” show how each strategy allocates your budget. The weekly plan preview uses your readings.

### Local agents

In local mode, select the agent name in the upper right to filter sources. Choose **Manage agents** or **Settings → Agents** (`#einstellungen/agenten`) to change what the collector records. Detection shows which local sources the collector found. You can enable a source before the collector detects it.

| Source | What the switch controls |
| --- | --- |
| Codex | Live, Topologies and MCP. Usage and limits always stay active. |
| Hermes | Live, Topologies, profiles and MCP. |
| Claude Code | Live and Topologies for local projects. |

For Codex, filter Live, Topologies and MCP by the locally detected model provider. Custom provider names stay private and appear as one group. This leaves usage and account limits unchanged.

For Hermes, you can limit the display to specific API providers. Only providers found in stored Hermes readings are available. The filter applies to readings and sessions. Tool calls use the last API reported for the session. No API keys are needed.

![Local agents and detected providers](../docs/integrations-en.png)

On **Live** and **Topologies**, select a source directly. Choose **All agents** to clear the filter. **MCP** has its own filter for Codex and Hermes.

### Live agents

Open **Live** just below **Overview** or tap the second item in the bottom bar on a phone. To bookmark the page, append `#live` to the dashboard address. The number beside **Live** counts active agents in the current selection.

The **Event log** appears alongside the timeline or below it on narrow screens. Tap **Event log** to move the list above the chart. Select an agent or event to filter the log to that session. Select **×** to clear the filter. **Pause live view** freezes the display while the collector keeps running. Choose **Resume live view** to see current activity again.

The view covers the past 30 minutes. It shows times, models, token counts and up to 24 tool events per session when reported. Chat text, arguments and outputs stay private. The [event log](../DATENQUELLEN.en.md#live-agents) may have gaps.

![Live page with a timeline and event log using sample data](../docs/agents-en.png)

The browser checks activity about every 5 seconds on **Live** and **Topologies** and every 15 seconds otherwise. A session stops counting as running after 20 seconds without a collector report or 120 seconds without a session event. Its completion remains unconfirmed. See [collector setup](../COLLECTOR-SETUP.en.md#live-agents) to enable Codex tool names, Hermes or Claude Code.

#### Agent topology

Open **Topologies** just below **Live** or tap **Graph** on mobile to see sessions and subagents grouped by source in local mode or by device in multi-device mode. Dashed lines lead to the last reported tool and, for Hermes, the most recently recorded API.

Select an agent or tool to highlight its path and see the readings. The **Running** filter keeps parent sessions visible for context. A subagent whose parent is outside the time window appears directly under its source or device. Identical session IDs from different devices stay separate. Use the plus and minus buttons to zoom and the percentage button to reset the view. Drag the background or swipe to pan. The graph starts at full width. Select **Event log** to show recent events or **Open in Live** to switch to the timeline. Moving directly between `#topologien` and `#live` preserves your session selection, filter and pause state.

![Topology with sample data](../docs/topology-en.png)

### Navigation and readings

On desktop, the header stays visible as you scroll. “Fetched” shows when the browser last retrieved data successfully. “As of” on a gauge shows when the reading was taken. In multi-device mode, the device filter is highlighted when you select a single device. On a phone, “Usage ↓” next to today’s date jumps to the charts.

Turn off motion in this browser under “Settings → Appearance → Animations”. The default “System” setting respects the operating system’s reduced motion preference. Numbers and labels appear immediately. Bars, rings and curves animate briefly as they come into view. When the dashboard refreshes, the overview charts stay in place and display the updated values.

The totals for models, Hermes and MCP below the weekly plan cover the entire recorded period and respect the device filter in multi-device mode. The MCP count also reflects whether you include disabled tools. Tap a total for details.

“Hermes” shows the recorded profiles. Open a row to see the provider, API host, models, tasks and token breakdown. For delegated tasks, select an individual subagent by its short local ID and use the link in the details to open its MCP calls.

“Reset all filters” clears the MCP search and shows all sources and agents again. It keeps your preference for disabled tools. Under “MCP usage”, filter by Codex, Hermes, individual profile or subagent. Choose a service to see its tools and who uses them. Search matches the service, tool and associated profile or project. “Hide disabled tools” changes the displayed MCP totals. The browser remembers this setting. Agent configurations stay unchanged.

Open “Settings → Network” to manage network access. On a phone, settings are under “More”. Other sections include “Sign-in”, “Appearance”, “Notices” and “Backup”. On the passkey address, the existing setup link takes you directly to the sign-in settings.

Under “Network”, the dot in the upper right indicates the active access policy. Changes to the selection below start as a draft. After you make a change, the monitor shows its effects and prompts you to confirm your password. “Discard” restores the active selection. Separate multiple IP addresses with commas or line breaks. See the [network access guide](../INSTALLATION.en.md#network-access-on-the-mac-mini).

“Models” ranks models over the entire recorded period. Sort by tokens, last use, active days or name. Click a row for details. Select a monthly bar to see its value or “All” for the total. “Chats only” hides automated activity.

On the overview, “Breakdown → Models” follows the selected date range. “Models · All time” combines all recorded months. This is the default view when model data is available. The browser remembers your last selection under “Breakdown”. In “Models · All time”, click a model name to open its details. Choose “More” or “Show all” to see the full list.

The overview starts on today’s calendar date in Berlin. Click one of the four token counts to change the date range. If the last active hour of the selected day has at least five readings, the chart shows that hour minute by minute. “Full day” returns to the hourly view. Click a bar with readings to see that hour in minutes.

Use Tab to focus the chart. The left and right arrow keys move between bars. Home and End jump to the first and last values. Enter opens an hour with readings. When no range is highlighted, Escape returns from minutes to the full day. The ring chart on the right breaks down the selected period by project, model, session type or, in multi-device mode, device.

The date filter applies to usage charts, rankings, projects, chats and the cost overview. The four metrics for today, yesterday, this week and this month remain visible alongside the current account balance. The comparison period covers the same number of calendar days immediately preceding the selection. “All time” has no comparison period.

To highlight a range in the token usage chart, drag across multiple bars or hold Shift and use the arrow keys. Below the bars, you’ll see the token total and, where possible, estimated API costs. An asterisk marks partial amounts. The breakdown on the right reflects the highlighted range. “Models · All time” temporarily switches to “Models”.

Click a ring segment or press Space on a legend entry to highlight its contribution to the bars. With a date range highlighted, you can also click the name. Click the segment again to remove the highlight. Escape or the × below the bars clears the entire selection. The selection applies only to these two charts.

- **Device filter (multi-device mode).** Choose the device name in the upper right. “All devices” is the default. The filter applies to projects, chats, tokens and estimated API costs. Comparisons over time use the same device selection. Quotas, the weekly plan and recorded invoices apply to the account. To compare devices directly, select “All devices” and choose “Devices” in the breakdown chart.
- **Quotas.** Reported limits appear next to the daily budget. On a Pro plan without a current five-hour window, the weekly curve shows measured usage over the last five hours. Below it you’ll see the actual measurement interval and, when available, the average rate. Dashed lines bridge gaps longer than 30 minutes. Click to open this interval in the weekly history. Each ring shows the remaining share of its own window. Usage, countdown, reset time and reading time appear beside it. Your device runs the clock. Sync provides new quota readings. A dash means the current value is unavailable. It implies neither 0% nor 100%.
- **Limits and resets.** Tap a ring to move that limit to the top. Active quotas appear first. The weekly limit also shows how many weekly points you used during the measured portion of the last five hours. Open “Past limits” to see the other windows. Use the chart controls to switch between one window and the entire history. For the weekly limit, “Last 5 hours” shows the change between the first and last readings in that part of the current weekly window. The separate five-hour limit has its own counter.
- **Global reset probability.** The narrow row above the weekly plan shows the likelihood of a special reset within 24 and 48 hours. Click to open “Global resets”. “History & services” shows reports and status for each service. In “News”, filter by “Special resets”. The data comes from [codex-reset.com](https://codex-reset.com/). Your personal reset time remains visible on the weekly ring.
- **Usage.** Choose input, output, cache, reasoning or costs in the chart. Tap a data point for details. Hours with the same Berlin time label are combined, including the repeated hour when daylight saving time ends. On narrow screens, switch between the two halves of the day in the heatmap.
- **Projects.** Open “Assignments” to rename, group or hide directories. Folders with the same name on different devices appear separately. To analyze them together, explicitly assign the same project name to the directories on both devices. Hidden directories remain accessible through “Assignments”. The short ID represents the combination of device and hashed path. The most recent session can help identify the directory if the session falls within the selected period.
- **Chats.** Search across all session types, filter by user chat or subagent, and use the sliders icon to choose visible columns. Open a row for details. Links lead to related sessions when readings are available in the selected period.
- **Costs.** The four token figures on the overview include estimates in euros. An asterisk marks partial amounts. The costs page opens on the current calendar month. The costs link at the bottom of the overview carries over your selected date range. Switch directly between this month and the previous month. In euros, the estimated model costs appear alongside a monthly reference amount of €100. This comparison creates no accounting entry.
- **Prices and calculation** shows standard prices per million tokens, links to model pages and the assumed exchange rate. Under “Custom entries”, manage prices for exact model names, exchange rates and invoices. Custom prices and rates apply from the specified date. The estimate covers recorded Codex readings and excludes Hermes, external tools and taxes. See the [API cost comparison](../ANALYSEN.en.md#api-cost-comparison) for details.
- **Notifications.** The bell opens internal notifications. Click an item to toggle its read status. You can disable individual types in settings. The bell and news feed share read status.
- **News.** “In focus” shows relevant items from the past 30 days. The counter includes only new unread items from the past seven days. “All” also includes older items, background coverage and prereleases. Search, topic filters and source filters cover the entire local archive. “Unread” applies to the current selection.
- **Read status.** A dot marks an unread item. Click the dot or check mark to toggle read status. The title opens the original source and marks the item as read. The bulk action applies to all matches for the current filter, including items that have yet to appear on screen. “Undo” restores the items most recently marked as read. “Your usage” opens local statistics for the model mentioned.
- **Devices (multi-device mode).** Each device shows its last contact, the number of projects and chats with readings, and today’s token count. “View projects” selects that device and the entire recorded period. “Sync details” lets you inspect imported data and revoke access for the device. Existing readings remain available. See the [collector setup guide](../COLLECTOR-SETUP.en.md) for pairing instructions.
- **Passkeys.** Create a passkey for the shared monitor account in settings. Immediately after signing in with a password, click once and confirm in your password manager. After five minutes, or if you signed in with a passkey, setup requires your password again. See the [installation guide](../INSTALLATION.en.md#passkeys-for-the-shared-account).
- **Settings.** Your browser saves your language, appearance and column selections. Other settings apply across the server. A JSON export includes saved assignments, costs and read status. A full restore requires a database backup.

Click “Codex Monitor” to return to the overview. While visible, the dashboard checks the server for new usage data about once a minute. The last sync time refers to the most recent upload from an active device. Quota readings and news may be older.

## PWA

The application includes a manifest, local icons and a service worker. Once you have trusted HTTPS access, use a supported browser’s install feature to add the dashboard to your home screen. On an iPhone, open Safari and choose “Share” and “Add to Home Screen”. The web app needs a connection to the monitor. The service worker stores no statistics and shows a notice when the connection is unavailable. Internal notifications require no browser permission. No push service is configured.

## Build

The following commands were tested in the `ui` directory with Node.js 22.23.1 and npm 10.9.8.

```sh
npm ci
npm run check
npm run build
```

The `dist/` directory now contains the static files for the Docker image. Node.js is unnecessary at runtime. The build bundles React, ECharts, Lucide and the styles generated by Tailwind locally. Use the Vite development server only for frontend development. The full application runs at the FastAPI server’s shared HTTPS address.

## Code overview

- `src/main.tsx` manages sign-in, navigation, date ranges and refreshes.
- `src/data.ts` defines API types and calculations for display and grouping.
- `src/charts.tsx` contains usage charts, quota displays and the heatmap.
- `src/browse.tsx` contains tables, detail views and project corrections.
- `src/admin.tsx` manages costs, devices and settings. `src/News.tsx` contains the news section.
- `src/style.css` contains layout and responsive styles.
- `src/Themes.tsx` controls previews, system mode and local storage. `src/ThemeEditor.tsx` and `src/themeColors.ts` manage drafts, color selection and contrast. `src/themes.css` defines interface and chart colors.

## Daily planning

The first number shows how much you can still use today or how far you have already exceeded your target. One point equals 1% of the weekly limit. The line in the bar marks the daily target. Hatching shows usage above plan. The two adjacent gauges show their latest valid quota readings. Daily targets are recommendations.

- **Weekly plan** shows the points still available each day and the cumulative weekly usage target at the end of each day. On reset day, the target applies until the displayed reset time. Select a day to schedule or remove a break. The change is saved immediately. “Undo” restores the previous plan while the latest change remains available in the view.
- Use the **clock on a day** to adjust the break duration in 15-minute steps. The preview immediately shows how today’s budget and the weekly allocation change. “Apply” saves the change for that date. “Cancel” or Escape discards the draft. For paused days and breaks with fixed times, the detailed planner opens directly on the selected date.
- **Breaks** opens the hourly planner. Select any of the next seven days in the top row. The line under each date shows the share of the day allocated to breaks. Click a date to edit it individually. Under “Applies to”, choose the specific date, that weekday or every day. Under “Duration”, set time away from Codex in 15-minute steps. A day with a 12-hour break counts half as much as a full usage day. “From / to” uses the actual overlap with the limit window. An overnight break from 22:00 to 06:00 covers 00:00–06:00 and 22:00–24:00 on the selected date.
- **Preview** shows the allocation before you save. You can edit several dates in one draft. A date-specific rule takes precedence over a weekday rule, which takes precedence over the daily default. “0 h” overrides a more general break for the selection. “Remove rule” restores the more general value. A disabled calendar day stays free until you choose “Enable day”. Breaks change the monitor’s recommendations. Codex remains available at all times.
- **Calendar** combines weekday rules with exceptions for individual dates. “Mon – Fri” and “Every day” change the rule. Outlined dates retain priority. “Clear exceptions” removes individual dates from the draft. Preview the effect before saving. “Cancel” discards the draft.
- **Calendar → Budget & reserve** previews the planned daily balances as bars. You can set aside up to 30% of the entire weekly limit. “Evenly” allocates the budget according to available time. “More at the start” and “More at the end” also take each day’s position in the weekly window into account. Both calendar views share one draft. Changes take effect when you save.
- **Simulate** shows how additional usage today would affect the remaining days. The slider and shortcuts change only the preview. “Stop for today” calculates the allocation assuming no further usage today. Close the simulation to return to your saved plan.
- **Plan history** shows measured usage and a dashed projection of the allocation through the reset. Tap the curve for readings and daily targets. It appears automatically during a simulation.
- **Date filters** affect historical analysis only. The daily plan uses Berlin time and the latest weekly limit reading.

## Gauges and app icon

The gauges and app icon come from a local Blender scene. The application loads the appropriate scale for light or dark mode. The browser draws the colored arc and numbers from actual readings. Blender is unnecessary for normal use. To regenerate the assets with Blender 5.3, run the following command from the project directory.

    blender --background --factory-startup --threads 4 --python-exit-code 1 --python design/dial.py

The overview is in `src/Overview.tsx`, the planning view in `src/Planner.tsx` and the allocation logic in `src/plan.ts`. Layout rules in `src/minimal.css`, `src/flow.css`, `src/studio.css` and `src/layout.css` supplement the general styles.

`src/motion.ts` contains the motion preference and the visibility check. When changing the Blender scale, keep the SVG geometry of the gauges aligned with the inner radius.
