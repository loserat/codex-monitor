Deutsch · [English](ARCHITEKTUR.en.md)

# Architektur

Pro Installation gibt es einen gemeinsamen Monitor-Zugang für ein Codex-Konto. Jedes Gerät mit lokalen Sitzungen benötigt einen eigenen Collector. Die [Datenquellen](DATENQUELLEN.md) beschreiben die Zähler und die Grenzen der Zuordnung.

## Komponenten

| Pfad | Zuständigkeit |
| --- | --- |
| `collector/` | Protokolle lesen, Ereignisse zuordnen, Metadaten puffern und übertragen |
| `server.py`, `schema.py`, `passkeys.py` | FastAPI, Eingabeprüfung und Anmeldung |
| `analytics.py`, `usage.py`, `limit_history.py`, `api_prices.py`, `agents.py`, `reset_feed.py` | Auswertung, Preisbeispiele, Agentenberichte und öffentliche Informationen |
| `network_api.py`, `network_policy.py`, `scripts/relay.py` | Netzwerkregeln und optionales macOS-Relay |
| `migrations/` | Versionierte PostgreSQL-Struktur |
| `ui/`, `design/` | React-Oberfläche und Blender-Skript für Skalen und Symbole |
| `scripts/`, `compose.yaml` | Installation, Betrieb, Paketbau und Sicherung |

## Datenfluss

Im lokalen Modus bindet der Server den Collector über den Datenbankeintrag `local_monitor` in `kv` und sperrt weitere Kopplungen. Der Collector mit `~/.codex-monitor/local.enabled` meldet erkannte Quellen an `POST /api/agents/local` und erhält die aktivierten Quellen zurück. Die angemeldete Oberfläche speichert die Auswahl und Hermes-Anbieterfilter über `POST /api/integrations`. Die Bindung ist unabhängig von Anmeldung und Netzfreigabe. Ohne Bindung bleibt die Kopplung mehrerer Geräte möglich.

    Codex-Protokolle → Collector → lokaler SQLite-Puffer
                                    ↓ HTTPS + Gerätezugang
    Browser → HTTPS → LAN-Filter → FastAPI ↔ PostgreSQL 18
                                       ↓          ↓
                              öffentliche News   pg_dump → lokales Archiv

