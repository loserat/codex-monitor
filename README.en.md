[Deutsch](README.md) · English

<p align="center">
  <img src="ui/public/icon-192.png" width="72" height="72" alt="">
</p>

<h1 align="center">Codex Monitor</h1>

<p align="center">
  <strong>How much Codex can I still use today?</strong><br>
  A self-hosted dashboard for tracking limits, planning your week and reviewing usage across your devices.
</p>

<p align="center">
  <a href="INSTALLATION.en.md">Installation</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="ui/README.en.md">User guide</a> ·
  <a href="DATENQUELLEN.en.md">Data sources</a> ·
  <a href="CONTRIBUTING.en.md">Contributing</a> ·
  <a href="LICENSE">MIT license</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/demo-dark-en.png">
  <img src="docs/demo-light-en.png" alt="Codex Monitor showing a daily budget, two reset times, a weekly plan, hourly token usage and a breakdown by project">
</picture>

<p align="center"><sub>This screenshot shows the real interface with fictional sample data.</sub></p>

**Switch languages.** German is the default. Choose **Deutsch** or **English** on the sign-in page or under **Settings → Appearance → Language**. In German, go to **Einstellungen → Darstellung → Sprache**. Each browser saves the choice separately for each address (protocol, host and port). The time zone remains `Europe/Berlin` and your selected currency stays the same. Third-party news and data appear in their original language.

## Turn your weekly limit into a daily budget

Finishing at noon today and taking the weekend off? Mark your days off, enter your breaks and preview the new allocation before saving. The monitor shows how many percentage points of your weekly limit you can use on each active day until the next reset. Your plan leaves Codex itself unrestricted.

