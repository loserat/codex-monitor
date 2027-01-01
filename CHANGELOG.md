Deutsch · [English](CHANGELOG.en.md)

# 0.1.0 · 30.12.2026

Erste lokale Version mit reduzierter Einseitenübersicht, acht Detailbereichen, zwei Farbschemata und Systemmodus. Unterstützt JSONL und Zstandard, inkrementelle Synchronisierung, kontoweite Limits, Projektkorrekturen, Vergleichskosten, interne Hinweise und News. Enthält Docker Compose, versionierte Datenbank, TLS, optionalen macOS-Collector und getestete Wiederherstellung.

## Lokaler Modus

- Bei Neuinstallationen mit `--local` liefert ausschließlich der Serverrechner Daten. Ohne diesen Schalter bleibt die Gerätekopplung möglich. Updates ändern den Modus nicht. [Bestehende Installation umstellen](INSTALLATION.md#zum-lokalen-modus-wechseln)
- Lokal ersetzt die Agentenauswahl den Gerätefilter. **Einstellungen → Agenten** zeigt erkannte Quellen und bietet Schalter für Codex, Hermes, Claude Code sowie Anbieterfilter für Codex und Hermes.

## 30.12.2026 · Desktop und Planung

Breite zweispaltige Ansicht, Direktnavigation, Graphit- und Grüntöne, gemeinsame Wochenregel mit Datumsausnahmen sowie Tagesziele und kumulierte Wochenstände. Einstellungen werden im vorhandenen JSON-Datensatz gespeichert. Keine Änderung des Collector-Protokolls.

## 30.12.2026 · Interaktive Übersicht

Die Startseite zeigt das Tagesziel, den Wochenstand und den Reset nebeneinander. Neu sind ein in Blender erstellter Skalenring, veränderbare Nutzungstage mit Rücknahme, Kalendervorschau, lokale Simulation, Planverlauf und ein Verteilungsdiagramm. Der Zeitfilter startet bei „Heute“. Die gespeicherten Kalenderdaten und der Collector bleiben kompatibel.

## 30.12.2026 · Auszeiten im Wochenplan

Eine Dauer oder feste Uhrzeiten reduzieren das Gewicht einzelner Tage bis zum Reset. Die Vorschau zeigt Nutzungszeit und Tagesbudget. Auszeiten lassen sich für ein Datum, einen Wochentag oder täglich speichern und zurücknehmen. Bestehende ganztägige Ausnahmen bleiben gültig. Das optionale Feld `schedule.breaks` liegt in den bisherigen Einstellungen und benötigt keine Datenbankmigration.

## 30.12.2026 · Beide Limits im Blick

Die Übersicht zeigt das 5-Stunden-Limit und das Wochenlimit nebeneinander mit getrennten Skalen, sekundengenauen Reset-Zeiten und Messständen. Abgelaufene Werte wechseln in die Historie. In „Limits und Resets“ erscheint das gewählte Limit zuerst. Neben dem gesamten Verlauf kannst du ein einzelnes Fenster und beim aktuellen Wochenlimit die letzten fünf Stunden untersuchen.

## 30.12.2026 · Mac mini und MacBook Pro

Ein Gerätefilter grenzt Projekte, Chats, Tokens und API-Vergleichskosten ein. Der Wochenplan und die Limits beziehen sich weiterhin auf das ganze Konto. Gleiche Ordnernamen auf mehreren Macs werden zunächst getrennt angezeigt. Die Geräteseite zeigt Kontakt, Projekt- und Chatanzahl, Tagesverbrauch sowie die Schritte zur Kopplung. Das neue macOS-Paket enthält eine Doppelklick-Einrichtung mit Prüfung der lokalen CA und einem zeitlich begrenzten Einmalcode.

Im Kalender lassen sich eine Reserve und drei Verteilungen mit Vorschau wählen. Die bisherigen Einstellungen bleiben gültig. Beim Pro-Tarif ohne aktives kurzes Fenster zeigt die Übersicht eine Kurve zum gemessenen Wochenverbrauch der letzten fünf Stunden. Die [Gegenüberstellung der sechs Apps](VERGLEICH.md) beschreibt die Auswahl. Es war keine Datenbankmigration nötig.

## 30.12.2026 · Globale Sonderresets

Die Übersicht zeigt die 24- und 48-Stunden-Prognose von [codex-reset.com](https://codex-reset.com/). „Limits und Resets“ ergänzt die globale Meldehistorie, separat gemeldetes Guthaben und den Dienststatus. Der Newsfilter „Sonderresets“ und ein abschaltbarer Hinweis ergänzen die lokalen Kontomessungen. Die Wochenplanung bleibt unabhängig von der Prognose. Der Server verwendet den vorhandenen News-Cache.

## 31.12.2026 · Gemeinsame Anmeldung per Passkey

WebAuthn ergänzt die Passwortanmeldung. Die Registrierung gilt für das gemeinsame Monitor-Konto. Die Einstellungen zeigen, wann ein Passkey erstellt und zuletzt verwendet wurde. Ein Widerruf beendet alle zugehörigen Sitzungen. Migration 002 ergänzt die Registrierung und Sitzungszuordnung. Die bisherige IP-Adresse für Datenquellen und Passwortzugriff bleibt erhalten.

## 31.12.2026 · Modellstatistik

Die neue Seite „Modelle“ zeigt den gesamten gemessenen Zeitraum mit Rangliste, Monatsverlauf, Tokenanteilen und Details pro Modell. „Nur Chats“ grenzt die Auswahl auf Benutzerchats ein. Die Übersicht merkt sich bei „Verteilung“ die Auswahl „Modelle · Gesamt“. Für die Auswertung genügen die vorhandenen Messungen.

## 31.12.2026 · Einstellungen und Netzwerkzugriff

Das Zahnrad öffnet die Einstellungen mit den Bereichen Netzwerk, Anmeldung, Darstellung, Hinweise und Datensicherung. Am Mac mini zeigt der Monitor die beiden HTTPS-Adressen und prüft die Verbindung. Zugriff und Port lassen sich nach Passwortbestätigung ändern. Der Basisport bleibt lokal verfügbar.

## 31.12.2026 · Agenten und MCP

Die Seite „Agenten & MCP“ zeigt die Hermes-Nutzung pro Profil, Anbieter, Modell, Aufgabe und Subagent. Die zweite Ansicht fasst direkt protokollierte MCP-Aufrufe aus Codex und Hermes zusammen. Dienst, Werkzeug und zugeordnetes Projekt oder Profil sind durchsuchbar. Deaktivierte Werkzeuge bleiben auf Wunsch sichtbar. Die automatische Erfassung ist auf dem Mac mini aktiv.

## 31.12.2026 · Direkte Navigation und kompakter Wochenplan

Die erste feste Seitenleiste erschloss die damals zwölf Bereiche. Vier Ziele waren auf kleinen Bildschirmen unten direkt erreichbar. Die Übersicht enthält Gesamtwerte für Modelle, Hermes und MCP. Die Auswahl der Verteilung bleibt lokal erhalten. Auszeiten lassen sich über sieben Tagesfelder direkt anwählen. Die MCP-Suche und aktive Filter können gemeinsam zurückgesetzt werden.

## 31.12.2026 · API-Kostenvergleich

Die Übersicht schätzt Modellkosten für vier Zeiträume. Die Kostenseite zeigt den Anteil bewerteter Tokens und vergleicht den Monatswert mit 100 € Abo. Zwölf hinterlegte Standardtarife, ein fester EZB-Beispielkurs, getrennte Cachepreise und eine Näherung für lange Anfragen ergänzen die eigenen datierten Preise.

## 31.12.2026 · News

Die News starten mit einer gefilterten Auswahl der letzten 30 Tage. Der Zähler erfasst ungelesene Fokusmeldungen der letzten sieben Tage. Die Suche umfasst das lokale Archiv. Quellen- und Themenfilter, gruppierte Sonderresets und direkte Links zur Modellnutzung ergänzen die Ansicht. News und Benachrichtigungen teilen den Lesestatus. Sammelaktionen lassen sich rückgängig machen.

## 31.12.2026 · Darstellung und Diagramme

Neue Blender-Skalen und ein App-Symbol, abgestimmte Farben für beide Darstellungen, hervorgehobenes Tagesbudget und animierte Diagramme. Der Browser merkt sich die lokale Auswahl für Animationen. Messlücken in der Verlaufskurve bleiben ungefüllt. Beim Datumswechsel zeigt die Verbrauchsgrafik bis zum Empfang der neuen Daten den bisherigen Zeitraum. Die Seitenleiste hat im Dunkelmodus wieder eine eigene Breite.

## 31.12.2026 · Übersicht und Bedienung

Die Übersicht passt die Höhe von Wochenplan und Diagrammen an das verfügbare Fenster an. Die Kopfzeile bleibt am Desktop sichtbar. Die Uhrzeit des letzten Abrufs und die Zeit der Kontingentmessung sind getrennt erkennbar. Ein Tipp auf „Verbrauch“ neben dem Datum führt auf dem Handy direkt zu den Diagrammen.

Gemessene Stunden lassen sich per Klick oder Tastatur öffnen. „Ganzer Tag“ kehrt zur Stundenansicht zurück. Bei einem Zeitraumwechsel kennzeichnet ein Ladehinweis die noch ausstehenden Werte. Ungültige Datumsbereiche lassen sich im Formular korrigieren. Auf der Limitseite stehen persönliche Messungen und Verlauf im Vordergrund. Frühere Limits lassen sich bei Bedarf einblenden.

## 31.12.2026 · Interaktive Übersicht

- Im Tokenverbrauch lässt sich mit Maus, Touch oder Tastatur ein Bereich markieren. Tokens, geschätzte API-Kosten und die Verteilung beziehen sich dann auf diese Auswahl.
- Ein Klick auf einen Ringabschnitt hebt seinen Anteil in den Balken hervor. Die Gesamtansicht der Modelle bleibt nach dem Zurücksetzen erhalten.
- Die Uhr im Wochenplan öffnet eine Vorschau für die tägliche Pausendauer. Das Tagesbudget und die Verteilung aktualisieren sich beim Verschieben des Reglers. Änderungen lassen sich nach dem Speichern rückgängig machen.

## 31.12.2026 · Direkte Auswahl ohne Dropdowns

- 23 Auswahllisten und zwei aufklappende Vorschlagsfelder durch Schaltflächen, Diagramme, sortierbare Überschriften und direkt sichtbare Vorschläge ersetzt.
- Zeiträume mit zwei Klicks im Kalender markieren. Zwischen aktiven Stunden über die Pfeile wechseln. Die fünf Ansichten der Verteilung sind direkt am Ring wählbar.
- Budgetstrategien mit kleinen Balkendiagrammen vergleichen, Themen und Quellen unmittelbar filtern, Währungen und Farben direkt umschalten.
- Schaltflächengruppen unterstützen Pfeiltasten, Pos1 und Ende. Lange Listen lassen sich durchsuchen. Auf kleinen Bildschirmen stehen Zeiträume in einem Raster.

## 31.12.2026 · Themes

- Sechs anklickbare Vorschauen in der Kopfzeile und unter „Einstellungen → Darstellung“. Jedes Theme unterstützt Hell, Dunkel und die Systemvorgabe.
- Diagramme, Ringe, Wochenplan, Navigation und Formulare übernehmen die Farben sofort. Der Status für einen betriebsbereiten Dienst bleibt grün.
- Die Auswahl wird lokal gespeichert und zwischen offenen Tabs derselben Adresse synchronisiert. Die bisherige Helligkeitseinstellung bleibt erhalten. Ohne eigene Farbwahl startet der Monitor mit „Klassik“.

## 31.12.2026 · Eigene Themes

- Aus jeder Vorlage lassen sich eigene Themes mit Namen und getrennten Farben für Hell und Dunkel erstellen. Der Stift öffnet gespeicherte Themes zum Ändern und Löschen.
- 13 Farben pro Variante, Farbfeld, Farbtonregler, Hex-Eingabe und Kontrastanzeige. Die aktuelle Seite und die Miniatur zeigen Änderungen sofort. Einzelne Farben lassen sich zurücksetzen.
- Entwürfe bleiben im offenen Editor. Erst beim Speichern übernehmen andere Tabs die Auswahl. Der Editor meldet Konflikte bei paralleler Bearbeitung.

## Installation und Updates von GitHub

- Der Schnellstart lädt den Quellstand von GitHub und baut die Oberfläche im Container. Bei einer Neuinstallation mit `--local` bindet sich der Server an diesen Rechner. Der Server lauscht standardmäßig nur auf dem lokalen Rechner.
- Ein Versionswechsel prüft die Sicherung in einer temporären Datenbank. Die vorherige Konfiguration und die Gerätezugänge bleiben erhalten.
- Unter „Geräte“ stehen kopierbare Installationsbefehle für macOS, Linux und Windows. Der Einmalcode wird im Terminal abgefragt.

## Deutsche und englische Oberfläche und Dokumentation

- Unter „Einstellungen → Darstellung → Sprache“ stehen Deutsch und Englisch zur Auswahl. Deutsch ist voreingestellt. Jeder Browser speichert die Auswahl für die jeweilige Adresse.
- Die Zeitzone bleibt `Europe/Berlin`. Die gewählte Währung bleibt erhalten. Externe Nachrichten und Daten erscheinen in der Originalsprache.
- Die Dokumentation enthält direkte Links zwischen der deutschen und der englischen Fassung.

## Agenten live

- **Live** (`#live`) ersetzt den Dialog im Seitenkopf. Die Seite steht direkt unter der Übersicht und auf dem Handy an zweiter Stelle. Die Zahl am Menüpunkt zeigt die aktiven Agenten der ausgewählten Geräte. Der Server hält nur die letzte Momentaufnahme je Gerät im Arbeitsspeicher.
- Neben der Zeitachse steht jetzt ein filterbares Protokoll mit bis zu 24 Werkzeugmeldungen pro Sitzung aus den letzten 30 Minuten. Auf schmalen Bildschirmen folgt es unter der Grafik. Die Pause hält nur die Anzeige an.
- `watch` prüft die Aktivität alle 5 Sekunden. Neue macOS-Installationen und Schnellstart-Updates verwenden dafür einen dauerhaften LaunchAgent. [Hinweise für ältere Installationen](COLLECTOR-SETUP.md#agenten-live)
- Codex ist voreingestellt. Hermes und lokale Claude-Code-Aktivität lassen sich getrennt zuschalten.

## Agententopologie

Öffne **Topologien** direkt unter **Live** oder auf dem Handy über **Graph**. Die Grafik gruppiert Sitzungen und Unteragenten lokal nach Quelle, im Mehrgerätebetrieb nach Gerät. Gestrichelte Linien führen zum letzten gemeldeten Werkzeug und bei Hermes zur zuletzt erfassten API.

**Topologien** (`#topologien`) hat eine eigene Seite. Der Graph nutzt die volle Breite, bis du das Protokoll einblendest. **In Live öffnen** zeigt die gewählte Sitzung auf der Zeitachse.
