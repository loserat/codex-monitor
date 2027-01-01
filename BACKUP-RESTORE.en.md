[Deutsch](BACKUP-RESTORE.md) · English

# Back up and verify your data

Automatic database dumps are stored in the Docker volume `codex-monitor_archives`. Every ten seconds, the backup container checks whether a backup has been requested or at least 24 hours have passed since the last successful dump.

Set `RETENTION` in `.env` to the number of days to keep backups. The default is 30. After a successful backup, the container deletes only `monitor-*.dump` files in the archive volume that are older than the configured number of full days. Exported copies in the project directory stay in place.

## Manual backups

The scripts in this guide assume a [manual installation from source](INSTALLATION.en.md#manual-installation-from-source). Run them in the project directory. If you used the quick installer, see [Updates and routine operation](INSTALLATION.en.md#updates-and-routine-operation) for the location of verified pre-upgrade backups.

- Go to **Settings → Backup → Back up now** and wait for confirmation. The timestamp shows the last successful backup. If the request times out, check the timestamp again.
- Run `sh scripts/export.sh` to request a backup and copy the latest dump from the volume to `backups/`. The command prints the path to the exported file. Use that path in place of `backups/DATEI.dump` below.
- Run `sh scripts/verify.sh backups/DATEI.dump` to restore the dump into an isolated, temporary PostgreSQL instance with no network connection or access to the production volume. The script queries the tables and checks totals. It then removes the test container and its temporary storage.
- To export server settings separately, choose **Settings → Backup → Export settings** or run `(umask 077; python3 scripts/admin.py settings > backups/settings.json)`. A full database backup already includes these settings.

**Protect your backups.** A database dump contains usage metadata, any chat titles you chose to share, device credential hashes and cost data. Automatic backups on the same machine cannot protect against loss of the device. Regularly copy a verified backup to a second, encrypted storage device. Keep separate encrypted backups of `.env` and `.local` for the server configuration. Never include private keys in the collector package.

## Restore a backup

The database also stores the local collector binding. A backup from before the switch can restore multi-device mode and previously removed device data. Check that the restored mode matches the collector before the next sync. The file `~/.codex-monitor/local.enabled` lives outside the database.

Prepare the source code, `.env` and TLS files on a separate, empty destination host. See [Moving the server](SERVERUMZUG.en.md). Before starting the web application for the first time, run these commands from the project directory.

```sh
sh scripts/verify.sh backups/DATEI.dump
sh scripts/restore.sh backups/DATEI.dump
sh scripts/deploy.sh
```

Use only trusted dumps from your own system. The restore script stops if the database's `public` schema already contains tables. If the restore fails, use a fresh, empty destination. The script restores the database in a single transaction and then clears old browser sessions and pairing codes.

**Review access before enabling LAN connections.** Device credentials that were valid at the time of the backup remain valid after the restore. Revoke any devices you blocked after that backup was made.

The collector remembers which events the server has acknowledged. If you restore an older backup, you may need to pair again using a separate `--state` directory and rescan all available logs to recover the missing events. Keep the old queue if it still contains pending data. The server counts each event ID only once.

Starting with migration 002, database backups include public passkey registrations and the shared account identifier. The private passkey stays in the password manager. Preserve the existing DNS name and trusted HTTPS setup when restoring. An older backup may bring back passkey registrations you removed later. Review them and revoke any that should no longer have access before opening the service to other devices. You can register new passkeys using the dashboard password.

## Local network access rules

The Mac mini stores its network access policy in `~/.codex-monitor/network/active.json` under the user's home directory. This file is separate from both the database and the exported settings. Keep a protected copy for recovery on the same host. The `request.json` and `status.json` files are temporary. When moving to another server, configure access for the destination network and review which devices are allowed.
