Deutsch · [English](SERVERUMZUG.en.md)

# Vom Mac mini zu Linux

**Nur für den Mehrgerätebetrieb.** Eine lokale Bindung bleibt im Datenbankexport erhalten und verhindert eine erneute Kopplung auf dem Zielserver. Diese Anleitung überträgt die Bindung nicht auf einen anderen Collector. Kopiere keine Gerätezugänge.

Diese Anleitung setzt eine manuelle Installation aus einem Git-Checkout voraus. Ersetze `DATEI.dump` durch den ausgegebenen Dateinamen der Sicherung.

1. Einen frischen Host mit privater IP, Docker und Compose vorbereiten. Architekturabhängige Images lokal bauen. Voraussetzungen und Netzprüfung siehe [Installation](INSTALLATION.md). Auf dem neuen Host keinen früheren Compose-Bestand mit dem Namen codex-monitor verwenden.
2. Auf dem Mac alle Collector-Läufe abschließen, für das Umzugsfenster pausieren und keine Einstellungen mehr bearbeiten. `sh scripts/export.sh` und `sh scripts/verify.sh backups/DATEI.dump` ausführen. Ereigniszahl und Tokens notieren. Quellcode mit `git archive --format=tar.gz -o backups/source.tar.gz HEAD` exportieren. Archiv und Dump vertraulich übertragen, Prüfsummen vergleichen. Den bisherigen Server als Rückfallmöglichkeit behalten.
3. Quellcode entpacken und im Projektordner `sh scripts/setup.sh SERVER_IP LAN_CIDR 8098` mit der neuen privaten Adresse ausführen. Die macOS-Weiterleitung und deren Gateway nicht übernehmen. Neue zufällige Zugänge und eine neue private CA werden angelegt. Zunächst den Netzwerkzugriff auf den Administrator beschränken.
4. Vor dem Webstart `sh scripts/restore.sh backups/DATEI.dump` ausführen. Dann `sh scripts/deploy.sh`, `docker compose ps` und `python3 scripts/admin.py status`. Mit der Quelle vergleichen. SQL-Zeilen enthalten auch Sitzungen ohne Messung. Das Statusskript zählt nur Messungen.
5. Alte Geräte im Dashboard widerrufen, neue CA prüfen, auf jedem Gerät das neue Collector-Paket einrichten. Vorherigen Zustand sicher aufbewahren und für die frische Kopplung einen leeren Zustandsordner verwenden. Die alten Gerätezugänge werden nicht mehr benötigt. Den alten LaunchAgent vor einem erneuten Einrichten gemäß Collector-Anleitung deaktivieren und seine plist verschieben. Vollimport und die nächsten automatischen Übertragungen prüfen.
6. Erst nach bestandener Kontrolle die vorgesehene LAN-Freigabe aktivieren und die alte Bereitstellung stoppen. Bei einem Fehler die neue Instanz stoppen, alte Collector-Konfiguration wiederherstellen und zum alten Dienst zurückkehren. Änderungen nach dem Stichtag vorher separat sichern.

Der konservative Weg mit neuer CA vermeidet die Übertragung des alten privaten Schlüssels. Teste den Ablauf vorab in einer getrennten Umgebung.

Für vorhandene Passkeys muss der bisherige Name aus PASSKEY_HOST mit einem vertrauenswürdigen Zertifikat auf den neuen Server zeigen. Ein Bonjour-Name des alten Macs zieht nicht automatisch mit um. Bei einem neuen Hostnamen das Dashboard-Passwort verwenden und dort einen neuen Passkey registrieren.
