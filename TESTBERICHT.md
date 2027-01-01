Deutsch · [English](TESTBERICHT.en.md)

# Tests und Abnahme

Alle Befehle beginnen im Projektordner. Die schnellen Tests benötigen weder eine laufende Installation noch echte Codex-Sitzungen.

## Kern und Oberfläche

```sh
python3 -m unittest discover -s tests
node --experimental-strip-types tests/plan.mjs
node --experimental-strip-types tests/quota.mjs
(cd ui && npm ci && npm run build)
```

- **Python** prüft unter anderem die Logformate, Deduplizierung, Geräte, Agentenberichte, Modelle, Kosten, Feeds und Netzwerkregeln. Einzelne Tests benötigen `zstd` bzw. das macOS-Werkzeug `ditto`. Fehlende optionale Werkzeuge können zu übersprungenen Tests führen.
- **Node.js** prüft Tagesgrenzen, Pausen, Sommerzeit, Reset-Fenster, Reserven und Prognosen. Die Skripte laden TypeScript direkt.
- **Frontend** führt die TypeScript-Prüfung und den Vite-Build aus. Das Ergebnis in `ui/dist/` gehört nicht ins Repository.

## API mit isolierter Datenbank

Nach dem [lokalen Build der Container](INSTALLATION.md) eine laufende Installation mit `sh tests/api.sh` als Quelle für das Image verwenden. Alternativ ein bereits gebautes Web-Image angeben.

```sh
API_TEST_IMAGE=codex-monitor-web sh tests/api.sh
```

Das Skript startet eine temporäre PostgreSQL-Instanz ohne veröffentlichte Ports und mit flüchtigem Speicher. Die Integrationstests prüfen unter anderem Kopplung, Berechtigungen, Mehrfachübertragung, Gerätefilter und Widerruf. Sie verwenden eine eigene Datenbank.

## Browser

Nutze einen getrennten Testserver mit Testdaten. Die Skripte im Projektordner lesen teilweise die lokale `.env` und die öffentliche CA. Einige ändern Einstellungen oder legen Geräte an. Verwende eine private Testumgebung ohne produktive Konfiguration und speichere keine Ausgaben, die echte Formulareingaben zeigen.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser.py
.venv/bin/python tests/language_browser.py
.venv/bin/python tests/themes_browser.py
.venv/bin/python tests/custom_browser.py
```

| Bereich | Prüfungen |
| --- | --- |
| Navigation und Layout | `browser.py`, `layout_browser.py`, `controls_browser.py`, `interactive_browser.py` |
| Kalender und Limits | `calendar_browser.py`, `quota_browser.py`, `reset_browser.py` |
| Quellen und Auswertungen | `devices_browser.py`, `activity_browser.py`, `agents_browser.py`, `models_browser.py`, `costs_browser.py`, `news_browser.py` |
| Anmeldung und Betrieb | `passkey_browser.py`, `network_browser.py`, `settings_browser.py` |
| Darstellung | `language_browser.py`, `themes_browser.py`, `custom_browser.py`, `motion_browser.py` |

Lokal alle 13 Seiten und die Agentenschalter prüfen. Im Mehrgerätebetrieb zusätzlich die 14. Seite **Geräte** und die Kopplung prüfen. Auf **Live** (`#live`) besonders auf den zweiten Platz in der mobilen Leiste, den Agentenzähler, die Protokollfilter in beiden Ansichten und das Anhalten und Fortsetzen achten. Über **Graph** (`#topologien`) einen Agenten auswählen, **In Live öffnen** anklicken und die Auswahl auch nach dem Zurücknavigieren prüfen.

`SHOTS` kann für unterstützte Tests auf ein lokales, privates Ausgabeverzeichnis zeigen. Ein Browser mit simulierter Fenstergröße ersetzt keine Abnahme auf physischer Hardware.

## Optionaler Archivvergleich

`PYTHONPATH=. python3 tests/check_archive.py` liest lokale Codex-Archive und berechnet Vergleichssummen. Dies ist ein bewusster Zugriff auf persönliche Daten außerhalb der automatischen Tests. Ergebnisse bleiben privat. Für Details siehe [Zählregeln](DATENQUELLEN.md#zählregeln-und-unabhängige-kontrolle).

## Stand der ersten Veröffentlichung

Auf macOS mit ARM64 wurden 69 Python-Tests, beide Node-Prüfungen, der Frontend-Build und die isolierten API-Tests erfolgreich ausgeführt. Die damalige Chromium-Prüfung deckte zwölf Seiten in sechs Fenstergrößen ab. Die Theme-Tests prüften zusätzlich die sechs Vorlagen, den Editor und Konflikte zwischen zwei Tabs. Eine vollständige Linux- und Hardwareabnahme bleibt offen.

## GitHub-Installation

- 81 Python-Tests einschließlich Archivpfaden, Installationssperre, vorhandenen Volumes, fremden Projekten, ungültigen Fingerabdrücken und Schutz manueller Kopplungen.
- Auf macOS wurde ein frisches Archiv mit restriktiven Rechten in einem getrennten Compose-Projekt installiert. Der Test prüfte HTTPS, eine lokale Kopplung, die Wiederherstellung des Update-Dumps, eine zweite Version und den erneuten Aufruf derselben Version. Konfiguration, CA und Gerätezugang blieben erhalten.
- Ein weiterer isolierter Test prüfte die Kopplung über den Einmalcode, die Ablehnung eines abweichenden Fingerabdrucks und das Collector-Update. Die Browserprüfung deckte die Installationsbefehle, Geräteverwaltung und die damals zwölf Seiten in sechs Fenstergrößen ab.
- Die automatische Registrierung von Hintergrunddiensten war im Installationstest simuliert. Die nativen Installationswege unter Windows und Linux wurden nicht auf diesen Betriebssystemen ausgeführt.
