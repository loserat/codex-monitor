[Deutsch](SERVERUMZUG.md) · English

# Move from a Mac mini to Linux

**Multi-device mode only.** A database export preserves a local binding, which blocks pairing on the destination server. This procedure does not transfer the binding to a different collector. Do not copy device credentials.

This guide assumes a manual installation from a Git checkout. Rehearse the move in an isolated environment first. This procedure creates a new certificate authority (CA) on the destination so you can leave the old CA's private key on the Mac mini.

1. **Prepare the Linux host.** Use a fresh machine with a private IP address, Docker and Compose. Build images locally for the target architecture. See [Installation](INSTALLATION.en.md) for requirements and network checks. Make sure the new host has no existing Compose project or volumes named for `codex-monitor`.
2. **Pause changes and export the source and database.** Let all collector runs finish, pause sync for the migration and stop editing settings. On the Mac, run `sh scripts/export.sh` followed by `sh scripts/verify.sh backups/DATEI.dump`. Replace `DATEI.dump` with the exported filename throughout this guide. Record the event count and total tokens. Export the source with `git archive --format=tar.gz -o backups/source.tar.gz HEAD`. Transfer the archive and dump over a secure channel and compare checksums at both ends. Keep the original server available for recovery.
3. **Configure the new server.** Extract the source archive. In the project directory, run `sh scripts/setup.sh SERVER_IP LAN_CIDR 8098` with the new private address and subnet. Leave the macOS relay and its gateway settings behind. Setup generates fresh random credentials and a new private CA. Initially, restrict network access to the administrator.
4. **Restore and compare.** Place the dump in `backups/`. Before starting the web application, run `sh scripts/restore.sh backups/DATEI.dump`. Then run `sh scripts/deploy.sh`, `docker compose ps` and `python3 scripts/admin.py status`. Compare the results with the source. The SQL row count includes sessions without usage measurements. The status script counts only measurements.
5. **Reconnect each device.** Revoke the old device credentials in the dashboard and verify the new CA. Before reinstalling a collector, disable the old LaunchAgent and move its plist as described in the [collector guide](COLLECTOR-SETUP.en.md#stop-or-update-automatic-sync). Store the previous state securely. Install the new collector package on each device and pair it using an empty state directory. The old device credentials are no longer needed on the new server. Check that the full import and subsequent scheduled syncs succeed.
6. **Switch over after verification.** Enable the intended LAN access only after all checks pass, then stop the old deployment. If something goes wrong, first preserve any changes made since the migration cutoff. Stop the new instance, restore the previous collector configuration and reconnect to the old service.

## Keep existing passkeys working

The hostname in `PASSKEY_HOST` must resolve to the new server, which needs a trusted certificate for that name. A Bonjour name from the old Mac does not move automatically. If you change the hostname, sign in with the dashboard password and register a new passkey.
