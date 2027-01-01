Deutsch · [English](COLLECTOR-SETUP.en.md)

# Collector einrichten

Unter **Einstellungen → Darstellung → Sprache** kannst du das Dashboard auf **Deutsch** oder **English** stellen. Die englische Menüfolge lautet **Settings → Appearance → Language**. Die Sprache der Befehlszeile bleibt unverändert. Bei der Einrichtung per Doppelklick bestätigst du den Zertifikatsvergleich in beiden Fällen mit `ja`.

## Schnellstart von GitHub

**Lokaler Modus.** Eine Neuinstallation mit `--local` richtet den Collector ausschließlich auf dem Serverrechner ein. Überspringe die Kopplungsanleitungen, auch die für das ZIP. Der Collector erkennt die Bindung an `~/.codex-monitor/local.enabled`. Anfangs ist Codex für Live, Topologien und MCP aktiv. Bei der Bindung übernimmt er Hermes aus `agents.enabled` und Claude Code aus `claude.enabled` im selben Ordner, falls vorhanden. Danach steuerst du die Quellen unter **Einstellungen → Agenten**. [Bestehende Installation umstellen](INSTALLATION.md#zum-lokalen-modus-wechseln)

**Mehrgerätebetrieb.** Ohne `--local` und bei früheren ungebundenen Installationen kannst du weitere Rechner koppeln.

Du brauchst auf dem weiteren Rechner Python 3.11 oder neuer und `curl`. Verwende auf allen Rechnern dasselbe Codex-Konto. Docker läuft nur auf dem Server.

1. Öffne das geprüfte Dashboard auf dem Server unter **Geräte → Rechner verbinden**. Die angezeigte Adresse muss vom anderen Gerät erreichbar sein. Eine Adresse mit `127.` gilt nur auf dem Server selbst.
2. Wähle **Mac / Linux** oder **Windows** und kopiere den Befehl für den Zielrechner. Der Befehl enthält die Adresse und den öffentlichen SHA-256-Fingerabdruck. Übertrage ihn über einen vertrauenswürdigen Weg. Verwende keine fremden Kopplungsbefehle.
3. Führe ihn auf dem weiteren Rechner im Terminal oder in PowerShell aus. Der Installer bezieht den Collector von GitHub und prüft das CA-Zertifikat anhand des mitgegebenen Fingerabdrucks. Die anschließende HTTPS-Prüfung muss erfolgreich sein.
4. Erzeuge erst jetzt auf dem Server einen Einmalcode und tippe ihn im Terminal ein. Der Code bleibt bei der Eingabe unsichtbar und gilt zehn Minuten. Die erste Synchronisierung beginnt direkt danach. Kontrolliere den letzten Kontakt unter „Geräte“.

Standardmäßig dient der lokale Rechnername als Gerätename. Für einen selbst gewählten Namen ergänze etwa `--name "Arbeitsplatz"`. Der Befehl enthält `--auto` für den wiederkehrenden Abgleich. Lass diese Option weg, wenn nur der erste Import erfolgen soll. Persönliche Geräteschlüssel, CA-Datei und Puffer liegen unter `~/.codex-monitor`. Titel und die zusätzliche Limitabfrage bleiben standardmäßig aus.

| Plattform | Automatik im Benutzerkonto |
| --- | --- |
| macOS | LaunchAgent `local.codex-monitor.collector` im Modus `watch` |
| Linux | systemd-Benutzertimer `codex-monitor-collector.timer` mit 90 Sekunden Abstand |
| Windows | Aufgabenplanung `Codex Monitor Collector` alle zwei Minuten mit `pythonw.exe` |

Bei fehlenden Rechten oder ohne systemd kann der erste Import erfolgreich sein, während der Autostart noch fehlt. Der manuelle Befehl lautet `python3 -I ~/.codex-monitor/main.py sync` oder unter Windows `py -3 -I "$HOME\.codex-monitor\main.py" sync`. Für den laufenden Abgleich im offenen Terminal verwende `watch` anstelle von `sync`.

### Agenten live

`watch` prüft die Sitzungsaktivität etwa alle 5 Sekunden. Der Verbrauchsabgleich läuft unabhängig davon alle 90 Sekunden, mit `--live` alle 300 Sekunden. **Live** (`#live`) und **Topologien** (`#topologien`) funktionieren ohne die zusätzliche Limitabfrage.

- **macOS.** Bei Neuinstallation und beim Collector-Update per Schnellstart verwendet der LaunchAgent `watch`. Bei älteren ZIP- und manuellen Installationen den [Agenten anhalten](#automatik-anhalten-oder-aktualisieren), die installierte `main.py` durch die geprüfte neue Fassung ersetzen und den [LaunchAgent neu erstellen](#autostart-manuell-einrichten). Die Kopplung bleibt erhalten.
- **Linux und Windows.** Ein geplanter `sync` sendet eine Momentaufnahme pro Lauf. Für laufende Aktualisierungen parallel zum Timer `python3 -I ~/.codex-monitor/main.py activity` starten. In PowerShell lautet der Befehl `py -3 -I "$HOME\.codex-monitor\main.py" activity`. Alternativ den Timer deaktivieren und `watch` für Aktivität und Verbrauch zusammen verwenden.

Im lokalen Modus gelten die [Agenteneinstellungen](ui/README.md#lokale-agenten). Im Mehrgerätebetrieb ist Codex standardmäßig aktiv. Für Werkzeugmeldungen von Codex und die Hermes-Erfassung ergänze `--agents`, für lokale Claude-Code-Projekte einschließlich Werkzeugmeldungen `--claude`. Für ein eigenes Werkzeugereignis benötigt der Collector eine Aufrufkennung und einen Zeitstempel. Beide Optionen lassen sich nach `sync`, `watch` oder `activity` kombinieren. Für den LaunchAgent verwende statt dieser Schalter leere Dateien namens `agents.enabled` bzw. `claude.enabled` neben `device.json`. Entferne die jeweilige Datei zum Abschalten. [Datenquellen und Grenzen](DATENQUELLEN.md#agenten-live)

### Collector aktualisieren

Auf einem über die Geräteseite per GitHub-Befehl verbundenen Rechner bleiben die Kopplung und die Warteschlange erhalten. Für den ersten, mit `--local` gekoppelten Rechner genügt das Server-Update.

```sh
curl -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | python3 -I - --collector --update
```

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | py -3 -I - --collector --update
```

Bei einer früheren manuellen oder ZIP-Installation bleibt der bisherige Updateweg erhalten. Ersetze bei angehaltener Synchronisierung die bisherige `main.py` durch die geprüfte `collector/main.py` aus diesem Projekt, behalte die Gerätekonfiguration und starte den Abgleich wieder.

### Automatik beenden

Unter Linux verwende `systemctl --user disable --now codex-monitor-collector.timer`. Unter Windows deaktiviere die Aufgabe „Codex Monitor Collector“ in der Aufgabenplanung. Unter macOS stehen die Befehle im Abschnitt weiter unten. Zum Sperren des Zugangs widerrufe das Gerät zusätzlich im Dashboard.

## Alternative mit dem macOS-Paket

Die Anleitung verwendet einen Mac mini als Beispiel für den Server und ein MacBook als Datenquelle. Für die manuelle Kopplung stehen weiter unten die Terminalbefehle. Richte auf dem MacBook Pro einmalig den Collector ein. Der Mac mini muss dafür erreichbar sein. Verwende auf beiden Macs dasselbe Codex-Konto und nur einen Collector pro Rechner.

## Einrichtung per Doppelklick

1. Öffne am **Mac mini** das vertraute Dashboard und wähle **Geräte**. Lade dort das Collector-Paket herunter und übertrage das unveränderte ZIP per AirDrop auf das MacBook. Alternativ lade es auf dem MacBook über dieselbe bereits geprüfte HTTPS-Verbindung herunter.
2. **Am MacBook** das ZIP vollständig entpacken. Falls Safari es schon entpackt hat, öffne den Ordner. Doppelklicke auf **MacBook einrichten.command**. Alle Dateien müssen im selben Ordner bleiben. Ein Terminalfenster öffnet sich.
3. Vergleiche die angezeigte **Serveradresse und den gesamten SHA-256-Fingerabdruck** des CA-Zertifikats mit den Angaben auf dem Mac mini unter **Geräte**. Bei einer Abweichung abbrechen. Bei Übereinstimmung gib `ja` ein und drücke die Eingabetaste. Bestätige den Namen **MacBook Pro** mit der Eingabetaste oder wähle einen eigenen eindeutigen Namen.
4. Klicke im Dashboard auf **Einrichtungscode erzeugen**. Gib die acht Ziffern im Terminal ein und drücke die Eingabetaste. Während der Eingabe bleiben die Ziffern unsichtbar. Der Code gilt zehn Minuten für eine Kopplung. Ein neuer Code ersetzt den vorherigen.
5. Warte auf die Bestätigung des ersten Imports und der automatischen Synchronisierung. Unter **Geräte** sollte nach Aktualisierung der Seite ein neuer Kontakt erscheinen. Wähle im Gerätefilter **Alle Geräte**. Unter **Projekte** siehst du die verfügbaren Projekte beider Geräte. Wähle für ältere Sitzungen den gesamten Zeitraum. Unter **Zuordnung** kannst du unterschiedliche Verzeichnisse desselben Projekts auf beiden Geräten ausdrücklich gleich benennen.

Nur vertrauenswürdig übertragene Dateien öffnen. Das Paket ist kein von Apple signierter Installer. Wenn macOS das Öffnen sperrt, prüfe die Herkunft und die ZIP-Prüfsumme direkt am Mac mini. Deaktiviere keine Schutzfunktionen. Der Collector benötigt keine Administratorrechte und ändert weder den Schlüsselbund noch Codex-Einstellungen.

**Voraussetzungen.** Python 3.9 oder neuer mit SSL und SQLite inklusive JSON-Funktionen. Wenn du eine freie Auswahl hast, verwende eine aktuell gepflegte Python-Version. Komprimierte Archive erfordern zusätzlich Python 3.14 mit `compression.zstd` oder das Programm `zstd`. Fehlt beides, bleiben diese Archive vorerst aus, neuere unkomprimierte Daten werden trotzdem erfasst. Der Collector installiert keine Pakete.

**Was eingerichtet wird.** Dateien und Gerätezugang liegen im privaten Ordner `~/.codex-monitor`. Der Benutzeragent `~/Library/LaunchAgents/local.codex-monitor.collector.plist` startet bei der Anmeldung im Modus `watch`. Die Automatik verwendet lokale Metadaten ohne Chattitel und ohne zusätzliche Limitabfrage. Im Ruhezustand wird nichts übertragen. Nach dem Aufwachen holt der Collector verfügbare Daten nach. Kopierte Sitzungen mit gleichen Ereignis-IDs werden nur einmal gezählt und dem zuerst meldenden Gerät zugeschrieben.

**Falls etwas schiefgeht.** Prüfe zuerst die Anzeige unter **Geräte**. Bei einer unterbrochenen Einrichtung kannst du die Datei erneut öffnen. Ein bereits gespeicherter Gerätezugang wird wiederverwendet. Bei aktivem Dienst endet die Einrichtung ohne weitere Kopplung. Falls der Server den Code bereits angenommen hat, auf dem MacBook aber kein Zugang gespeichert werden konnte, widerrufe den verwaisten Zugang im Dashboard vor einem neuen Versuch. Kopiere nie den Gerätezugang des Mac mini. Bei einer per Migrationsassistent übernommenen Installation prüfe vor dem Start, ob die Rechner getrennte Gerätezugänge haben.

## Paket und Zertifikat prüfen

Der Befehl für den manuellen Paketbau im Projektordner des Mac mini liest die öffentliche Zieladresse aus `BIND_IP` und `PORT`. Er gibt beide Prüfsummen aus. Die normale Bereitstellung über `scripts/deploy.sh` baut das Paket ebenfalls neu und stellt es im Container bereit. Ein reiner Paketbau ersetzt nur die lokale ZIP-Datei.

```sh
python3 scripts/build_collector.py
```

Um eine **bereits vorhandene** Datei zu prüfen, verwende auf dem Mac mini im Projektordner die folgenden Befehle. Vergleiche die Prüfsumme der ZIP-Datei mit der Ausgabe von `shasum -a 256 ~/Downloads/collector.zip` auf dem MacBook vor dem Öffnen.

```sh
shasum -a 256 collector.zip
openssl x509 -in .local/ca.crt -noout -fingerprint -sha256
```

Das Paket enthält ausschließlich `MacBook einrichten.command`, `setup_mac.py`, `main.py`, `server.txt`, das öffentliche Zertifikat `ca.crt` und diese Anleitung auf Deutsch und Englisch. Behalte `.env`, sämtliche privaten Schlüssel und die Gerätekonfiguration auf ihrem jeweiligen Gerät.

## Manuelle Einrichtung als Alternative

Überspringe diesen Abschnitt, wenn die automatische Einrichtung abgeschlossen ist. Die folgenden Befehle setzen das geprüfte ZIP im Download-Ordner und einen noch nicht gekoppelten Rechner voraus.

```sh
mkdir -p -m 700 ~/.codex-monitor
cd ~/.codex-monitor
unzip -n ~/Downloads/collector.zip main.py ca.crt server.txt
cat server.txt
openssl x509 -in ca.crt -noout -fingerprint -sha256
```

Vergleiche Adresse und Fingerabdruck am Mac mini. Bei Abweichungen abbrechen. Erzeuge in **Geräte** einen neuen Code und gib ihn erst auf Aufforderung ein.

```sh
python3 main.py pair --url "$(cat server.txt)" --ca ca.crt --name "MacBook Pro"
python3 main.py sync
```

Die im Terminal gemeldeten Zahlen `events` und `limits` bezeichnen bestätigte Übertragungen. Bei parallelen Importen weiterer Geräte kann der Server Duplikate verwerfen.

### Autostart manuell einrichten

Zum Testen im Vordergrund genügt `python3 main.py watch`. Beende den Prozess mit Ctrl+C. Für den angemeldeten macOS-Benutzer hält der LaunchAgent `watch` im Hintergrund aktiv. Verwende dafür einen dauerhaften Python-Pfad und einen Installationsort außerhalb des Download- und Dokumente-Ordners.

```sh
cd ~/.codex-monitor
python3 main.py launchagent
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/local.codex-monitor.collector.plist"
launchctl print "gui/$(id -u)/local.codex-monitor.collector"
```

Der erste Befehl für den Agenten schreibt die plist und gibt den Bootstrap-Befehl zur Kontrolle aus. Führe diesen nur einmal aus. Fehler stehen unter `~/.codex-monitor/collector.log`.

## Automatik anhalten oder aktualisieren

Zur Deaktivierung und Aufbewahrung der alten Konfiguration außerhalb des Autostart-Ordners dienen folgende Befehle.

```sh
launchctl bootout "gui/$(id -u)/local.codex-monitor.collector"
mv ~/Library/LaunchAgents/local.codex-monitor.collector.plist ~/.codex-monitor/agent-disabled.plist
```

Nach einem Update der Python-Version oder nach einem Wechsel der Optionen den Agenten deaktivieren, die aktualisierte `main.py` am bisherigen Ort installieren und den Agenten neu erzeugen. Bewahre `device.json` und `queue.sqlite` privat auf. Unter Linux kannst du `watch` unter deinem Benutzerkonto oder `sync` per Benutzertimer ausführen. Diese Anleitung wurde auf macOS entwickelt.

## Optionen und Fehlerbehebung

- **Lokale Daten** werden aus `CODEX_HOME` oder standardmäßig `~/.codex` gelesen. Der Collector schreibt dort nichts. Für einen abweichenden eigenen Zustand steht vor dem Unterbefehl `--state /absoluter/pfad`. Verwende denselben Zustand für alle nachfolgenden Befehle.
- **Titel** bleiben standardmäßig lokal. Mit `sync --titles`, `watch --titles` oder `launchagent --titles` erlaubst du die Weitergabe kurzer Indextitel bei neuen Datensätzen. Prüfe vorher, ob deine Titel vertraulichen Text enthalten. Filter erkennen nur einige typische Geheimnisformate. Ohne Option werden auch ausstehende Titel aus dem Puffer entfernt. Bereits bestätigte Datensätze bleiben unverändert.
- **Aktuelle Limits** kann `sync --live` zusätzlich beim angemeldeten Codex-App-Server abfragen. Dafür muss `codex` im Suchpfad liegen. Dieser optionale Abruf kann eine Anfrage von Codex an den Kontodienst auslösen. Er startet keine Modellanfrage und löst kein Reset-Guthaben ein. Bei `watch --live` oder `launchagent --live` beträgt das Intervall für den Verbrauchsabgleich fünf Minuten. Bei fehlender Unterstützung bleibt die Protokollauswertung aktiv. Ein Live-Test mit deinem Konto ist für die Einrichtung entbehrlich.
- **Offline** bleiben noch unbestätigte Metadaten in der lokalen SQLite-Warteschlange. Beim nächsten Lauf werden sie erneut angeboten. Eine unterbrochene Bestätigung kann zur erneuten Übertragung führen. Die Ereignis-ID bleibt gleich.
- **HTTP 401** deutet bei der Kopplung auf einen abgelaufenen Code, später auf einen ungültigen oder widerrufenen Gerätezugang hin. Sperre verlorene Geräte im Dashboard. Für eine neue Kopplung den Agenten anhalten, den bisherigen Zustand privat sichern und einen frischen Zustand verwenden. Gerätezugänge niemals zwischen Rechnern kopieren.
- **TLS-Fehler** können durch einen geänderten Host, ein abgelaufenes Zertifikat oder eine andere interne CA entstehen. Prüfe Adresse und Fingerabdruck. Nach einem Serverumzug mit gleicher CA kannst du im gestoppten Zustand nur das Feld `url` in der lokalen `device.json` ändern. Nach einer Wiederherstellung auf einen älteren Datenstand den Agenten stoppen und die lokale `queue.sqlite` in einen privaten Sicherungsordner verschieben, damit vorhandene Protokolle neu importiert werden. Noch unbestätigte Daten vorher berücksichtigen.

## Optionale Agenten- und MCP-Statistik

Im Mehrgerätebetrieb ergänzt du mit `sync --agents`, `watch --agents` oder der Datei `agents.enabled` den regulären Verbrauchsabgleich um die Hermes- und MCP-Statistik. Der Befehl `activity` aktualisiert ausschließlich die Live-Ansicht.

Die Erweiterung liest die vorhandenen Codex-Aufrufe und die Nutzungszähler des Hermes-Hauptprofils und seiner lokalen Unterprofile. Es werden Profil-, Modell-, Dienst- und Werkzeugnamen, technische Zähler, Zeitangaben, pseudonymisierte Sitzungsbezüge und explizite Deaktivierungen übermittelt. Nur bekannte API-Hostnamen gelangen in die Anzeige. Benutzername, Passwort, Header, Schlüssel, URLs mit Parametern, Argumente, Ausgaben, Aufgabentexte und Nachrichteninhalte sind keine Übertragungsfelder.

Die Erkennung deaktivierter Werkzeuge benötigt für Codex die Python-Standardbibliothek tomllib, für Hermes ein im Collector-Interpreter verfügbares PyYAML. Ohne auswertbare Konfiguration bleibt der Eintrag sichtbar. Die Datenbanken werden mit Lesezugriff geöffnet. Der Collector startet keine Agenten und führt keine der erfassten Werkzeuge aus.
