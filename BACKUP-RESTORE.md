Deutsch · [English](BACKUP-RESTORE.en.md)

# Sichern und prüfen

Automatische Dumps liegen im Docker-Volume codex-monitor_archives. Der Backup-Container prüft alle zehn Sekunden, ob seit dem letzten erfolgreichen Dump mindestens 24 Stunden vergangen sind oder eine Anforderung vorliegt. RETENTION in .env gibt die Aufbewahrung in Tagen an, voreingestellt sind 30. Gelöscht werden bei erfolgreichen Sicherungen nur ältere monitor-*.dump im Archivvolume mit mehr als dieser Anzahl voller Tage. Die per Export erzeugten Kopien im Projektordner bleiben erhalten.

## Manuell

Die Skriptbefehle in dieser Anleitung setzen eine [manuelle Installation aus dem Quellcode](INSTALLATION.md#manuelle-installation-aus-dem-quellcode) voraus. Führe sie im Projektordner aus. Beim Schnellstart findest du die geprüften Sicherungen vor Versionswechseln unter [Updates und Betrieb](INSTALLATION.md#updates-und-betrieb).

- **Einstellungen → Datensicherung → Jetzt sichern** wartet auf eine Bestätigung. Der Zeitstempel zeigt die letzte erfolgreiche Sicherung. Bei einem Timeout den Stand erneut prüfen.
- `sh scripts/export.sh` löst eine Sicherung aus und kopiert den neuesten Dump aus dem Volume nach backups. Die angezeigte Datei ist die Grundlage für die folgenden Befehle.
- `sh scripts/verify.sh backups/DATEI.dump` importiert in eine eigene temporäre PostgreSQL-Instanz ohne Netzwerk und ohne Produktionsvolume. Tabellen und Summen werden abgefragt. Am Ende wird der Testcontainer mit seinem flüchtigen Speicher entfernt.
- **Einstellungen → Datensicherung → Einstellungen exportieren** oder `(umask 077; python3 scripts/admin.py settings > backups/settings.json)` exportiert die Servereinstellungen separat. Ein vollständiges Backup beinhaltet sie bereits.

Die Sicherung enthält Nutzungsmetadaten, optional freigegebene Titel, Geräte-Digests und Kosten. Verwahre die Datei geschützt. Automatische Sicherungen auf derselben Maschine schützen nicht vor Geräteverlust. Kopiere regelmäßig eine geprüfte Sicherung auf ein zweites verschlüsseltes Medium. Für die Konfiguration zusätzlich .env und .local getrennt verschlüsselt sichern. Private Schlüssel gehören nie ins Collector-Paket.

## Wiederherstellen

Die Datenbank enthält auch die Bindung an den lokalen Collector. Eine Sicherung aus der Zeit vor der Umstellung kann den Mehrgerätebetrieb und entfernte Gerätedaten zurückbringen. Prüfe vor dem nächsten Abgleich, ob der wiederhergestellte Modus zum Collector passt. Die Datei `~/.codex-monitor/local.enabled` liegt außerhalb der Datenbank.

Auf einem eigenen, leeren Zielhost den Quellcode vorbereiten und .env sowie TLS erstellen, siehe [Serverumzug](SERVERUMZUG.md). Vor dem ersten App-Start im Projektordner ausführen.

    sh scripts/verify.sh backups/DATEI.dump
    sh scripts/restore.sh backups/DATEI.dump
    sh scripts/deploy.sh

Nur eigene vertrauenswürdige Dumps verwenden. Das Skript bricht ab, sobald das öffentliche Schema Tabellen enthält. Bei Fehlern ein neues leeres Ziel verwenden. Die Wiederherstellung läuft in einer Transaktion und entfernt anschließend alte Browser-Sitzungen und Kopplungscodes. Gerätezugänge aus dem Sicherungszeitpunkt bleiben gültig. Später widerrufene Geräte vor der LAN-Freigabe erneut sperren.

Der Collector merkt sich bereits bestätigte Ereignisse. Nach einem Restore eines älteren Stands kann für die Nachlieferung eine erneute Kopplung mit separatem --state und vollständigem Einlesen erforderlich sein. Den alten Puffer bei ausstehenden Daten aufbewahren. Gleiche Ereignis-IDs werden auf dem Server nicht erneut gezählt.

Ab Migration 002 enthalten Datenbanksicherungen auch die öffentliche Passkey-Registrierung und das gemeinsame Kontokennzeichen. Der private Passkey bleibt im Passwortmanager. Bei der Wiederherstellung den bisherigen DNS-Namen und das vertrauenswürdige HTTPS-Setup beibehalten. Nach einem Restore eines älteren Backups können später entfernte Registrierungen wieder enthalten sein. Vor Freigabe die Passkeys prüfen und bei Bedarf widerrufen. Neue Passkeys lassen sich mit dem Dashboard-Passwort einrichten.

## Lokale Freigabe

Die Netzwerkauswahl des Mac mini liegt getrennt von Datenbank und Einstellungen-Export im Benutzerordner unter `~/.codex-monitor/network/active.json`. Für eine betriebliche Sicherung auf demselben Host die Datei geschützt aufbewahren. Die Dateien `request.json` und `status.json` sind flüchtig. Auf einem neuen Server die Freigabe im Zielnetz neu einrichten und die zulässigen Geräte prüfen.
