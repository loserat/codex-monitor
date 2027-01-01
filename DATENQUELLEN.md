Deutsch · [English](DATENQUELLEN.en.md)

# Herkunft und Aussagekraft der Messwerte

## Codex-Protokolle

Der Collector liest JSONL-Dateien und unterstützte Zstandard-Archive in `~/.codex/sessions` und `~/.codex/archived_sessions`. Die Felder variieren je nach Version und Art der Sitzung.

| Quelle | Verwendung |
| --- | --- |
| `session_meta` | Die erste Metadatenzeile identifiziert den Thread. Kinddateien können anschließend weitere Metadaten der Eltern enthalten. `session_id` ist teilweise für mehrere Threads gleich. |
| `turn_context`, `task_started` | Modell, Reasoning-Stufe und Turn-ID, soweit vorhanden. Ein gezählter Turn mit Verbrauch ist eine technische Aufgabe. |
| `token_usage_record` | Einzelverbrauch in `usage`, einschließlich separat ausgewiesener Teilmengen. `response_id` ermöglicht die Wiedererkennung kopierter Antworten. Das Modell fehlt in älteren Versionen teils im Einzelereignis. |
| `event_msg.token_count` | Kumulierte Werte, letzter Verbrauch und gegebenenfalls kontoweite Limits. |
| `session_index.jsonl` | Lokaler Index mit ID, Titel und Aktualisierungszeit. Nur bei expliziter Titelfreigabe liest der Collector den Index. |
| `state_5.sqlite` | Das interne Schema ist versionsabhängig. Der Collector benötigt diese Datenbank nicht. |

Projektvorschläge stammen aus dem letzten Verzeichnisnamen oder einem erkannten lokalen Git-Worktree-Verweis. Automatisch erzeugte Verzeichnisse unter `Codex/JJJJ-MM-TT` erscheinen als „Ohne Projekt“, da der Verzeichnisname Promptteile enthalten kann. Eine pseudonyme Pfad-ID ermöglicht Korrekturen. Gleiche Namen können zu verschiedenen Projekten gehören. Kontrolliere die Zuordnungen im Dashboard.

## Zählregeln und unabhängige Kontrolle

1. Moderne Protokolle liefern pro Antwort einen Einzelwert. Der Collector verwendet diese Werte und ordnet die folgende, inhaltlich überlappende Limitbenachrichtigung zu. In einzelnen echten Protokollen weichen die kumulierten Zähler beider Formate nach längeren Verläufen voneinander ab. Deshalb erfolgt der Abgleich auch über den letzten Einzelverbrauch.
2. Im älteren Format zählt der positive Zuwachs des Gesamtzählers. Stimmen letzter Einzelverbrauch und Zuwachs überein, gelten dessen Teilwerte. Sonst werden verfügbare Differenzen ausgewiesen. Gleiche und rückläufige Zähler erzeugen keinen weiteren Verbrauch. Ein isolierter Erststand kann mehrere frühere Antworten enthalten und wird zum Zeitpunkt seiner Beobachtung eingeordnet.
3. Bei Unteragenten, Reviews und Forks bleibt ein übernommener Anfangsstand außer Ansatz. Fremde Thread-IDs in Einzelaufzeichnungen werden ignoriert. Für ältere Forks helfen Zeitstempel und der Vergleich von erstem Gesamtwert und Einzelwert. Ohne verlässliche IDs und Zeitstempel sind unvollständige Kopien oder Zählerneustarts nicht immer eindeutig rekonstruierbar.
4. Eine Ereignis-ID wird aus der Antwort-ID oder bei älteren Ereignissen aus Thread, kumuliertem Stand und Verbrauch abgeleitet. Server und lokaler Puffer erkennen gleiche IDs wieder. Bei mehreren Geräten erhält das zuerst meldende Gerät die Zuordnung. Der tatsächliche Ausführungsort lässt sich bei kopierten Daten nicht sicher bestimmen.
5. Die Gesamtsumme umfasst Eingabe und Ausgabe. Cache und Reasoning sind darin enthalten. Fehlende Teilwerte bleiben unbekannt. Die Anwendung leitet aus Tokens keine Kontingentprozente ab.

