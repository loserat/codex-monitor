[Deutsch](SECURITY.md) · English

# Security and privacy

## Report a security issue

Please report vulnerabilities [privately through GitHub](https://github.com/loserat/codex-monitor/security/advisories/new). Include the affected version, prerequisites, impact, and the smallest example you can provide using fictional data. If private reporting is unavailable, open an issue asking only for a confidential contact. Keep technical details of the vulnerability out of the public issue.

Development focuses on the current state of `main`. There is no guaranteed maintenance period for earlier versions.

## What to keep private

| Location | Contents |
| --- | --- |
| `.env`, `.local/` | Passwords, local addresses, the certificate authority, and private keys |
| `~/.codex-monitor/` | Device credential, sync queue, and network access rules |
| Docker volumes, `backups/`, exported settings | Measurements, mappings, costs, passkey registrations, and possibly chat titles |
| `collector.zip`, generated passkey launcher | Installation-specific address and public certificate |
| Terminal output, screenshots, browser traces | Potentially session cookies, project and device names, statistics, and input values |

Share only minimal examples with fictional data in bug reports. Never publish complete session files or the output of `docker compose config`. Sharing short chat titles and collecting Hermes and MCP data are optional. Before enabling these features, review which names and metadata you want to store on the server.

## Running the monitor

- Run the monitor only on a private network you control. The monitor has a shared login. Anyone using it can see data from all paired devices.
- Verify the destination address and certificate before signing in or pairing a device. If container port forwarding masks source addresses, also restrict access before forwarding traffic to the container.
- Protect the Docker host, local configuration files, and backups. The setup script reads the local `.env` file as shell configuration. Use only values you supply and trust.
- Revoke lost devices and passkeys in the dashboard. If credentials are exposed, replace the affected credentials and review active sessions. The [operations guide](INSTALLATION.en.md#updating-and-stopping-the-server) explains how to change the password.
- After restoring a backup, review previously authorized devices and passkeys. A [backup](BACKUP-RESTORE.en.md) may contain registrations you have since revoked.
