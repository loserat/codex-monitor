[Deutsch](VERGLEICH.md) · English

# Projects that informed Codex Monitor

These tables compare publicly documented features. Codex Monitor runs independently and requires none of the other applications.

## Available in Codex Monitor today

| Project | Idea from the reference | How Codex Monitor uses it |
| --- | --- | --- |
| [CodexBar](https://github.com/steipete/CodexBar/blob/main/docs/ui.md) | Show usage pace and reset time separately for each window. | The weekly gauge shows the remaining quota and reset time. On Pro accounts without an active five-hour limit, a small chart beside it shows the change in weekly usage over the last five hours. A reported five-hour limit takes priority. |
| [Codex Quota Calendar](https://github.com/hooosberg/CodexQuotaCalendar) | Combine a daily target with an estimate of time remaining. | The overview shows how far you are from your daily target. A time estimate appears only when enough recent readings indicate you may run out before the reset. |
| [Codex Radar](https://github.com/WineChord/codex-radar/blob/main/README.en.md) | Plan a usage pace and set aside a reserve. | In **Calendar → Budget & reserve**, you can set aside 0–30% and try three allocation patterns. The bars preview the effects before you save. |
| [Budget Codex](https://github.com/Webn-Benjamin/codex-budget-widget) | Allocate the remaining budget according to working days and the exact reset time. | The available hours before the reset determine each day’s weight. The preview shows the next active day even after several days off. If the start-of-day reading is missing, the recommendation remains provisional. |
| [TokenBar](https://github.com/wuruoye/TokenBar) | Compare devices with distinct IDs in a shared activity view. | Select one Mac or all devices in the page header. Quotas and the weekly plan still apply to the entire account. |
| [Codex Monitor by Zejzz](https://github.com/Zejzz/codex-monitor#multiple-devices) | A local collector on each device sends data to one central receiver. | The Mac mini remains the shared server. Pairing with a one-time code creates the MacBook’s credential. The ZIP file contains no device credentials. |

## Agents and quotas

| Project | Publicly documented feature | Status in Codex Monitor |
| --- | --- | --- |
| [Agent Monitor by donvito](https://github.com/donvito/agent-monitor) | Select a run and explore its parent agents and subagents in a tree. | **Live** and **Topologies** show the past 30 minutes as a timeline and a graph. Select an agent or event to filter the log to its session. |
| [Codex Monitor by Zejzz](https://github.com/Zejzz/codex-monitor) | Running chats appear first. Past subagents remain accessible in the history. | The server keeps only the latest snapshot per device in memory. A session stops counting as running after 20 seconds without a collector report or 120 seconds without an event. |
| [UsageBar](https://github.com/vineellabs/usagebar) | Codex and Claude appear side by side. An optional [ping](https://github.com/vineellabs/usagebar#what-ping-does) starts a model turn. | Codex is enabled by default. Optional [Claude Code](COLLECTOR-SETUP.en.md#live-agents) activity comes from local project logs without model requests. It has no effect on costs or quotas. Grok appears only when Hermes reports it through xAI. |
| [ai-usage-bar](https://github.com/Balanced02/ai-usage-bar) | A marker compares usage with elapsed time. A warning appears when the quota is likely to run out before the reset. | The tick on each ring marks the fraction of time remaining at the last reading. The coloured arc shows the quota left. “Limits and resets” compares usage to elapsed time. The weekly plan still accounts for breaks and the reserve. |

## Everyday tasks

The device comparisons below require [multi-device mode](INSTALLATION.en.md#multiple-computers). In local mode, select [agents and Hermes providers](ui/README.en.md#local-agents) on the computer running the server.

- **Compare both Macs.** Select **All devices** at the top, then **Breakdown → Devices** in the pie chart. Use the date filter to compare activity over a period such as the current week.
- **See every project on one Mac.** Open **Devices** and select **View projects** for that computer. The list includes older projects from the same device.
- **Track one project across both Macs.** Go to **All devices → Projects → Assignments** and assign the same project name to both folders. The local paths can differ.
- **Set aside time today.** Enter a duration or fixed hours under **Breaks**. The calendar redistributes the remaining weekly budget around all scheduled breaks.

See [Collector setup](COLLECTOR-SETUP.en.md) and [Calculation rules](ANALYSEN.en.md) for details.
