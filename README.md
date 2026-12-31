<p align="center">
  <img src="ui/public/icon-192.png" width="72" height="72" alt="">
</p>

<h1 align="center">Codex Monitor</h1>

<p align="center">
  <strong>Wie viel Codex kann ich heute noch nutzen?</strong><br>
  Ein selbst gehostetes Dashboard für Limits, Wochenplanung und Verbrauch auf deinen Geräten.
</p>

<p align="center">
  <a href="INSTALLATION.md">Installation</a> ·
  <a href="ui/README.md">Bedienung</a> ·
  <a href="DATENQUELLEN.md">Datenquellen</a> ·
  <a href="CONTRIBUTING.md">Mitmachen</a> ·
  <a href="LICENSE">MIT-Lizenz</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/demo-dark.png">
  <img src="docs/demo-light.png" alt="Codex Monitor mit Tagesbudget, zwei Reset-Zeiten, Wochenplan, stündlichem Tokenverbrauch und Projektanteilen">
</picture>

<p align="center"><sub>Die Abbildung zeigt die echte Oberfläche mit frei erfundenen Beispieldaten.</sub></p>

## Vom Wochenlimit zum Tagesbudget

Du arbeitest heute nur bis mittags und willst am Wochenende pausieren? Markiere die freien Tage, trage deine Auszeiten ein und prüfe die neue Verteilung vor dem Speichern. Der Monitor zeigt dir, wie viele Prozentpunkte deines Wochenlimits bis zum nächsten Reset für jeden Nutzungstag übrig bleiben. Die Planung schränkt Codex selbst nicht ein.

| Bereich | Was du siehst |
| --- | --- |
| **Limits** | 5-Stunden- und Wochenfenster mit Messzeit, Restwert und getrennten Reset-Zeiten, soweit Codex sie meldet. |
| **Planung** | Wochentage, einzelne Ausnahmen, Pausen, Reserve und eine Simulation für zusätzlichen Verbrauch. |
| **Verbrauch** | Stundenverlauf, Projekte, Chats, Subagenten und Modellhistorie über den gesamten erfassten Zeitraum. |
| **Kosten** | Geschätzter API-Gegenwert der erfassten Tokens mit anpassbaren Preisen und Wechselkursen. Eine tatsächliche Rechnung lässt sich separat eintragen. |
| **Hermes und MCP** | Optionale Auswertung von Profilen, API-Anbietern, Modellen und Werkzeugaufrufen. Deaktivierte Werkzeuge lassen sich ausblenden. |
| **Darstellung** | Sechs Vorlagen und eigene Themes mit Live-Vorschau, Hell- und Dunkelmodus. Die Auswahl bleibt im Browser. |

**Ein Konto, mehrere Rechner.** Auf jedem Computer liest ein kleiner Python-Collector die lokalen Protokolle. Ein zentraler Server führt die Messungen zusammen. Der Gerätefilter grenzt Projekte und Verbrauch ein. Das Wochenlimit gilt weiterhin einmal pro Konto.

## Einstieg

Du brauchst Docker mit Compose, Python 3.11+, Node.js 22.12+ mit npm und OpenSSL 3. Das Dashboard ist deutschsprachig und verwendet die Zeitzone `Europe/Berlin`.

```sh
git clone https://github.com/loserat/codex-monitor.git
cd codex-monitor
```

1. **Server vorbereiten.** Folge der [Installation für Linux oder macOS](INSTALLATION.md). Das Setup erzeugt eigene Passwörter und TLS-Schlüssel. Auf einem Mac mit maskierten Docker-Quelladressen richtest du vor dem Start das lokale Relay ein.
2. **Dashboard öffnen.** Prüfe zuerst Zertifikat und Erreichbarkeit. Melde dich mit dem generierten Passwort an. Für [Passkeys](INSTALLATION.md#passkey-für-den-gemeinsamen-zugang) brauchst du einen dauerhaft erreichbaren DNS-Namen.
3. **Erste Daten einlesen.** Kopple unter „Geräte“ einen [Collector](COLLECTOR-SETUP.md) und starte die Synchronisierung. Bis zur ersten Messung können Werte fehlen.

## Was die Zahlen bedeuten

- **Kein 5-Stunden-Wert?** Der Monitor berechnet aus Tokens kein Kontingent. Wenn nur Wochenmessungen vorliegen, kann er den Verbrauch im letzten Fünfstundenausschnitt des Wochenfensters zeigen. Die Beschriftung macht den Unterschied sichtbar.
- **Was kostet die Nutzung?** Die API-Schätzung hängt von erfassten Modellen, Preisangaben und Abdeckung ab. Der Abo-Vergleich ist ein konfigurierter Beispielwert. [Berechnung nachlesen](ANALYSEN.md#api-vergleich)
- **Was bleibt lokal?** Der Collector liest Codex-Dateien schreibgeschützt. Er übermittelt ausgewählte Metadaten wie Projektkurznamen und Zähler an deinen Server. Chattitel sind standardmäßig aus. Prompts, Antworten und Tool-Ausgaben gehören nicht zum Übertragungsschema.

## Betrieb und Datenschutz

Der Monitor ist für ein privates Netz und einen gemeinsamen Zugang ausgelegt. Veröffentliche den Dienst nicht im Internet. Der Server ruft öffentliche News, Statusmeldungen und Prognosen von [Codex Reset](https://codex-reset.com/) ab. Diese Abrufe enthalten keine persönlichen Verbrauchswerte. Optional kann der Collector über den angemeldeten Codex-App-Server aktuelle Limits anfragen. [Datenfluss und Grenzen](DATENQUELLEN.md)

| Aufgabe | Anleitung |
| --- | --- |
| Dashboard anpassen und Budget planen | [Bedienung](ui/README.md) · [Berechnungen](ANALYSEN.md) |
| Geräte koppeln, Hermes und MCP aktivieren | [Collector einrichten](COLLECTOR-SETUP.md) |
| Sichern, wiederherstellen und umziehen | [Backups](BACKUP-RESTORE.md) · [Serverumzug](SERVERUMZUG.md) |
| Code verstehen und testen | [Architektur](ARCHITEKTUR.md) · [Tests](TESTBERICHT.md) · [Beiträge](CONTRIBUTING.md) |
| Änderungen verfolgen | [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Vergleich](VERGLEICH.md) |
| Sicherheitsproblem melden | [Sicherheitshinweise](SECURITY.md) |

Unabhängiges Community-Projekt. Keine offizielle Anwendung von OpenAI. Der Projektcode steht unter der [MIT-Lizenz](LICENSE).