- Das macOS-Relay ist ein TCP-Filter vor der Portweiterleitung. Bei einer maskierten Quelladresse sieht der Container das Docker-Gateway. Deshalb kontrolliert der Host das Quellnetz, bevor er TLS-Daten an einen ausschließlich auf Loopback veröffentlichten Port weiterreicht. Der Server beendet TLS. Das eingerichtete Gateway ist für diesen Pfad zugelassen. Bei Linux mit unveränderter Quelladresse kontrolliert die Anwendung den Bereich direkt. Bei geänderten Netzen die Freigabe erneut testen. Keine Docker-Socket- oder Codex-Verzeichnismounts.
- React, TypeScript, Vite, Tailwind und ECharts liefern lokal gebündelte Dateien. Statische Dateien, CA und Collector-Paket sind im LAN ohne Anmeldung abrufbar. Die API erfordert ein Sitzungscookie oder einen separaten Gerätezugang. Die OpenAPI-Beschreibung liegt nach Anmeldung unter /api/openapi.json. Browser-POSTs benötigen X-Monitor mit dem Wert 1. Keine CORS-Freigabe. Login und Kopplung sind je Quelladresse und Route auf zwölf Versuche pro Minute begrenzt. Durch NAT teilen sich Geräte dieses Budget.
- Einmalcodes laufen nach zehn Minuten ab und werden in einer Datenbanktransaktion verbraucht. Sitzungen gelten für 24 Stunden. Zufällige Geräte- und Sitzungsgeheimnisse werden serverseitig nur als SHA-256-Digest gespeichert. Das lokale Passwort liegt in .env. Docker-Administratoren haben Zugriff auf die Betriebsgeheimnisse. Die Datenbank und Archive sind lokal unverschlüsselt, daher Datenträgerverschlüsselung und geschützte Backups verwenden.
- PostgreSQL speichert Geräte, Sitzungen, Kopplung, Ereignisse und Limitstände. Die Tabelle kv hält Zuordnungen, Kosten, Lesestatus, News und Sicherungsstatus. SQL-Dateien in migrations werden in Reihenfolge einmalig ausgeführt. Eine neue ID gilt als neue Messung. Doppelte IDs bleiben unverändert. Limitfenster werden pro Schlüssel und Sekunde dedupliziert. Bei gleichzeitig abweichenden Angaben gewinnt der erste Eingang.
- Sitzungsmetadaten ohne Tokenmessung enthalten ausschließlich unbekannte Tokenwerte. Die Chatliste zeigt sie separat, bis eine Messung vorliegt. Für die Zeitfilterung gilt ihr Sitzungsbeginn. Die Berechnung verwendet ausschließlich Messungen. Ausgeblendete Pfade bleiben für Korrekturen erhalten und entfallen aus den Tokenstatistiken.
- [Live-Meldungen](DATENQUELLEN.md#agenten-live) laufen separat über `/api/activity`. Nur der letzte Stand je Gerät liegt im Arbeitsspeicher der Serverinstanz. Diese Momentaufnahmen gelangen weder in die SQLite-Warteschlange noch in PostgreSQL oder Datenbankbackups.
- Die Übersicht lädt über `GET /api/data?compact=true` die gewählte Periode, den Vergleichszeitraum, die letzten Limitfenster und 15 aktuelle Messungen. `GET /api/data` liefert weiterhin den vollständigen Verlauf. Bei Bedarf holt die Oberfläche über `GET /api/limits?key=…` die Zeit-Wert-Paare eines Limits oder über `?before=…` bis zu 50 ältere Einträge. `before` ist die Zahl der noch ungelesenen Einträge.
- Der Server verwendet Modellstatistiken und Kosten beim Zeitraumwechsel erneut. Neue Ereignisse, geänderte Zuordnungen oder Preise, Wechselkurse und der Tageswechsel in Berlin lösen eine Neuberechnung aus.
- Der Server indexiert die Limitmessungen beim Start im Arbeitsspeicher. Er ergänzt neue Messungen und baut den Index bei rückwirkenden Importen neu auf. Bei einer manuellen Wiederherstellung der Datenbank den Webdienst neu starten. Der Browser darf versionierte JavaScript- und CSS-Dateien wiederverwenden. Für API-Antworten und HTML gilt `no-store`.
- Eine App-Instanz führt den News-Worker und die In-Memory-Anmeldedrossel aus. Ein zusätzlicher Container sichert täglich und auf Anforderung. Die Serverkomponenten benötigen keine KI-Dienste.

## Netzwerkregeln

Das Web-API liefert den Status über `GET /api/network` an angemeldete Benutzer. `POST /api/network` erfordert zusätzlich das Dashboard-Passwort, die aktuelle Revision und den üblichen X-Monitor-Header. Der Webserver übergibt nur die geprüfte Regel mit einer neuen Revision, der Vorgängerversion und einem kurzen Ablaufzeitpunkt. Die Einstellungen erlauben weder die Wahl eines neuen Zielservers noch eine Erweiterung des konfigurierten Subnetzes.

Der Ordner `~/.codex-monitor/network` wird separat als `/network` in den Webcontainer eingebunden. Der Benutzeragent prüft die Anforderung in `request.json` erneut und bindet einen geänderten Port vor dem Umschalten. Er speichert die gültige Regel atomar in `active.json` und bestätigt sie in `status.json`. Der Status enthält einen Zeitstempel. Bei ausbleibender Bestätigung zeigt die Oberfläche keine Erfolgsmeldung. Neue Verbindungen unterliegen sofort der neuen Regel. Für die letzte Antwort an abgewählte Geräte bleibt eine Sekunde, danach beendet der Agent auch bestehende Verbindungen dieser Geräte.

Der Basisport bleibt auf der festgelegten privaten IP für den Server selbst verfügbar. Bei einem Wechsel auf einen anderen Port weist der Basisport alle anderen Quelladressen vor TLS ab. WebAuthn berücksichtigt den bestätigten aktiven Port sowie den Basiszugang und verlangt weiterhin den konfigurierten Host und einen exakt passenden HTTPS-Ursprung. Die Weiterleitung verarbeitet keine Passwörter oder Anwendungsinhalte.

## Passkey-Anmeldung

Der Monitor hat ein gemeinsames Konto mit einem zufällig generierten, stabilen Benutzerkennzeichen in `kv`. Die Registrierung ist unabhängig von der Liste der Datenquellen. Die Oberfläche verwendet [SimpleWebAuthn Browser](https://simplewebauthn.dev/docs/packages/browser), der Server [py_webauthn](https://duo-labs.github.io/py_webauthn/). Der Server prüft den fest konfigurierten Host, den HTTPS-Ursprung einschließlich Port, die vom Browser bestätigte Nutzerverifikation, die Anmeldung mit dem passenden Kontokennzeichen und den Signaturzähler. Die Anmeldedaten sind im Passwortmanager auffindbar. Die öffentliche Informationsroute gibt nur die lokale Zieladresse und das Vorhandensein einer Registrierung aus.

Eine zufällige Aufgabe ist an einen kurzlebigen HttpOnly-Cookie, den Vorgang und bei der Registrierung die bestehende Sitzung gebunden. Sie ist einmal nutzbar und verfällt nach drei Minuten. Der Zwischenspeicher ist auf den vorhandenen einzelnen Webprozess ausgelegt. Bei mehreren Webprozessen wäre dafür ein gemeinsamer, atomarer Speicher nötig. Der Webserver erhält keine biometrischen Merkmale und keinen privaten Passkey. Die Datenbank enthält öffentliche Schlüssel, Kennungen, Zähler und Zeitpunkte. Die Sitzungen laufen wie bei Passwortanmeldung nach 24 Stunden ab. Beim Entfernen eines Passkeys löscht die Datenbank die dazugehörigen Sitzungen.

## Lokale Agentenberichte

Migration 003 ergänzt agent_reports. Der Endpunkt `POST /api/agents/sync` prüft den Gerätezugang und akzeptiert je Übermittlung eine der beiden Quellen. Ein neuerer Messstand ersetzt den vorherigen desselben Geräts und derselben Quelle. Ein verspäteter oder wiederholter Import erhöht die Summen nicht. Die nächste erfolgreiche Erfassung aktualisiert auch die bisher fehlenden Werte. Entfernt die Quellanwendung selbst ältere Messungen, kann die ausgewiesene Historie kürzer werden.

Im angemeldeten `GET /api/data` stehen die Berichte unter agents. Widerrufene Datenquellen werden übersprungen. Codex-Aufrufe werden nach der Zuordnung zu sichtbaren Sitzungen und Projekten anhand ihrer pseudonymisierten Aufruf-ID zusammengeführt. Hermes-Profile sind gerätebezogen. Der Webcontainer erhält keinen Zugriff auf die Datenverzeichnisse von Codex oder Hermes.