Der Befehl `PYTHONPATH=. python3 tests/check_archive.py` wiederholt die Kontrolle lokal aus dem Projektordner. Er liest ausschließlich komprimierte Archivdateien. Er vergleicht pro Datei und summiert daher auch getrennte Dateikopien, die der produktive Import zusammenführen würde. Ein abweichendes zukünftiges Format kann eine manuelle Prüfung erfordern.

## Kontingente und offizielle Schnittstelle

Der Monitor unterscheidet das Wochenfenster mit 10.080 Minuten und das kurze Fenster mit 300 Minuten. Ein Konto kann nur eines davon melden. Veraltete Messungen belegen kein aktuell aktives Fenster.

Die [offizielle App-Server-Dokumentation](https://developers.openai.com/codex/app-server/) beschreibt `account/rateLimits/read`, die Benachrichtigung `account/rateLimits/updated` und die Zusammenfassung `account/usage/read`. Der optionale Schalter `--live` nutzt ausschließlich Initialisierung und `account/rateLimits/read` per lokaler Standard-Ein- und -Ausgabe. Er verarbeitet die Mehrfachansicht `rateLimitsByLimitId` oder die Einzelansicht `rateLimits`, einschließlich `rateLimitResetCredits.availableCount`, falls gemeldet. Die Verfügbarkeit hängt von CLI-Version und Anmeldung ab. Der Monitor führt keine Einlösung durch. Eine kontoweite Zusammenfassung wird nicht zusätzlich auf die lokalen Tokens aufgeschlagen.

Zeitpunkte werden als Unix-Sekunden übertragen. Gleiches Limit und gleiche Sekunde ergeben serverseitig einen Messpunkt. Innerhalb einer Datei bleibt die letzte Beobachtung der Sekunde erhalten. Zwischen Geräten entscheidet der zuerst bestätigte Messpunkt. Fenster ohne belastbare Dauer oder Prozentsatz werden übersprungen. Guthaben ohne zugehöriges Fenster werden nicht gesondert importiert.

## Datenschutz und Qualität

Bei der regulären Codex-Synchronisierung gelangen ausschließlich pseudonyme IDs, Projektkurzname, auf Wunsch ein kurzer Titel, Zeit, Typ, Modell, Reasoning-Stufe, Tokenfelder, Limitdaten und numerische Qualitätszähler. Die Kopplung verwendet zusätzlich einen selbst gewählten Gerätenamen und den Einrichtungscode. Nur der eigene Monitor erhält den dafür erzeugten Gerätezugang bei der Synchronisierung. Codex-Zugangsdaten, Nachrichten, Git-URLs und Werkzeugausgaben gehören nicht zum Übertragungsschema. Hashwerte ermöglichen Wiedererkennung und sind keine Garantie für Anonymität.

Unveränderte Dateien werden über Größe, Änderungszeit und Dateikennung übersprungen. Geänderte Dateien werden lokal erneut ausgewertet. Das ist bei großen aktiven Dateien aufwendiger als ein reiner Byte-Offset, funktioniert aber auch nach Umschreiben und Archivieren. Für Codex-Verbrauch und Limits sendet der Collector nur bisher unbestätigte IDs. Die optionale Agentenstatistik überträgt unabhängig davon den aktuellen Stand der unten beschriebenen Felder.

| Qualitätswert | Bedeutung |
| --- | --- |
| Dateien, Geerbt, Wiederholungen | Gelesene Dateien und zur Vermeidung von Doppelzählungen ausgelassene Beobachtungen |
| Ohne Summe, Erststände, Differenzen, Rücksprünge | Unvollständige oder abweichende historische Zähler |
| Fehler | Beschädigte oder inkonsistente Zeilen. Standardfehlerausgabe nennt einen Kurz-Hash des Dateinamens und bis zu drei Zeilennummern pro Datei. |
| Lesefehler, zstd fehlt, Quelle fehlt | Nicht verfügbare Quelldateien, fehlende Dekomprimierung oder fehlender Sitzungsordner |
| Live, Live-Fehler | Unix-Zeit des erfolgreichen optionalen Abrufs oder fehlgeschlagener Abruf |

Zeilen ohne belastbaren Gesamtverbrauch können Limitstände liefern. Chats ohne zuordenbaren Verbrauch werden nicht als Nullverbrauch angelegt. Rechnungen, genaue Kosten pro Plugin, Plugin-Aufrufe und tatsächliche API-Abrechnungen lassen sich aus diesen Messwerten nicht belegen.

Sitzungen ohne Messung werden als Metadaten mit unbekannten Tokenfeldern erfasst. Sie erscheinen in der Chatliste nach Sitzungsbeginn. Die Übersicht und die Rechnungsauswertung lassen sie aus. Sobald eine zugehörige Verbrauchsmessung vorliegt, zeigt die Chatliste die gemessene Sitzung. Bei der Gegenrechnung zählt nur der unveränderliche Archivbestand.

## Globale Sonderresets und Codex-Dienste

[Codex Reset](https://codex-reset.com/) ist eine unabhängige öffentliche Quelle. Der Server liest über die [dokumentierte JSON-API](https://codex-reset.com/developers/) drei Datensätze. Der [OpenAPI-Vertrag](https://codex-reset.com/openapi.json) beschreibt die Kennzeichen für Bestätigungen, Vorschauen und zusätzliche Guthaben.

| Abruf | Anzeige im Monitor |
| --- | --- |
| [Prognose](https://codex-reset.com/api/forecast) | Geschätzte Chance auf einen globalen Sonderreset innerhalb der nächsten 24 und 48 Stunden, Aussagekraft, Stand, letzter gemeldeter Reset und ein eventuell aktiver Hinweis. Die 48 Stunden schließen die ersten 24 Stunden ein. |
| [Verlauf](https://codex-reset.com/api/timeline) | Die fünf jüngsten bestätigten globalen Meldungen mit Link und Berliner Zeitpunkt. Das zuletzt gemeldete zusätzliche Reset-Guthaben steht separat darunter. Die Zeiten bezeichnen Meldungen. Bis zur tatsächlichen Freischaltung auf einzelnen Konten kann Zeit vergehen. |
| [Status](https://codex-reset.com/api/status-history) | Der von Codex Reset gemeldete Codex-Status und Zustände der erfassten Dienste. „Unbekannt“ bedeutet, dass für den jeweiligen Dienst kein verwertbarer Status vorliegt. Zur Gegenprüfung dient [OpenAI Status](https://status.openai.com/). |

Die Abrufe verwenden feste HTTPS-Adressen und die Kennung des privaten Codex Monitor. Der Anbieter sieht die öffentliche IP und den User-Agent. Weder der Browser noch die einzelnen Collector-Installationen müssen diese Quellen selbst abfragen. Der Server sendet keine Konto- oder Gerätekennung, Projekte, Konversationen, Tokens oder Einstellungen. Die Links zum Anbieter und zu den Originalmeldungen öffnen sich nur auf Wunsch.

Der Server prüft im Hintergrund alle 30 Sekunden, ob ein Abruf fällig ist. Die Prognose und der Verlauf werden gewöhnlich etwa alle 90 Sekunden aktualisiert, der Status etwa alle fünf Minuten. Bei HTTP 429 pausieren die Abrufe gemäß Retry-After. Bei Fehlern bleibt der letzte Verlauf im lokalen Cache erhalten. Abgelaufene Prognosen und Statusmeldungen werden als veraltet ausgewiesen. Der Monitor prüft dafür die Zeitangaben der Quelle, den Ablauf der veröffentlichten Kopie und etwaige Fehler beim letzten Abruf.

Die angemeldete lokale Schnittstelle liefert diese Daten in `/api/data` unter `codex_reset` mit dem Verweis `source` auf [codex-reset.com](https://codex-reset.com/). Die öffentlichen Daten landen im vorhandenen News-Cache. Sie erzeugen keine Einträge in den persönlichen Messreihen.

## Agenten live

Der Server hält pro Gerät nur die letzte Momentaufnahme im Arbeitsspeicher. Nach einem Neustart füllt die nächste Übertragung die Ansicht. **Live** und **Topologien** umfassen Ereignisse der letzten 30 Minuten. Nach 20 Sekunden ohne Collector-Meldung oder 120 Sekunden ohne Sitzungsereignis zählt eine Sitzung nicht mehr als laufend. Der Status beruht auf lokalen Ereignissen und kann einen Prozessabschluss nicht bestätigen.

`GET /api/activity` liefert den Sitzungsstand. Mit `GET /api/activity?actions=true` erhältst du je Sitzung zusätzlich bis zu 24 der jüngsten Werkzeugmeldungen aus den letzten 30 Minuten. Nur Aufrufe mit Kennung und Zeitstempel erscheinen als eigene Werkzeugereignisse. Daneben zeigt das Protokoll Sitzungsbeginn und letzten Stand, soweit gemeldet. Übertragen werden eine pseudonymisierte Kennung, Werkzeugname und Zeit, ohne Argumente, Ausgaben oder Chattexte. Bei Hermes zählt der Zeitstempel der Werkzeugmeldung. Der begrenzte Ausschnitt ist kein vollständiges Prüfprotokoll.

Im lokalen Modus gelten die [Agentenschalter](ui/README.md#lokale-agenten). Codex liefert anfangs auch Werkzeugmeldungen. Die reguläre Codex-Auswertung von Verbrauch und Limits bleibt unabhängig davon aktiv. Für den Codex-Anbieter liest der lokale Collector bei aktivierter Codex-Quelle nur `threads.id` und `threads.model_provider` aus `state_5.sqlite` (maximal 25.000 Einträge). Die Zuordnung erfolgt lokal über die pseudonymisierte Sitzungskennung. Nur bekannte Anbieternamen oder die Sammelbezeichnung `custom` werden übertragen. Bei fehlender Zuordnung bleibt die Sitzung sichtbar. Die Angabe identifiziert weder API-Schlüssel noch Abrechnung.

Der Hermes-Anbieterfilter ändert nur die Anzeige. Für Werkzeuge zählt die zuletzt gemeldete API der Sitzung.

Im Mehrgerätebetrieb ist Codex standardmäßig aktiv. `--agents` oder `agents.enabled` ergänzt Codex-Werkzeugmeldungen und Hermes. `--claude` oder `claude.enabled` liest ausschließlich lokale Claude-Code-Projektprotokolle unter `~/.claude/projects` bzw. `$CLAUDE_CONFIG_DIR/projects`.

In beiden Modi erscheint Grok nur bei einem entsprechenden Hermes-Eintrag für xAI. Die Live-Ansicht überträgt keine Chattexte. Ihre Tokenzahlen fließen weder in die Abrechnung noch in Kontingente ein. [Collector einrichten](COLLECTOR-SETUP.md#agenten-live)

## Hermes und MCP

Bei aktivierter Agentenstatistik liest der Collector im Hermes-Verzeichnis die lokale state.db sowie die Datenbanken unter profiles. In session_model_usage steht pro Sitzung, Anbieter, Modell und Aufgabe ein kumulierter Messwert. Die Zuordnung zu einem Subagenten erfolgt über das Feld source der Sitzung. Die Profildatenbanken liefern keine belegbare Zuordnung zu einem bestimmten API-Schlüssel. Der Monitor zeigt ausschließlich den Dienst sowie einen bekannten Hostnamen oder die Kategorie „Lokal“ beziehungsweise „Eigener Endpunkt“.

Die MCP-Statistik für Hermes verwendet nur die technischen Felder der Einträge mit Rolle tool und einem Namen im Format `mcp__Dienst__Werkzeug`. Bei der Komprimierung entstehende Kopien werden innerhalb einer Sitzung anhand der Werkzeugaufruf-ID oder UID zusammengeführt. Fehlen beide, ist keine eindeutige Zusammenführung möglich. Der Inhalt des Werkzeugeintrags wird nicht abgefragt. Ein Eintrag allein belegt keinen erfolgreichen Geschäftsprozess.

Für Codex stammen die strukturierten Einträge aus thread_history_1.sqlite, Tabelle thread_items, Typ mcpToolCall. Direkte Funktionsaufrufe aus Sitzungsdateien ergänzen die Historie. Die Aufruf-ID verbindet beide Quellen. Der Status aus dem Verlaufsdatensatz hat Vorrang. Übergaben an eine Programmierumgebung können weitere Anfragen enthalten. Der Monitor zählt nur einzeln belegte MCP-Aufrufe. Er durchsucht dafür weder Skripte noch Ausgaben nach vermeintlichen Zugriffen.

Der aktuelle Werkzeugstatus stammt aus den globalen MCP-Einstellungen von Codex und den MCP-Regeln des jeweiligen Hermes-Profils. Die Anzeige berücksichtigt explizite Sperren und Werkzeuglisten. Ein fehlender Eintrag, eine erfolglose Ausführung oder lange Inaktivität gelten nicht als Deaktivierung. Historische Aufrufe lassen sich jederzeit wieder einblenden.
