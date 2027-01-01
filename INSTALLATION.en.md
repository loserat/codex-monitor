[Deutsch](INSTALLATION.md) · English

# Installation and operation

Choose **English** or **Deutsch** under **Settings → Appearance → Language**. If the dashboard is in German, go to **Einstellungen → Darstellung → Sprache → English**. This changes the dashboard language only. Terminal commands and messages from the installer and collector stay the same.

## Quick installation

The [quick-start commands in the README](README.en.md#one-command-to-get-started) require Python 3.11 or later and `curl`. The server also requires a local Docker daemon with Compose, BuildKit and Linux containers. The installer uses the latest version of the `main` branch. Run it only if you trust this repository. It leaves the system keychain unchanged.

1. Start Docker. Run `docker compose version` and `docker info` to check that you can reach your **local** Docker daemon. Use the same user account you normally use for Codex. The default port is 8098. If it is in use, specify a free port such as `--port 8448` on the first installation.
2. Choose a mode before installing. On a new installation, the README command with `--local` binds the server exclusively to this computer’s collector and enables automatic sync. Without `--local` it installs only the server and allows you to pair multiple collectors later.
3. The installer downloads the GitHub archive, builds the dashboard in Docker, generates passwords and a local certificate authority (CA), then checks the HTTPS endpoint after startup. Allow time for Docker images and packages to download on the first run.
4. Open the HTTPS address printed by the installer. Your dashboard password is in the `DASHBOARD_PASSWORD` field of `.codex-monitor/server/.env` in your home directory. Open this file in a private editor and never share it. Compare the displayed SHA-256 fingerprint with the certificate in `.codex-monitor/server/.local/ca.crt`. See [First access](#first-access) before signing in.
5. In local mode, check detection under **Settings → Agents**. In multi-device mode, check the last contact time under **Devices** after pairing. Some parts of the overview will stay empty until the collector reports usage. Date ranges and daily planning use the `Europe/Berlin` time zone.

### Multiple computers

By default, the server listens only on `127.0.0.1`. To allow connections from other computers, specify the server's **static private IPv4 address and network prefix** when you first install it on macOS or Linux. Replace the example address and prefix before running the command.

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --lan 192.168.1.50/24
```

This lets computers on the specified private network reach the sign-in page. Use it only on a trusted network. On macOS, the installer also configures a relay under your user account. Its internal port, 18098, must be free. On Linux, the server must be able to see the original client IP addresses.

If you add `--local`, other computers can view the dashboard but cannot submit readings. For passkeys, add a hostname such as `--hostname monitor.local` on the first installation if your network already resolves it. On Windows, the quick installer supports a server accessible from the same computer and a collector that connects to an existing LAN server.

Without `--local`, use **Devices → Connect a computer** to pair the [collector](COLLECTOR-SETUP.en.md) on each computer you want to track, including the server itself. You only need a browser to view the dashboard. Running the installer again on a local-only installation does not automatically enable LAN access.

### Switch to local mode

Updates keep older installations in multi-device mode even if the original quick start included `--local`. On macOS or Linux, update the server and collector and verify your backup. The server must be running and its own computer’s collector must already be paired with it. Use the account with active credentials in `~/.codex-monitor/device.json`.

For a manual installation, run `python3 scripts/local_only.py` in the project directory containing `.env` and `compose.yaml`. For a quick installation, use the active release in the installation directory (default path shown).

```sh
cd "$HOME/.codex-monitor/server"
python3 ".local/releases/$(cat .local/.installed)/scripts/local_only.py"
```

If any other devices exist, including revoked devices, the command stops without deleting anything. Successful binding invalidates outstanding pairing codes. The collector detects local mode through `~/.codex-monitor/local.enabled`. The database stores the binding. Sign-in and network access stay unchanged.

> **Warning — permanent data loss.** Only if you intend to remove the other devices and their data, append `--purge` to the Python command above. This permanently deletes all other devices, their readings, reports and device-specific assignments, and pairing codes from the active database. Account-wide limits, passkeys, existing backups and original files on other computers remain intact.

### Updates and routine operation

Run the quick-start command again with `--update` in place of the installation options. The installer compares the GitHub commit ID with the last successful installation. If the version matches and the server is reachable, it leaves the server running.

For a new version, the installer builds the images and verifies a database dump in an isolated PostgreSQL container. If verification fails, the update stops before the new web application goes live. After switching versions, the installer checks HTTPS. There is no automatic database rollback.

| Path relative to `~/.codex-monitor/server/` | Contents |
| --- | --- |
| `.env` and `.local/` | Private configuration, CA and TLS keys |
| `.local/releases/<Commit-ID>/` | Source and build files for that release |
| `.local/.installed` | Last successfully verified version |
| `backups/` | Verified dumps created before upgrades, separate from automatic backups |

Keep encrypted copies of your configuration and verified backups on a separate drive. Old local releases and pre-upgrade dumps remain on disk until you remove them. Personal browser themes are stored outside the database.

The server certificate is valid for 180 days. Use `--renew` in place of `--update` to renew it and retain the existing CA. The installer never prints the password in the terminal.

On macOS or Linux, use the following commands to run Compose against the currently installed release. On Windows, the corresponding directory is `$HOME\.codex-monitor\server`.

```sh
cd "$HOME/.codex-monitor/server"
docker compose -p codex-monitor --env-file .env -f ".local/releases/$(cat .local/.installed)/compose.yaml" ps
```

Replace `ps` with `stop` or `start` for routine stops and starts. Keep the data volumes. If installation stops after the initial configuration, rerun the command without the port and network arguments. Before removing a stale `.install-lock`, make sure no installer is still running.

### Existing installation

If you installed the monitor manually with the Compose project name `codex-monitor`, go to the original project directory containing `.env`, `.local/` and `compose.yaml`. Check that the correct Docker context is active and the original volumes are present. Run the following command there to switch to the installer and for subsequent updates.

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --update --existing .
```

The installer leaves your working copy intact and places the new release under `.local/releases/`. The configuration stays in your project directory. For the Compose commands above, use that directory in place of `~/.codex-monitor/server`. Check compatibility before using an older copy of `scripts/deploy.sh` from your working tree again. Continue to update manually installed collectors using their original procedure.

---

## Manual installation from source

```sh
git clone https://github.com/loserat/codex-monitor.git
cd codex-monitor
```

You need Docker Engine with a recent Compose v2 or v5, Node 22.12 or later with npm, Python 3.11 or later, OpenSSL 3 and a static private IPv4 address. The initial build requires access to public package repositories. Check existing containers with `docker ps -a`, networks with `docker network ls` and ports in use, for example with `lsof -nP -iTCP:8098` on macOS. Use a free port and the intended private subnet. The Compose project name is `codex-monitor`.

```sh
sh scripts/setup.sh SERVER_IP LAN_CIDR 8098
```

Replace `SERVER_IP` and `LAN_CIDR` with your own values. The script creates `.env` and the TLS files. It uses these arguments only on the first run. For later changes, edit `.env` directly. Only use values you trust because `setup.sh` reads this file as shell configuration.

**Do not copy `.env.example` to `.env` during setup.** The example documents the variables and has empty password fields. Setup generates random credentials only when `.env` is absent. If you plan to use passkeys, see [Passkeys for the shared account](#passkeys-for-the-shared-account) after running setup for the first time.

### Configure the network

**Linux with original client IP addresses.** Bind directly to the configured address. Leave the `GATEWAY` exception unset. Also restrict access to the intended subnet at the upstream firewall. If port forwarding masks client addresses, apply the filter before forwarding. Keep the service off the public internet.

**macOS with OrbStack.** If the server cannot see the original client addresses, set up the additional TCP relay. On a new Mac, first run `docker compose up -d --wait db`. Get the internal gateway address with `docker network inspect codex-monitor_default --format '{{(index .IPAM.Config 0).Gateway}}'`. Add the following entries to `.env`, replacing `ermittelte_Gateway_IP` with that address. Port 18098 must be free.

```dotenv
PUBLISH_IP=127.0.0.1
PUBLISH_PORT=18098
GATEWAY=ermittelte_Gateway_IP
```

Run `python3 scripts/mac-relay.py` once. The agent reads the server address, base port, internal destination and home network from the local `.env`. The script adds `RELAY_DIR` so the dashboard and the relay can exchange network rules. On first startup, computers on the configured home network can reach the sign-in page. You can restrict access and change the active port in the dashboard.

If you recreate the Docker network, check the gateway again and update `.env` if it changed. Docker volumes survive a normal stop. LAN access is unavailable while OrbStack is stopped or the user is signed out of macOS.

### Start the server on either platform

Run these commands from the project directory. Deployment builds the dashboard, packages the collector with your server address and public CA certificate, and starts the containers. Replace `SERVER_IP` and adjust the port if necessary.

```sh
sh scripts/deploy.sh
docker compose ps
curl --cacert .local/ca.crt https://SERVER_IP:8098/health
python3 scripts/admin.py status
```

### First access

Open the same HTTPS address without `/health`. Compare the SHA-256 fingerprint of the public CA certificate with the output on the server. Transfer only the public certificate, `.local/ca.crt`, over a trusted channel. A private CA can sign other certificates, so trust it only on the intended devices. Keep the private keys on the server. The collector checks its own copy of the CA certificate.

```sh
openssl x509 -in .local/ca.crt -noout -fingerprint -sha256
```

Verify the HTTPS connection before entering your password. For a manual installation, `sh scripts/password.command` prints the password in plain text. Use a private terminal with recording disabled. The output of `scripts/admin.py status` also contains personal usage statistics.

### Connect a data source

This step applies to unbound servers. To [switch to local mode](#switch-to-local-mode), pair only the server computer before activating the binding.

Follow the [collector setup guide](COLLECTOR-SETUP.en.md) to pair a device manually. On the server, you can also run `python3 scripts/admin.py pair` to pair the current computer under the signed-in user account. Then run `python3 collector/main.py sync`.

## Passkeys for the shared account

1. Choose a stable DNS name that resolves to the monitor. In your local `.env`, set `PASSKEY_HOST` to that name in lowercase, without the protocol or port. Run `sh scripts/setup.sh` again to add the name to the certificate. For a new installation, configure the network and complete the startup steps above.
2. Verify the HTTPS connection to that hostname from every device. The IP address still works for password sign-in and the collector. Your browser maintains a separate session for each address.
3. Open the DNS hostname and sign in with the dashboard password. Go to **Settings → Sign-in**, choose **Set up passkey** and confirm in your password manager. On your next visit, choose **Sign in with passkey**.
4. To revoke a passkey, select **Remove** in Settings and confirm with the dashboard password. This ends sessions opened with that passkey.

On macOS, you can generate a local helper after deployment to check certificate trust. It contains the public server certificate and the local address. Keep it with the files for this installation. The check verifies the hostname, certificate and server connectivity.

```sh
python3 scripts/build_passkey_setup.py ../Codex-Monitor-Passkey.command
../Codex-Monitor-Passkey.command --check
```

If any check fails, do not enter credentials. Running the file without `--check` lets you confirm a trust exception for that specific HTTPS hostname in your user keychain. You can remove the exception in Keychain Access.

## Renew the certificate

The server certificate is valid for 180 days. Check the expiration date with `openssl x509 -in .local/server.crt -noout -enddate`. For an existing manual installation, keep the current CA and host configuration when renewing.

```sh
sh scripts/setup.sh
sh scripts/deploy.sh --backend
docker compose restart web
```

Check the health endpoint and the HTTPS connection again. Regenerate the macOS helper if you use it. If you granted trust to a specific certificate, confirm the new one.

## Network access on the Mac mini

Go to **Settings → Network** to choose who can reach the sign-in page. Once you have configured the local hostname and verified its certificate, you can use either a passkey or the password at that hostname. Use the password when connecting by IP address. **Check connection** queries the server through the address open in this browser. To test access from a MacBook, open the intended address on the MacBook itself.

| Option | Allowed connections |
| --- | --- |
| Server only | The Mac mini itself. The relay rejects other devices before the TLS handshake. |
| Selected devices | The Mac mini and up to 32 individual IPv4 addresses on the configured home network. Assign fixed addresses so another device cannot inherit an allowed address. |
| Home network | The configured private subnet. |

These rules also apply to collectors. Confirm the dashboard password to save changes. The relay accepts ports from 1024 through 65535, checks that the new port is free and cancels the change on conflict. The internal Docker port is reserved. After a port change, open the new address on the other devices, update bookmarks and adjust the server port in each collector configuration where necessary. The password, DNS name and certificate stay the same.

### Recover access from the server

The Mac mini itself can always use the original address defined by `BIND_IP` and `PORT`. Open it there to correct the access rules. A blocked device cannot restore its own access. If the saved rule is invalid at startup or the alternate port is already in use, the relay limits access to the server itself on the base port.

To upgrade an existing macOS relay, run `python3 scripts/mac-relay.py --update` in the project directory and update the web container with `docker compose up -d --build --no-deps --wait web`. The existing plist and private subnet stay in place. If either of the two Python relay files changes later, update the user agent again. On Linux without this agent, the network page is read-only. The local bind address and firewall rules control access.

## Updating and stopping the server

1. In the project directory, run `sh scripts/export.sh`, then `sh scripts/verify.sh backups/DATEI.dump`. Replace `DATEI.dump` with the exported filename.
2. Install the reviewed source release and keep your local `.env` and `.local`. Run `sh scripts/deploy.sh` to install the UI dependencies from the lockfile and build the package and containers. Versioned SQL migrations run at startup. If the dashboard is already built, use `sh scripts/deploy.sh --backend`.
3. Check `docker compose ps`, `python3 scripts/admin.py status` and the dashboard in your browser. On paired Macs, verify the new collector file and replace the old `main.py`. Keep `device.json` and `queue.sqlite`.
4. Use `docker compose stop` to stop the service and `docker compose start` to start it. To revert to an incompatible older release, restore the earlier backup into an empty environment.

To change the dashboard password, replace `DASHBOARD_PASSWORD` in `.env` with at least 16 random characters. Run `docker compose up -d web`, then end open sessions and invalidate pairing codes with `docker compose exec -T db psql -U monitor -c 'TRUNCATE sessions, pairing'`. The initialized database has its own password. Editing `DB_PASSWORD` in `.env` alone cannot change it.

Stop the LAN agent with `launchctl bootout "gui/$(id -u)/local.codex-monitor.relay"`. To disable it permanently, move its plist out of `~/Library/LaunchAgents`. The [collector setup guide](COLLECTOR-SETUP.en.md#stop-or-update-automatic-sync) covers the equivalent procedure for the collector.
