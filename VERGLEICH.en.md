[Deutsch](VERGLEICH.md) · English

# Six approaches that informed Codex Monitor

This comparison draws on publicly documented features and workflows. Codex Monitor implements its own version of these ideas. You can use it without installing any of the other applications.

| Reference | Feature | How Codex Monitor uses the idea |
| --- | --- | --- |
| [CodexBar](https://github.com/steipete/CodexBar/blob/main/docs/ui.md) | Usage pace, time remaining, and reset time for each window. | The weekly gauge shows the reported quota remaining and the reset time. On Pro accounts without an active short window, a small chart next to the gauge shows how weekly usage changed over the last five hours. A reported five-hour limit takes priority. |
| [Codex Quota Calendar](https://github.com/hooosberg/CodexQuotaCalendar) | Daily planning and an estimate of when the quota might run out. | The overview shows how far you are from your daily target. It estimates time remaining only when enough recent readings indicate that you may run out before the reset. |
| [Codex Radar](https://github.com/WineChord/codex-radar/blob/main/README.en.md) | Configurable pacing rules and a reserve. | In **Calendar → Budget & reserve**, you can set aside 0–30% and try three allocation patterns. The bars preview the effects before you save. |
| [Budget Codex](https://github.com/Webn-Benjamin/codex-budget-widget) | Working days, unused budget, and a preview of tomorrow. | The monitor distributes the remaining quota according to the hours available before the reset. The preview shows the next active day even after several days off. If the start-of-day reading is missing, the recommendation remains provisional. |
| [TokenBar](https://github.com/wuruoye/TokenBar) | Separate device IDs and a shared activity view over HTTPS. | Select one Mac or all devices in the page header. Quotas and the weekly plan still apply to the entire account. |
| [Codex Monitor by Zejzz](https://github.com/Zejzz/codex-monitor#multiple-devices) | A local collector on each device sends data to one central receiver. | The Mac mini remains the shared server. Pairing with a one-time code creates the MacBook’s credential. The ZIP file contains no device credentials. |

## Everyday tasks

- **Compare both Macs.** Select **All devices** at the top, then **Distribution → Devices** in the pie chart. Use the date filter to compare activity over a period such as the current week.
- **See every project on one Mac.** Open **Devices** and select **View projects** for that computer. The list includes older projects from the same device.
- **Track one project across both Macs.** Go to **All devices → Projects → Mapping** and assign the same project name to both folders. The local paths can differ.
- **Set aside time today.** Enter a duration or fixed hours under **Breaks**. The calendar redistributes the remaining weekly budget around all scheduled breaks.

See [Collector setup](COLLECTOR-SETUP.en.md) and [Calculation rules](ANALYSEN.en.md) for details.
