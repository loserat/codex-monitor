# Installation und Betrieb

Die Anleitung setzt ein privates Netz und einen eigenen Compose-Projektnamen ohne vorhandene Installation voraus. Für ein bestehendes System direkt zu [Aktualisieren und anhalten](#aktualisieren-und-anhalten) gehen. Für einen [Umzug](SERVERUMZUG.md) zuerst die Sicherung vorbereiten.

## Neuinstallation

Vorausgesetzt sind Docker Engine mit modernem Compose v2 oder v5, Node 22.12+ samt npm, Python 3.11+, OpenSSL 3 und eine feste private IPv4-Adresse. Für das erste Bauen werden öffentliche Paketquellen benötigt. Vorab `docker ps -a`, `docker network ls` und die belegten Ports prüfen, auf macOS etwa `lsof -nP -iTCP:8098`. Nur einen freien Port und ein vorgesehenes privates Subnetz verwenden. Der Compose-Projektname ist codex-monitor.

    sh scripts/setup.sh SERVER_IP LAN_CIDR 8098

SERVER_IP und LAN_CIDR durch die eigenen Werte ersetzen. Das Skript erzeugt .env und TLS-Dateien. Die Parameter gelten nur beim ersten Aufruf. Anschließend Anpassungen direkt in der .env vornehmen. Nur eigene vertrauenswürdige Werte verwenden, da setup.sh diese Datei als Shell-Konfiguration liest.

Kopiere `.env.example` nicht als Startkonfiguration. Die Datei dokumentiert die Variablen und enthält leere Passwortfelder. Das Setup erzeugt zufällige Zugangsdaten nur bei fehlender `.env`. Für Passkeys nach dem ersten Aufruf den Abschnitt [Passkey für den gemeinsamen Zugang](#passkey-für-den-gemeinsamen-zugang) beachten.

### Netzwerk einrichten

**Linux mit erhaltener Quelladresse** bindet direkt an die angegebene Adresse. Keine GATEWAY-Ausnahme setzen. Den Zugriff zusätzlich am vorgeschalteten Netzfilter auf das Zielsubnetz eingrenzen. Bei maskierten Quelladressen den Filter vor der Portweiterleitung umsetzen. Keine Internetfreigabe einrichten.

**macOS mit OrbStack** benötigt bei maskierter Quelladresse die zusätzliche TCP-Weiterleitung. Für einen frischen Mac zunächst `docker compose up -d --wait db` ausführen. Mit `docker network inspect codex-monitor_default --format '{{(index .IPAM.Config 0).Gateway}}'` das interne Gateway ermitteln. Die nachfolgenden Einträge in .env ergänzen. 18098 muss frei sein.

    PUBLISH_IP=127.0.0.1
    PUBLISH_PORT=18098
    GATEWAY=ermittelte_Gateway_IP

Dann einmalig `python3 scripts/mac-relay.py` ausführen. Der Agent übernimmt Serveradresse, Basisport, internes Ziel und Heimnetz aus der lokalen .env. Das Skript ergänzt RELAY_DIR für den Austausch der Netzwerkregeln. Der erste Start erlaubt dem konfigurierten Heimnetz die Anmeldung. Die Schaltflächen im Monitor können diese Freigabe einschränken und den aktiven Port wechseln. Nach einem Neuaufbau des Docker-Netzes das Gateway erneut prüfen. Bei Abweichung .env korrigieren. Die Docker-Volumes überstehen ein normales Stoppen. Bei gestopptem OrbStack oder abgemeldetem Benutzer ist der Dienst über das LAN nicht erreichbar.

### Start für beide Systeme

Starte das Deployment aus dem Projektordner. Es baut die Oberfläche, erzeugt das Collector-Paket mit deiner Serveradresse und dem öffentlichen CA-Zertifikat und startet die Container.

    sh scripts/deploy.sh
    docker compose ps
    curl --cacert .local/ca.crt https://SERVER_IP:8098/health
    python3 scripts/admin.py status

### Erster Zugriff

Ersetze `SERVER_IP` und bei Bedarf den Port. Öffne dieselbe HTTPS-Adresse ohne `/health`. Vergleiche den SHA-256-Fingerabdruck der öffentlichen CA mit der Ausgabe auf dem Server. Übertrage ausschließlich das öffentliche Zertifikat `.local/ca.crt` über einen vertrauten Weg. Eine eigene CA kann weitere Zertifikate signieren. Begrenze das Vertrauen auf die vorgesehenen Geräte. Die privaten Schlüssel verbleiben auf dem Server. Der Collector prüft seine eigene CA-Datei.

    openssl x509 -in .local/ca.crt -noout -fingerprint -sha256

Erst nach Prüfung der HTTPS-Verbindung das Passwort eingeben. `sh scripts/password.command` zeigt es im lokalen Terminal im Klartext an. Verwende dafür ein privates Terminal ohne Mitschnitt. Auch die Ausgabe von `scripts/admin.py status` enthält persönliche Statistiken.

### Datenquelle verbinden

Manuelle Gerätekopplung siehe COLLECTOR-SETUP.md. Auf dem Server ist alternativ `python3 scripts/admin.py pair` für das aktuell angemeldete Gerät möglich. Danach `python3 collector/main.py sync`.

## Passkey für den gemeinsamen Zugang

1. Wähle einen dauerhaft auflösbaren DNS-Namen für den Monitor. Trage ihn in der lokalen `.env` als `PASSKEY_HOST` in Kleinbuchstaben ohne Protokoll und Port ein. Führe `sh scripts/setup.sh` erneut aus. Das Skript nimmt den Namen ins Zertifikat auf. Bei einer Erstinstallation jetzt das Netzwerk einrichten und den Start oben abschließen.
2. Prüfe von jedem Gerät aus die HTTPS-Verbindung über diesen Namen. Die IP-Adresse bleibt für Passwort und Collector nutzbar. Die Browser-Sitzungen sind je Adresse getrennt.
3. Melde dich auf der DNS-Adresse mit dem Dashboard-Passwort an. Öffne „Einstellungen → Anmeldung“, wähle „Passkey einrichten“ und bestätige im Passwortmanager. Beim nächsten Besuch kannst du „Mit Passkey anmelden“ wählen.
4. Zum Widerruf in den Einstellungen „Entfernen“ wählen und mit dem Dashboard-Passwort bestätigen. Die mit diesem Passkey eröffneten Sitzungen werden beendet.

Auf macOS kannst du optional nach dem Deployment eine lokale Startdatei für die Vertrauensprüfung erzeugen. Sie enthält das öffentliche Serverzertifikat und die lokale Adresse. Behandle sie als installationsspezifische Datei. Der Prüfmodus kontrolliert Name, Zertifikat und Erreichbarkeit.

    python3 scripts/build_passkey_setup.py ../Codex-Monitor-Passkey.command
    ../Codex-Monitor-Passkey.command --check

Bei einer Abweichung keine Zugangsdaten eingeben. Ohne `--check` kann die Datei nach Bestätigung eine Freigabe für den konkreten HTTPS-Namen im Benutzer-Schlüsselbund einrichten. Die Freigabe lässt sich in der Schlüsselbundverwaltung entfernen.

## Zertifikat erneuern

Das Serverzertifikat gilt 180 Tage. Prüfe die Gültigkeit mit `openssl x509 -in .local/server.crt -noout -enddate`. Für die Erneuerung einer bestehenden Installation die CA und die Host-Konfiguration beibehalten.

    sh scripts/setup.sh
    sh scripts/deploy.sh --backend
    docker compose restart web

Prüfe anschließend erneut den Health-Endpunkt und die HTTPS-Verbindung. Erzeuge eine verwendete macOS-Startdatei erneut. Bei einer Freigabe für ein einzelnes Zertifikat muss das neue Zertifikat bestätigt werden.

## Netzwerkzugriff auf dem Mac mini

Öffne „Einstellungen → Netzwerk“ und wähle, wer die Anmeldeseite erreichen darf. Der lokale Name unterstützt nach Einrichtung und Zertifikatsprüfung Passkeys und Passwort. Die IP-Adresse unterstützt das Passwort. „Verbindung prüfen“ ruft den aktuellen Stand über die Adresse dieses Browsers ab. Für einen Test vom MacBook aus die gewünschte Adresse am MacBook öffnen.

| Auswahl | Erlaubte Verbindungen |
| --- | --- |
| Nur Server | Der Mac mini selbst. Andere Geräte werden vor dem TLS-Verbindungsaufbau abgewiesen. |
| Ausgewählte Geräte | Der Mac mini und bis zu 32 einzelne IPv4-Adressen im eingerichteten Heimnetz. Feste Adressen verhindern, dass ein anderes Gerät später eine erlaubte IP erhält. |
| Heimnetz | Das konfigurierte private Subnetz. |

Die Auswahl wirkt sich auch auf Datensammler aus. Zum Speichern das Dashboard-Passwort bestätigen. Die Weiterleitung prüft den neuen Port im Bereich 1024 bis 65535 und verwirft den Wechsel bei einem Konflikt. Der interne Docker-Port ist reserviert. Nach einem Wechsel auf weiteren Geräten die neue Adresse öffnen, Lesezeichen und bei Bedarf den Serverport in der Collector-Konfiguration anpassen. Das Passwort, der DNS-Name und das Zertifikat bleiben erhalten.

### Rückweg auf dem Server
Die ursprüngliche Adresse aus BIND_IP und PORT bleibt auf dem Mac mini selbst zugelassen. Von dort kannst du die Freigabe korrigieren. Ein gesperrtes Gerät kann seinen Zugriff nicht selbst wiederherstellen. Wenn eine gespeicherte Regel beim Dienststart defekt oder der abweichende Port belegt ist, beschränkt die Weiterleitung den Zugriff auf den Server und den Basisport.

Beim Upgrade einer vorhandenen macOS-Weiterleitung `python3 scripts/mac-relay.py --update` im Projektordner ausführen und den Webcontainer mit `docker compose up -d --build --no-deps --wait web` aktualisieren. Die bisherige plist und das private Subnetz bleiben unverändert. Spätere Änderungen an den beiden Python-Dateien der Weiterleitung benötigen ebenfalls das Update des Benutzeragenten. Auf Linux ohne diesen Agenten ist die Anzeige schreibgeschützt. Dort gelten die lokalen Bindungs- und Firewallregeln.

## Aktualisieren und anhalten

1. Im Projektordner `sh scripts/export.sh` und anschließend `sh scripts/verify.sh backups/DATEI.dump` ausführen.
2. Neue geprüfte Quellversion übernehmen, lokale .env und .local behalten. `sh scripts/deploy.sh` installiert die UI-Abhängigkeiten anhand des Lockfiles, baut das Paket und die Container. Versionierte SQL-Migrationen laufen beim Start. Für ein bereits gebautes UI genügt `sh scripts/deploy.sh --backend`.
3. Mit `docker compose ps`, `python3 scripts/admin.py status` und dem Browser prüfen. Aktualisierte Collector-Datei auf den gekoppelten Macs nach Prüfung anstelle der bisherigen main.py einsetzen. device.json und queue.sqlite behalten.
4. Zum Stoppen `docker compose stop`, zum Starten `docker compose start`. Für eine Rückkehr zu einer inkompatiblen älteren Version die frühere Sicherung in eine leere Umgebung importieren.

Bei Passwortwechsel DASHBOARD_PASSWORD in .env durch mindestens 16 zufällige Zeichen ersetzen, `docker compose up -d web` ausführen und offene Sitzungen mit `docker compose exec -T db psql -U monitor -c 'TRUNCATE sessions, pairing'` beenden. DB_PASSWORD gehört zur initialisierten Datenbank und kann nicht allein durch Ändern der .env gewechselt werden.

Der LAN-Agent lässt sich mit `launchctl bootout "gui/$(id -u)/local.codex-monitor.relay"` beenden. Für dauerhaftes Abschalten die zugehörige plist aus ~/Library/LaunchAgents verschieben. Dasselbe gilt für den Collector gemäß COLLECTOR-SETUP.md.