| Area | What you see |
| --- | --- |
| **Limits** | Five-hour and weekly windows with reading times, remaining quotas and separate reset times, when reported by Codex. |
| **Planning** | Weekday schedules, individual exceptions, breaks, a reserve and a simulation for extra usage. |
| **Usage** | Hourly usage, projects, chats, subagents and model history across the full recorded period. |
| **Costs** | Estimated API cost of the recorded tokens, with adjustable prices and exchange rates. You can enter actual invoices separately. |
| **Live** | The page just below Overview shows active agents, a timeline and an event log for the past 30 minutes. Codex is enabled by default. Hermes and Claude Code are [optional](COLLECTOR-SETUP.en.md#live-agents). |
| **Topologies** | Explore the agent graph at `#topologien`. Select a node and choose **Open in Live** to follow the same session. |
| **Hermes and MCP** | Optional reports on profiles, API providers, models and tool calls. You can hide disabled tools. |
| **Appearance** | Six presets and custom themes with live previews, light mode and dark mode. Your browser remembers your choice. |

**One computer or several?** On a new installation, the `--local` quick start tracks only the computer running the server. For multiple computers, [install the server on your LAN without `--local`](INSTALLATION.en.md#multiple-computers). A collector on each computer supplies readings. The weekly limit applies once per account.

## One command to get started

You need **Python 3.11 or later**. The server also requires **Docker running with Compose and BuildKit**. This installation method requires no separate installation of Git, Node.js or OpenSSL. The command runs the latest [installer](install.py) from the public `main` branch. Review the script before running it if you want to check the code. Run it from your own user account without `sudo`.

**macOS or Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --local
```

**Windows PowerShell** with the Python launcher and Docker Desktop in Linux container mode

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | py -3 -I - --local
```

Once the server starts, open [https://127.0.0.1:8098](https://127.0.0.1:8098). Setup prints the paths to the private `.env` file containing `DASHBOARD_PASSWORD` and the local certificate. See [first access](INSTALLATION.en.md#first-access).

The local collector syncs usage and project metadata automatically. Choose Codex, Hermes and Claude Code under [**Settings → Agents**](ui/README.en.md#local-agents). Local mode disables device pairing. By default, only this computer can access the dashboard. Updates preserve your existing mode. [Switch an existing installation to local mode](INSTALLATION.en.md#switch-to-local-mode)

### Update

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --update
```

On Windows, replace `--local` with `--update` in the PowerShell command above. Before switching versions, setup backs up the existing database and verifies that the backup can be restored. It also updates a collector paired with `--local`. For previous manual installations, see [migrating an existing installation](INSTALLATION.en.md#existing-installation).

### Connect another computer

In multi-device mode, open **Devices → Connect a computer**. Select the operating system, copy the command and run it on the additional computer. Enter the one-time code only when the terminal prompts you. Python is all you need on that computer. See [setting up and updating the collector](COLLECTOR-SETUP.en.md).

## Screenshots

Select any image to open it at full size. All screenshots show the actual interface with fictional data.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/limits-en.png"><img src="docs/limits-en.png" alt="Weekly and five-hour quotas with separate usage charts and recent resets"></a><br>
      <strong>Limits and resets</strong><br>
      Compare the remaining quota and reset time for each window.
    </td>
    <td width="50%" valign="top">
      <a href="docs/planning-en.png"><img src="docs/planning-en.png" alt="Tuesday with twelve hours off and a preview of the daily budget"></a><br>
      <strong>Time off</strong><br>
      Preview how a break changes your daily budget before saving.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/agents-en.png"><img src="docs/agents-en.png" alt="Timeline for Codex, Hermes and Claude Code alongside the tool log"></a><br>
      <strong>Live</strong><br>
      Select an event in the log to follow its session.
    </td>
    <td width="50%" valign="top">
      <a href="docs/topology-en.png"><img src="docs/topology-en.png" alt="Graph linking a Codex session to two subagents and their most recent tools"></a><br>
      <strong>Topologies</strong><br>
      Trace an agent’s connections to subagents, tools and API providers.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/models-en.png"><img src="docs/models-en.png" alt="Three models ranked by token count and monthly usage since June 2025"></a><br>
      <strong>Models</strong><br>
      See which models used the most tokens across your recorded history.
    </td>
    <td width="50%" valign="top">
      <a href="docs/costs-en.png"><img src="docs/costs-en.png" alt="Estimated API cost of €70.84 compared with a sample €100 subscription"></a><br>
      <strong>Costs</strong><br>
      Compare estimated API costs with a monthly subscription.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/theme-en.png"><img src="docs/theme-en.png" alt="Dark overview with purple charts and the colour editor open"></a><br>
      <strong>Custom themes</strong><br>
      Adjust colours and preview the changes on the overview as you go.
    </td>
    <td width="50%" valign="top">
      <a href="docs/integrations-en.png"><img src="docs/integrations-en.png" alt="Settings with switches for Codex, Hermes, Claude Code and their providers"></a><br>
      <strong>Agents and providers</strong><br>
      Choose which local agents and detected providers appear in the monitor.
    </td>
  </tr>
</table>

**On mobile**, tap the second icon in the bottom bar to open **Live**. Tap **Event log** to move the list above the chart. Under **Graph**, select a node and tap **Open in Live** to follow the same session.

## Understanding the numbers

- **Missing a five-hour reading?** The monitor never derives quota from token counts. When only weekly readings are available, it can show usage during the last five hours of the weekly window. The label identifies which figure you’re seeing.
- **How much does usage cost?** The API estimate depends on the models recorded, their prices and the coverage of the available data. The subscription comparison uses a configured example amount. See [how costs are calculated](ANALYSEN.en.md#api-cost-comparison).
- **What stays local?** The collector opens Codex files in read-only mode. It sends selected metadata such as short project names and counters to your server. Chat titles are off by default. The upload format excludes prompts, responses and tool output.

## Operation and privacy

The monitor is designed for a private network with a shared sign-in. Keep the service off the public internet. The server retrieves public news, status updates and forecasts from [Codex Reset](https://codex-reset.com/). These requests contain no personal usage data. Optionally, the collector can query current limits through the signed-in Codex app server. See [data flow and limitations](DATENQUELLEN.en.md).

| Task | Guide |
| --- | --- |
| Customize the dashboard and plan your budget | [User guide](ui/README.en.md) · [Calculations](ANALYSEN.en.md) |
| Pair devices and enable Hermes and MCP | [Collector setup](COLLECTOR-SETUP.en.md) |
| Back up, restore and migrate | [Backups](BACKUP-RESTORE.en.md) · [Server migration](SERVERUMZUG.en.md) |
| Understand and test the code | [Architecture](ARCHITEKTUR.en.md) · [Tests](TESTBERICHT.en.md) · [Contributing](CONTRIBUTING.en.md) |
| Follow changes | [Changelog](CHANGELOG.en.md) · [Roadmap](ROADMAP.en.md) · [Comparison](VERGLEICH.en.md) |
| Report a security issue | [Security guidance](SECURITY.en.md) |

Codex Monitor is an independent community project with no official affiliation with OpenAI. The project code is available under the [MIT license](LICENSE).
