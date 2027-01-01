Deutsch · [English](SECURITY.en.md)

# Sicherheit und Datenschutz

## Ein Problem melden

Bitte melde Schwachstellen [privat über GitHub](https://github.com/loserat/codex-monitor/security/advisories/new). Beschreibe betroffene Version, Voraussetzungen, Auswirkung und eine möglichst kleine Reproduktion mit erfundenen Daten. Falls der private Meldeweg fehlt, bitte in einem Issue lediglich um einen vertraulichen Kontakt. Veröffentliche dort keine technischen Details der Schwachstelle.

Die Entwicklung konzentriert sich auf den aktuellen Stand von `main`. Es gibt keine zugesagten Wartungsfristen für frühere Versionen.

## Was privat bleiben muss

| Ort | Inhalt |
| --- | --- |
| `.env`, `.local/` | Passwörter, lokale Adressen, CA und private Schlüssel |
| `~/.codex-monitor/` | Gerätezugang, Warteschlange und Netzwerkregeln |
| Docker-Volumes, `backups/`, Einstellungsexporte | Messungen, Zuordnungen, Kosten, Passkey-Registrierungen und ggf. Titel |
| `collector.zip`, erzeugte Passkey-Startdatei | Installationsspezifische Adresse und öffentliches Zertifikat |
| Terminalausgaben, Screenshots, Browser-Traces | Mögliche Sitzungscookies, Projekt- und Gerätenamen, Statistiken und Eingabewerte |

Teile für Fehlerberichte nur minimale, nachgestellte Beispiele. Veröffentliche weder komplette Sitzungsdateien noch die Ausgabe von `docker compose config`. Die Einstellung zum Übertragen kurzer Chattitel und die Erfassung von Hermes- und MCP-Daten sind optional. Prüfe vorab, welche Namen und Metadaten du auf dem Server speichern möchtest.

## Betrieb

- Nur innerhalb eines kontrollierten privaten Netzes betreiben. Der Monitor hat einen gemeinsamen Zugang. Wer ihn nutzt, kann die Daten aller gekoppelten Geräte sehen.
- Prüfe die Zieladresse und das Zertifikat vor dem Anmelden oder Koppeln. Beschränke den Netzwerkzugriff auch vor der Container-Weiterleitung, falls diese Quelladressen maskiert.
- Schütze den Docker-Host, die lokalen Konfigurationsdateien und Backups. Das Setup liest die lokale `.env` als Shell-Konfiguration. Verwende nur eigene vertrauenswürdige Werte.
- Widerrufe verlorene Geräte und Passkeys im Dashboard. Bei offengelegten Zugangsdaten den betroffenen Zugang ersetzen und Sitzungen prüfen. Hinweise zum Passwortwechsel stehen in der [Betriebsanleitung](INSTALLATION.md#aktualisieren-und-anhalten).
- Prüfe nach der Wiederherstellung ältere Gerätefreigaben und Passkeys erneut. Ein [Backup](BACKUP-RESTORE.md) kann inzwischen widerrufene Registrierungen enthalten.
