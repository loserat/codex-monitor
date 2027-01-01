[Deutsch](COLLECTOR-SETUP.md) · English

# Set up the collector

Choose **English** or **Deutsch** under **Settings → Appearance → Language**. If the dashboard is in German, go to **Einstellungen → Darstellung → Sprache → English**. This setting does not change the command-line interface. In the macOS double-click installer, type `ja` to confirm that the certificate matches, regardless of the dashboard language.

## Quick start from GitHub

**Local mode.** A new installation with `--local` sets up the collector exclusively on the computer running the server. Skip the pairing instructions, including ZIP setup. The collector detects the binding through `~/.codex-monitor/local.enabled`. Codex starts enabled for Live, Topologies and MCP. At binding time, `agents.enabled` in the same folder enables Hermes and `claude.enabled` enables Claude Code if present. After that, manage sources under **Settings → Agents**. [Switch an existing installation to local mode](INSTALLATION.en.md#switch-to-local-mode)

**Multi-device mode.** You can pair additional computers when you install without `--local` or use an older installation that has no binding.

On each additional computer, you need Python 3.11 or later and `curl`. Use the same Codex account on all computers. Only the server needs Docker.

1. On the server, open the dashboard using a verified connection and go to **Devices → Connect a computer**. Check that the other computer can reach the displayed address. An address starting with `127.` works only on the server itself.
2. Select **Mac / Linux** or **Windows** and copy the command for the target computer. It includes the server address and the public CA certificate's SHA-256 fingerprint. Transfer it over a trusted channel. Only use pairing commands from your own server.
3. Run the command in Terminal or PowerShell on the other computer. The installer downloads the collector from GitHub and checks the CA certificate against the supplied fingerprint. The subsequent HTTPS check must also succeed.
4. When the terminal asks for a code, generate a one-time code on the server and type it into the terminal. The code is valid for ten minutes and stays hidden as you type. The first sync starts immediately afterward. Check the last contact time under **Devices**.

The collector uses the local computer name by default. To choose another name, append an option such as `--name "Workstation"`. The command includes `--auto` for recurring sync. Omit it if you only want the initial import. The device credentials, CA file and local queue are stored under `~/.codex-monitor`. Chat titles and live limit requests are off by default.

| Platform | Automatic sync under your user account |
| --- | --- |
| macOS | LaunchAgent `local.codex-monitor.collector` in `watch` mode |
| Linux | systemd user timer `codex-monitor-collector.timer` at 90-second intervals |
| Windows | Scheduled task `Codex Monitor Collector` every two minutes using `pythonw.exe` |

If permissions are insufficient or systemd is unavailable, the first import may succeed even if automatic sync could not be configured. To sync manually, run `python3 -I ~/.codex-monitor/main.py sync` or, on Windows, `py -3 -I "$HOME\.codex-monitor\main.py" sync`. To keep syncing while the terminal is open, use `watch` instead of `sync`.

### Live agents

`watch` checks session activity about every 5 seconds. Usage sync runs separately every 90 seconds, or every 300 seconds with `--live`. **Live** (`#live`) and **Topologies** (`#topologien`) work without the additional limit query.

- **macOS.** New installations and quick-start collector upgrades use a LaunchAgent running `watch`. For older ZIP or manual installations, [stop the agent](#stop-or-update-automatic-sync), replace the installed `main.py` with a verified new copy and [recreate the LaunchAgent](#configure-automatic-sync-manually). Your pairing stays intact.
- **Linux and Windows.** Scheduled `sync` sends one snapshot per run. For ongoing updates, run `python3 -I ~/.codex-monitor/main.py activity` alongside the timer. In PowerShell, run `py -3 -I "$HOME\.codex-monitor\main.py" activity`. Alternatively, disable the timer and use `watch` for both activity and usage.

Local mode uses [agent settings](ui/README.en.md#local-agents). In multi-device mode, Codex is enabled by default. Add `--agents` for Codex tool events and Hermes, or `--claude` for local Claude Code projects and their tool events. A separate tool event requires a call ID and timestamp. You can combine both flags after `sync`, `watch` or `activity`. For the LaunchAgent, use empty files named `agents.enabled` and/or `claude.enabled` next to `device.json` instead of passing these flags. Remove the corresponding file to turn an option off. See [data sources and limitations](DATENQUELLEN.en.md#live-agents).

### Update the collector

If you paired a computer with the GitHub command on the Devices page, the following update keeps the existing pairing and queue. For a computer paired during server setup with `--local`, the server update also updates the collector.

**macOS or Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --collector --update
```

**Windows PowerShell**

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | py -3 -I - --collector --update
```

For earlier manual or ZIP installations, continue using the original update procedure. Pause sync, replace the installed `main.py` with a verified copy of `collector/main.py` from this project, retain the device configuration and resume sync.

### Disable automatic sync

On Linux, run `systemctl --user disable --now codex-monitor-collector.timer`. On Windows, disable the **Codex Monitor Collector** task in Task Scheduler. On macOS, follow the [LaunchAgent instructions](#stop-or-update-automatic-sync). To block future access as well, revoke the device in the dashboard.

## Alternative setup with the macOS package

This example uses a Mac mini as the server and a MacBook Pro as a data source. Set up the collector once on the MacBook while the Mac mini is reachable. Use the same Codex account on both Macs and only one collector per computer. You can also [pair the MacBook manually](#manual-setup) in Terminal.

## Double-click setup

1. On the **Mac mini**, open your trusted dashboard and go to **Devices**. Download the collector package and transfer the original ZIP to the MacBook using AirDrop. Alternatively, download it directly to the MacBook over the same verified HTTPS connection.
2. On the **MacBook**, extract the entire ZIP. If Safari has already extracted it, open the folder. Double-click **MacBook einrichten.command**. Keep all the files together in the same folder. A Terminal window opens.
3. Compare the displayed **server address and full SHA-256 fingerprint** of the CA certificate with the values under **Devices** on the Mac mini. Stop if either differs. If both match, type `ja` and press Return. Press Return again to accept **MacBook Pro** or enter a unique device name.
4. In the dashboard, choose **Generate setup code**. Type the eight digits into Terminal and press Return. The digits stay hidden as you type. The code is valid for one pairing within ten minutes. Generating another code invalidates the previous one.
5. Wait for confirmation that the initial import completed and automatic sync is active. Refresh **Devices** and check the new contact time. Select **All devices** in the device filter. Open **Projects** to see projects from both computers. Choose the full date range to include older sessions. Under **Assignments**, give directories on both computers the same name if they belong to the same project.

Only open files received through a trusted channel. The package is unsigned. If macOS blocks it, verify the source and ZIP checksum directly on the Mac mini. Keep macOS security protections enabled. The collector requires no administrator privileges and leaves your keychain and Codex settings unchanged.

**Requirements.** The macOS package requires Python 3.9 or later with SSL and SQLite JSON support. Use a maintained Python version where possible. Compressed archives also require Python 3.14 with `compression.zstd` or the `zstd` executable. If neither is available, the collector skips those archives for now and continues processing newer uncompressed data. It installs no packages.

**What gets installed.** The files and device credentials are stored in the private directory `~/.codex-monitor`. The user agent `~/Library/LaunchAgents/local.codex-monitor.collector.plist` starts in `watch` mode at login. It reads local metadata with chat titles and additional limit requests disabled. Transfers pause while the computer sleeps. The collector catches up after it wakes. Copied sessions with matching event IDs count only once and are attributed to the first device to report them.

**If setup stops.** Check **Devices** first. You can reopen the installer after an interruption. It reuses any saved device credentials. If the service is already running, setup exits without pairing again. If the server accepted the code but the MacBook could not save the credentials, revoke the unused device entry in the dashboard before retrying. Never copy device credentials from the Mac mini. If you used Migration Assistant, verify that each computer has separate credentials before starting the collector.

## Verify the package and certificate

Run the following command in the project directory on the Mac mini to build the package manually. It uses `BIND_IP` and `PORT` to determine the address collectors should connect to and prints both the ZIP checksum and CA fingerprint. A normal deployment with `scripts/deploy.sh` rebuilds the package and makes it available in the container. Running the package builder alone replaces only the local ZIP file.

```sh
python3 scripts/build_collector.py
```

To check an **existing** package, run the following commands in the project directory on the Mac mini. Before opening the ZIP on the MacBook, run `shasum -a 256 ~/Downloads/collector.zip` there and compare the two ZIP checksums.

```sh
shasum -a 256 collector.zip
openssl x509 -in .local/ca.crt -noout -fingerprint -sha256
```

The package contains only `MacBook einrichten.command`, `setup_mac.py`, `main.py`, `server.txt`, the public certificate `ca.crt` and this guide in German and English. Keep `.env`, all private keys and device configurations on their respective computers.

## Manual setup

Skip this section if you completed automatic setup. The commands below assume that the verified ZIP is in your Downloads folder and this computer has yet to be paired.

```sh
mkdir -p -m 700 ~/.codex-monitor
cd ~/.codex-monitor
unzip -n ~/Downloads/collector.zip main.py ca.crt server.txt
cat server.txt
openssl x509 -in ca.crt -noout -fingerprint -sha256
```

Compare the address and fingerprint with the values on the Mac mini. Stop if either differs. Generate a new code under **Devices** and enter it only when prompted.

```sh
python3 main.py pair --url "$(cat server.txt)" --ca ca.crt --name "MacBook Pro"
python3 main.py sync
```

The `events` and `limits` counts printed in Terminal reflect acknowledged transfers. When several devices import data concurrently, the server may discard duplicates.

### Configure automatic sync manually

To test the collector in the foreground, run `python3 main.py watch`. Press Ctrl+C to stop it. The LaunchAgent keeps `watch` running in the background for the signed-in macOS user. Use a stable Python path and install the collector outside the Downloads and Documents folders.

```sh
cd ~/.codex-monitor
python3 main.py launchagent
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/local.codex-monitor.collector.plist"
launchctl print "gui/$(id -u)/local.codex-monitor.collector"
```

The `launchagent` command writes the plist and prints the bootstrap command for review. Run the bootstrap command only once. Errors are logged in `~/.codex-monitor/collector.log`.

## Stop or update automatic sync

To disable the agent and keep its existing configuration outside the startup directory, run the following commands.

```sh
launchctl bootout "gui/$(id -u)/local.codex-monitor.collector"
mv ~/Library/LaunchAgents/local.codex-monitor.collector.plist ~/.codex-monitor/agent-disabled.plist
```

After a Python upgrade or a change to the collector options, disable the agent, install the updated `main.py` in its existing location and recreate the agent. Keep `device.json` and `queue.sqlite` private. On Linux, you can run `watch` under your user account or schedule `sync` with a user timer. The manual steps above were developed on macOS.

## Options and troubleshooting

- **Local data.** The collector reads from `CODEX_HOME` or, by default, `~/.codex`. It never writes to that directory. To use a different collector state directory, put `--state /absolute/path` before the subcommand. Use the same directory for all subsequent commands.
- **Chat titles.** Titles stay local by default. Use `sync --titles`, `watch --titles` or `launchagent --titles` to share short titles from the index for new records. Check your titles for sensitive information first. The filters catch only some common secret formats. Omitting the flag also removes pending titles from the queue. Previously acknowledged records stay unchanged.
- **Current limits.** The optional `sync --live` flag queries the signed-in Codex app server. The `codex` executable must be on your path. This can cause Codex to contact its account service. It does not start a model request or redeem reset credits. With `watch --live` or `launchagent --live`, the usage sync interval is five minutes. Log processing continues if the live query is unsupported. Setup does not require a live account test.
- **Offline sync.** Unacknowledged metadata stays in the local SQLite queue. The collector retries on the next run. If an acknowledgement is interrupted, the same event may be sent again with its original ID.
- **HTTP 401.** During pairing, the code may have expired. After pairing, check for invalid or revoked device credentials. Revoke lost devices in the dashboard. To pair again, stop the agent, back up the existing state privately and use a fresh state directory. Never copy device credentials between computers.
- **TLS errors.** Check for a changed hostname, expired certificate or different private CA. Verify the address and fingerprint. If you moved the server and kept the same CA, stop the collector and change only the `url` field in the local `device.json`. After restoring an older backup, first check for unacknowledged data. Stop the agent and move the local `queue.sqlite` to a private backup directory to reimport available logs.

## Optional agent and MCP statistics

In multi-device mode, use `sync --agents`, `watch --agents` or the `agents.enabled` file to include Hermes and MCP statistics in regular usage sync. The `activity` command updates only the live view.

This feature reads existing Codex call records and usage counters from the main Hermes profile and its local subprofiles. The collector sends profile, model, service and tool names, counters, timestamps, pseudonymous session references and explicit disablement flags. Only recognized API hostnames appear in the dashboard. The transfer schema excludes usernames, passwords, headers, keys, URLs with parameters, arguments, outputs, task text and message content.

Detecting disabled tools requires the Python standard library module `tomllib` for Codex and PyYAML available to the collector's Python interpreter for Hermes. If the configuration cannot be read, the tool remains visible. The collector opens databases in read-only mode. It neither starts agents nor executes the tools it records.
