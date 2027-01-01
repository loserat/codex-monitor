Deutsch · [English](README.en.md)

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

**Sprache wechseln.** Wähle auf der Anmeldeseite oder unter **Einstellungen → Darstellung → Sprache** zwischen **Deutsch** und **English**. Auf Englisch heißt der Pfad **Settings → Appearance → Language**. Deutsch ist voreingestellt. Jeder Browser speichert die Auswahl getrennt für jede Adresse (Protokoll, Hostname und Port). Die Zeitzone bleibt `Europe/Berlin`, die gewählte Währung bleibt erhalten. Externe Nachrichten und Daten erscheinen in der Originalsprache.

## Vom Wochenlimit zum Tagesbudget

Du arbeitest heute nur bis mittags und willst am Wochenende pausieren? Markiere die freien Tage, trage deine Auszeiten ein und prüfe die neue Verteilung vor dem Speichern. Der Monitor zeigt dir, wie viele Prozentpunkte deines Wochenlimits bis zum nächsten Reset für jeden Nutzungstag übrig bleiben. Die Planung schränkt Codex selbst nicht ein.

| Bereich | Was du siehst |
| --- | --- |
| **Limits** | 5-Stunden- und Wochenfenster mit Messzeit, Restwert und getrennten Reset-Zeiten, soweit Codex sie meldet. |
| **Planung** | Wochentage, einzelne Ausnahmen, Pausen, Reserve und eine Simulation für zusätzlichen Verbrauch. |
| **Verbrauch** | Stundenverlauf, Projekte, Chats, Subagenten und Modellhistorie über den gesamten erfassten Zeitraum. |
| **Kosten** | Geschätzter API-Gegenwert der erfassten Tokens mit anpassbaren Preisen und Wechselkursen. Eine tatsächliche Rechnung lässt sich separat eintragen. |
| **Live** | Die Seite direkt unter der Übersicht zeigt aktive Agenten, Zeitachse und ein Protokoll der letzten 30 Minuten. Codex ist voreingestellt. Hermes und Claude Code sind [optional](COLLECTOR-SETUP.md#agenten-live). |
| **Topologien** | Öffne den Agentengraphen über `#topologien`. Wähle einen Knoten und dann **In Live öffnen**, um die Sitzung zu verfolgen. |
| **Hermes und MCP** | Optionale Auswertung von Profilen, API-Anbietern, Modellen und Werkzeugaufrufen. Deaktivierte Werkzeuge lassen sich ausblenden. |
| **Darstellung** | Sechs Vorlagen und eigene Themes mit Live-Vorschau, Hell- und Dunkelmodus. Die Auswahl bleibt im Browser. |

**Ein Rechner oder mehrere?** Der Schnellstart mit `--local` erfasst bei einer Neuinstallation ausschließlich den Serverrechner. Für mehrere Rechner installiere den Server [ohne `--local` im Heimnetz](INSTALLATION.md#mehrere-rechner). Ein Collector pro Rechner liefert die Messungen. Das Wochenlimit gilt einmal pro Konto.

<details>
<summary>Live-Seite mit Beispieldaten ansehen</summary>

Öffne **Live** auf dem Handy über das zweite Symbol der unteren Leiste. Wähle auf der Zeitachse einen Agenten oder ein Ereignis im Protokoll aus, um dessen Sitzung zu verfolgen. Auf schmalen Bildschirmen steht das Protokoll unter der Grafik. Mit **Protokoll** holst du die Liste nach oben.

<img src="docs/agents-de.png" width="960" alt="Live-Seite mit Zeitachse und Protokoll, Beispieldaten">

Öffne **Topologien** direkt unter **Live** oder auf dem Handy über **Graph**. Die Grafik gruppiert Sitzungen und Unteragenten lokal nach Quelle, im Mehrgerätebetrieb nach Gerät. Gestrichelte Linien führen zum letzten gemeldeten Werkzeug und bei Hermes zur zuletzt erfassten API.

<img src="docs/topology-de.png" width="960" alt="Topologie mit Beispieldaten">
</details>

## Ein Befehl für den Schnellstart

Du brauchst **Python 3.11+** und für den Server **laufendes Docker mit Compose und BuildKit**. Git, Node.js und OpenSSL musst du für diesen Weg nicht separat installieren. Der Befehl führt den aktuellen [Installer](install.py) aus dem öffentlichen Branch `main` aus. Lies ihn vorab, wenn du den Code prüfen möchtest. Starte ihn in deinem eigenen Benutzerkonto ohne `sudo`.

**macOS oder Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --local
```

**Windows PowerShell** mit Python-Launcher und Docker Desktop im Linux-Container-Modus

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | py -3 -I - --local
```

Öffne nach dem Start [https://127.0.0.1:8098](https://127.0.0.1:8098). Das Setup nennt dir den Pfad zur privaten `.env` mit dem Feld `DASHBOARD_PASSWORD` und zum lokalen Zertifikat. [Hinweise zum ersten Zugriff](INSTALLATION.md#erster-zugriff)

Der lokale Collector synchronisiert Verbrauch und Projektmetadaten automatisch. Unter [**Einstellungen → Agenten**](ui/README.md#lokale-agenten) wählst du Codex, Hermes und Claude Code aus. Im lokalen Modus gibt es keine Gerätekopplung. Der Browserzugriff bleibt standardmäßig auf diesen Rechner beschränkt. Ein Update behält den bisherigen Modus bei. [Bestehende Installation umstellen](INSTALLATION.md#zum-lokalen-modus-wechseln)

### Update

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --update
```

Unter Windows ersetze im PowerShell-Befehl oben `--local` durch `--update`. Vor einem Versionswechsel sichert das Setup die bestehende Datenbank und prüft die Wiederherstellung. Ein über `--local` gekoppelter Collector wird mit aktualisiert. Für bisherige manuelle Installationen siehe [Umstieg](INSTALLATION.md#bestehende-installation).

### Einen weiteren PC verbinden

Im Mehrgerätebetrieb öffne **Geräte → Rechner verbinden**. Wähle das Betriebssystem, kopiere den Befehl und führe ihn auf dem weiteren Rechner aus. Gib den Einmalcode erst ein, wenn das Terminal danach fragt. Auf diesem Gerät genügt Python. [Collector einrichten und aktualisieren](COLLECTOR-SETUP.md)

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
