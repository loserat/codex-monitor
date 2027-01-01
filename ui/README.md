Deutsch · [English](README.en.md)

# Codex Monitor · Oberfläche 0.1.0

## Bedienung

Auf dem Desktop findest du links 13 Seiten im lokalen Modus. Im Mehrgerätebetrieb kommt **Geräte** als 14. Seite hinzu. Auf dem Handy zeigt die untere Leiste „Heute“, „Live“, „Graph“, „Limits“, „Hermes“, „MCP“ und „Mehr“. Die übrigen Seiten findest du unter „Mehr“.

Der Strich auf beiden Ringen zeigt den verbleibenden Zeitanteil zum Messzeitpunkt. Der farbige Bogen zeigt das freie Kontingent. Unter „Limits und Resets“ stehen Verbrauch und verstrichene Zeit nebeneinander. Der Wochenplan berücksichtigt weiterhin die eingestellten Pausen und die Reserve.

### Sprache

Deutsch ist voreingestellt. Öffne **Einstellungen → Darstellung → Sprache** und wähle **Deutsch** oder **English**. Um von Englisch zu Deutsch zu wechseln, öffne **Settings → Appearance → Language → Deutsch**. Auf dem Handy findest du die Einstellungen unter „Mehr“ oder „More“.

Der Browser speichert deine Wahl für jede Kombination aus Protokoll, Hostname und Port getrennt. Wenn du zwischen der IP-Adresse und dem lokalen Servernamen wechselst, kannst du für beide eine eigene Sprache festlegen.

Die Zeitzone bleibt `Europe/Berlin`. Der Sprachwechsel ändert weder die gewählte Währung noch die gespeicherten Beträge. Nachrichten und Daten von Drittanbietern bleiben in ihrer Originalsprache.

### Themes

Öffne die Farbpalette oben rechts oder gehe zu „Einstellungen → Darstellung“. Die sechs Vorschauen zeigen Klassik, Kobalt, Iris, Kupfer, Wald und Graphit. Mit den Pfeiltasten wechselst du zwischen den Karten. Mit der Eingabetaste oder einem Klick übernimmst du die Farben. In den Einstellungen bleibt die Auswahl geöffnet, sodass du die Farben direkt vergleichen kannst.

„System“ folgt dem Hell- und Dunkelmodus deines Geräts. „Hell“ und „Dunkel“ bleiben fest eingestellt. Auf dem Desktop wechselt das Sonnen- oder Mondsymbol direkt zwischen den beiden Modi. Dein gewähltes Theme bleibt dabei erhalten.

Der Browser speichert Theme und Modus lokal. Offene Tabs desselben Browserprofils mit derselben Adresse übernehmen Änderungen. Andere Geräte, Browserprofile und Adressen behalten ihre eigene Auswahl. Für das bisherige Farbschema wählst du „Klassik“.

### Eigenes Theme erstellen

1. Wähle eine Vorlage aus den vorhandenen Themes. Öffne die Palette oben rechts und klicke auf „+ Eigenes Theme“. Du kannst auch direkt in „Einstellungen → Darstellung“ starten.
2. Gib einen Namen ein. „Hell“ und „Dunkel“ im Editor wechseln zwischen den beiden Varianten deines Entwurfs. Die Anzeigeeinstellung des Monitors bleibt erhalten.
3. Klicke auf eine der 13 Farben. Bewege den Punkt im Farbfeld für Helligkeit und Sättigung und den Regler darunter für den Farbton. Du kannst auch einen sechsstelligen Hex-Code wie `#236ACE` eingeben. Im Farbfeld funktionieren die Pfeiltasten, mit Umschalt in größeren Schritten.
4. Prüfe die Farben in der Vorschau. „Akzent“ steuert unter anderem die erste Diagrammreihe. „Links“ ändert auch die Farbe wichtiger Zahlen und Schaltflächen. Der Kontrastwert bezieht sich auf das angezeigte Farbpaar. Der gebogene Pfeil stellt die gerade bearbeitete Farbe wieder her.
5. „Speichern“ übernimmt beide Varianten. „Abbrechen“ oder Escape verwirft den Entwurf. Andere Tabs sehen nur gespeicherte Änderungen.

Das Stiftsymbol neben dem Namen öffnet ein eigenes Theme zum Bearbeiten, Umbenennen oder Löschen. Zum Kopieren wählst du es aus und öffnest „+ Eigenes Theme“. Beim Löschen des aktiven Themes wechselt der Monitor zu „Klassik“. Durch das Löschen der Websitedaten gehen auch die lokal gespeicherten Themes verloren.

### Direkt auswählen

- **Zeitraum** · Die vier Zahlenkarten öffnen heute, gestern, die laufende Woche oder den laufenden Monat. Rechts oben im Diagramm stehen 7, 30 und 90 Tage sowie „Gesamt“. Über das Kalendersymbol kannst du Anfang und Ende in beliebiger Reihenfolge anklicken. Ein einziger Klick und „Übernehmen“ wählt genau einen Tag. Mit den Pfeilen wechselst du auch während der Auswahl den Monat.
- **Stunden** · Wähle im Tagesdiagramm einen Balken oder „Letzte aktive Stunde“. Die Pfeile neben der Uhrzeit springen zur vorigen oder nächsten Stunde mit Messwerten.
- **Verteilung** · Die Symbole stehen von links nach rechts für Projekte, Modelle, Sitzungstypen, Geräte (nur im Mehrgerätebetrieb) und den gesamten Modellverlauf. Die aktive Auswahl trägt eine Beschriftung. Du kannst innerhalb der Gruppe die Pfeiltasten verwenden.
- **Projekte und Chats** · Die Spaltenüberschrift sortiert die Tabelle. Ein weiterer Klick kehrt die Reihenfolge um. Über „Spalten anpassen“ blendest du zusätzliche Messwerte ein. Bei der Zuordnung kannst du Vorschläge antippen oder eigene Namen schreiben.
- **Lange Listen** · Bei vielen Quellen oder Profilen grenzt „Filtern …“ die sichtbaren Schaltflächen ein. Ein eindeutiger Treffer lässt sich mit der Eingabetaste übernehmen.
- **Planung** · Unter „Kalender“ und „Budget & Reserve“ zeigen kleine Balken, wie sich das Budget je nach Strategie verteilt. Die Vorschau im Wochenplan verwendet deine Messwerte.

### Lokale Agenten

Im lokalen Modus öffnet die Agentenauswahl oben rechts den Quellenfilter. Wähle **Agenten verwalten** oder **Einstellungen → Agenten** (`#einstellungen/agenten`), um die Erfassung zu ändern. Die Erkennung zeigt, welche lokalen Quellen der Collector gefunden hat. Du kannst einen Schalter schon vor der Erkennung einschalten.

| Quelle | Was der Schalter steuert |
| --- | --- |
| Codex | Live, Topologien und MCP. Verbrauch und Limits bleiben immer aktiv. |
| Hermes | Live, Topologien, Profile und MCP. |
| Claude Code | Live und Topologien aus lokalen Projekten. |

Bei Codex kannst du Live, Topologien und MCP nach dem lokal erkannten Modellanbieter filtern. Eigene Anbieternamen bleiben privat und erscheinen als gemeinsame Gruppe. Die Auswahl ändert keine Verbrauchswerte oder Kontolimits.

Bei Hermes kannst du die Anzeige auf bestimmte API-Anbieter einschränken. Zur Wahl stehen nur Anbieter aus gespeicherten Hermes-Messungen. Der Filter betrifft Messungen und Sitzungen. Für Werkzeugaufrufe gilt die zuletzt gemeldete API der Sitzung. Du brauchst keine API-Schlüssel.

![Lokale Agenten und erkannte Anbieter](../docs/integrations-de.png)

Auf **Live** und **Topologien** wählst du die Quelle direkt aus. **Alle Agenten** hebt die Einschränkung auf. **MCP** hat einen eigenen Filter für Codex und Hermes.

### Agenten live

Öffne **Live** direkt unter **Übersicht**, auf dem Handy an zweiter Stelle in der unteren Leiste. Für ein Lesezeichen ergänze die Dashboard-Adresse um `#live`. Die Zahl am Menüpunkt zeigt aktive Agenten in der aktuellen Auswahl an.

Neben der **Zeitachse** steht das **Protokoll**, auf schmalen Geräten darunter. Tippe dort auf **Protokoll**, um die Liste über die Grafik zu holen. Wähle einen Agenten oder ein Ereignis aus, um das Protokoll auf die zugehörige Sitzung zu begrenzen. **×** hebt die Auswahl auf. **Live-Ansicht anhalten** friert die Anzeige ein, während der Collector weiterarbeitet. Mit **Live-Ansicht fortsetzen** siehst du wieder den aktuellen Stand.

Die Ansicht umfasst die letzten 30 Minuten und zeigt, soweit gemeldet, Zeiten, Modell, Tokens und bis zu 24 Werkzeugmeldungen pro Sitzung. Chattexte, Argumente und Ausgaben bleiben privat. Das [Protokoll](../DATENQUELLEN.md#agenten-live) kann Lücken enthalten.

![Live-Seite mit Zeitachse und Protokoll, Beispieldaten](../docs/agents-de.png)

Der Browser fragt den Status auf **Live** und **Topologien** etwa alle 5 Sekunden ab, sonst alle 15 Sekunden. Bleibt die Collector-Meldung 20 Sekunden oder das letzte Sitzungsereignis 120 Sekunden aus, zählt die Sitzung nicht mehr als laufend. Das belegt keinen Abschluss. Für Codex-Werkzeugnamen, Hermes und Claude Code siehe [Collector einrichten](../COLLECTOR-SETUP.md#agenten-live).

#### Agententopologie

Öffne **Topologien** direkt unter **Live** oder auf dem Handy über **Graph**. Die Grafik gruppiert Sitzungen und Unteragenten lokal nach Quelle, im Mehrgerätebetrieb nach Gerät. Gestrichelte Linien führen zum letzten gemeldeten Werkzeug und bei Hermes zur zuletzt erfassten API.

Wähle einen Agenten oder ein Werkzeug aus, um den Pfad und die Messwerte zu sehen. Der Filter **Läuft** behält übergeordnete Sitzungen zur Orientierung bei. Fehlt der Hauptagent im Zeitfenster, erscheint der Unteragent direkt unter der Quelle bzw. dem Gerät. Gleiche Sitzungskennungen auf verschiedenen Geräten bleiben getrennt. Über Plus und Minus änderst du die Größe, über die Prozentanzeige setzt du die Ansicht zurück. Ziehe die freie Fläche oder wische auf dem Handy, um den Ausschnitt zu verschieben. Die Grafik nutzt zunächst die volle Breite. Über **Protokoll** blendest du die Meldungen dazu ein. Mit **In Live öffnen** wechselst du zur Zeitachse. Beim direkten Wechsel zwischen `#topologien` und `#live` bleiben Sitzungsauswahl, Filter und Pause erhalten.

![Topologie mit Beispieldaten](../docs/topology-de.png)

### Navigation und Anzeigen

Auf dem Desktop bleibt die Kopfzeile beim Scrollen sichtbar. „Abruf“ nennt die Uhrzeit des letzten erfolgreichen Datenabrufs im Browser. „Stand“ am Messring nennt die Zeit der tatsächlichen Messung. Im Mehrgerätebetrieb ist der Gerätefilter farblich hervorgehoben, wenn nur ein Gerät ausgewählt ist. Auf dem Handy führt „Verbrauch ↓“ neben dem heutigen Datum direkt zu den Diagrammen.

Unter „Einstellungen → Darstellung → Animationen“ kannst du die Bewegungen für diesen Browser abschalten. Die Voreinstellung „System“ beachtet die Einstellung für reduzierte Bewegung im Betriebssystem. Zahlen und Beschriftungen stehen sofort fest. Balken, Ringe und Kurven bauen sich beim Einblenden kurz auf. Bei einer Aktualisierung bleiben die Diagramme der Übersicht stehen und zeigen die geänderten Werte an.

Unter dem Wochenplan stehen die Gesamtwerte für Modelle, Hermes und MCP. Sie umfassen den gesamten erfassten Zeitraum und folgen im Mehrgerätebetrieb dem Gerätefilter. Die MCP-Zahl berücksichtigt deine Auswahl für deaktivierte Werkzeuge. Tippe auf die jeweilige Zahl für die Details.

„Hermes“ zeigt die erfassten Profile. Öffne eine Zeile für den Anbieter, den API-Host, die Modelle, die Aufgaben und die Tokenverteilung. Bei delegierten Aufgaben kannst du einzelne Subagenten über eine kurze lokale Kennung anwählen und über den Link im Detailbereich ihre MCP-Aufrufe öffnen.

„Alle Filter zurücksetzen“ löscht die MCP-Suche und zeigt wieder alle Quellen und Agenten. Die Einstellung für deaktivierte Werkzeuge bleibt erhalten. Unter „MCP-Nutzung“ kannst du nach Codex, Hermes, einem einzelnen Profil oder nach Subagenten filtern. Wähle einen Dienst für die Werkzeuge und ihre Nutzer. Die Suche berücksichtigt Dienst, Werkzeug und zugeordnetes Profil oder Projekt. „Deaktivierte Werkzeuge ausblenden“ wirkt auf die sichtbaren MCP-Summen. Der Browser merkt sich die Auswahl. Das Umschalten ändert keine Konfiguration der Agenten.

Öffne „Einstellungen → Netzwerk“ für die Netzfreigabe. Auf dem Handy liegen die Einstellungen unter „Mehr“. Die weiteren Bereiche sind „Anmeldung“, „Darstellung“, „Hinweise“ und „Datensicherung“. Auf der Passkey-Adresse führt der bisherige Einrichtungslink direkt zur Anmeldung.

Unter „Netzwerk“ zeigt der Punkt rechts oben die aktive Freigabe. Die Auswahl darunter ist zuerst ein Entwurf. Nach dem Ändern erscheinen die Auswirkungen und die Passwortbestätigung. „Verwerfen“ stellt die aktive Auswahl wieder her. Mehrere IP-Adressen können mit Kommas oder Zeilenumbrüchen getrennt werden. Weitere Hinweise enthält die [Anleitung zum Netzwerkzugriff](../INSTALLATION.md#netzwerkzugriff-auf-dem-mac-mini).

Unter „Modelle“ findest du die Rangliste für den gesamten erfassten Zeitraum. Sortiere nach Tokens, letzter Nutzung, aktiven Tagen oder Name. Ein Klick auf eine Zeile zeigt die Details. Wähle einen Monatsbalken für den Messwert oder „Alle“ für die Gesamtsumme. „Nur Chats“ blendet automatische Tätigkeiten aus.

Auf der Übersicht folgt „Verteilung → Modelle“ dem gewählten Zeitraum. „Modelle · Gesamt“ zeigt alle erfassten Monate zusammen. Diese Ansicht ist bei vorhandenen Modelldaten vorausgewählt. Der Browser merkt sich deine letzte Auswahl unter „Verteilung“. In „Modelle · Gesamt“ öffnet ein Klick auf einen Modellnamen dessen Details. Über „Weitere“ oder „Alle anzeigen“ erreichst du die vollständige Liste.

Die Übersicht startet mit dem heutigen Berliner Kalendertag. Ein Klick auf eine der vier Tokenzahlen ändert den Zeitraum. Bei einer Tagesauswahl mit mindestens fünf Messungen in der letzten aktiven Stunde zeigt das Diagramm diese Stunde minutengenau. Mit „Ganzer Tag“ kommst du zur Stundenansicht. Klicke auf einen Balken mit Messwerten, um diese Stunde in Minuten zu sehen. Per Tastatur erreichst du das Diagramm mit Tab. Die Pfeiltasten links und rechts wechseln den Balken. Pos1 und Ende springen zum ersten und letzten Wert. Die Eingabetaste öffnet eine gemessene Stunde. Ohne Markierung wechselt Escape von den Minuten zurück zum Tag. Das Ringdiagramm rechts verteilt den gesamten ausgewählten Zeitraum nach Projekten, Modellen, Sitzungstypen oder im Mehrgerätebetrieb nach Geräten. Der Filter gilt für die Verbrauchsdiagramme, Ranglisten, Projekte, Chats und die Kostenübersicht. Die vier Kennzahlen für heute, gestern, diese Woche und diesen Monat sowie der aktuelle Kontostand bleiben unabhängig davon sichtbar. Die Vergleichsperiode umfasst dieselbe Anzahl Kalendertage unmittelbar vor der Auswahl. Bei „Gesamt“ entfällt der Vergleich.

Markiere im Tokenverbrauch einen Abschnitt, indem du über mehrere Balken ziehst oder die Umschalttaste gedrückt hältst und die Pfeiltasten verwendest. Unter den Balken stehen die Tokensumme und, soweit berechenbar, die geschätzten API-Kosten. Ein Stern kennzeichnet Teilbeträge. Die Verteilung rechts gilt für die Markierung. „Modelle · Gesamt“ wechselt dabei vorübergehend auf „Modelle“.

Klicke auf ein Ringsegment oder drücke in der Legende die Leertaste, um den Anteil in den Balken zu sehen. Bei markiertem Zeitraum funktioniert das auch per Klick auf den Namen. Ein zweiter Klick auf das Segment hebt die Hervorhebung auf. Escape oder das × unter den Balken löscht die gesamte Auswahl. Die Markierung gilt nur für die zwei Diagramme.

- **Gerätefilter (Mehrgerätebetrieb).** Oben rechts den Gerätenamen auswählen. „Alle Geräte“ ist die Voreinstellung. Der Filter gilt für Projekte, Chats, Tokens und API-Vergleichskosten. Die Zeitvergleiche beziehen sich auf dieselbe Geräteauswahl. Kontingente, Wochenplan und eingetragene Rechnungen gelten für das Konto. Wähle für den direkten Vergleich „Alle Geräte“ und im Diagramm „Verteilung“ den Eintrag „Geräte“.
- **Kontingente.** Neben dem Tagesbudget stehen die gemeldeten Limits. Bei einem Pro-Tarif ohne aktuelles 5-Stunden-Fenster zeigt die Wochenkurve den gemessenen Verbrauch in den letzten fünf Stunden. Darunter stehen der tatsächliche Messzeitraum und gegebenenfalls das durchschnittliche Tempo. Gestrichelte Abschnitte überbrücken Lücken von mehr als 30 Minuten. Ein Klick öffnet den Ausschnitt im Wochenverlauf. Jeder Ring zeigt den freien Anteil des eigenen Fensters. Daneben stehen Verbrauch, Countdown, Zeitpunkt des Resets und Messzeit. Die Uhr läuft auf deinem Gerät. Neue Kontingentwerte kommen mit der Synchronisierung. Ein Strich bedeutet, dass ein aktueller Wert fehlt. Er bedeutet weder 0 noch 100 Prozent.
- **Limits und Resets.** Tippe auf einen Ring, um das gewählte Limit zuerst zu sehen. Die aktiven Kontingente stehen zuerst. Das Wochenlimit zeigt zusätzlich, wie viele Punkte im gemessenen Ausschnitt der letzten fünf Stunden verbraucht wurden. Unter „Frühere Limits“ kannst du die übrigen Fenster einblenden. Das Menü am Diagramm wechselt zwischen einem Fenster und dem gesamten Verlauf. Beim Wochenlimit zeigt „Letzte 5 Std.“ den Ausschnitt des aktuellen Wochenfensters mit der Änderung zwischen erster und letzter Messung. Diese Zahl gibt den Verbrauch in Wochenpunkten an. Das eigenständige 5-Stunden-Limit hat einen eigenen Zähler.
- **Globale Reset-Chance.** Die schmale Zeile über dem Wochenplan zeigt die Wahrscheinlichkeit eines Sonderresets innerhalb von 24 und 48 Stunden. Ein Klick öffnet den Bereich „Globale Sonderresets“. Über „Verlauf & Dienste“ siehst du die Meldungen und den Status je Dienst. Unter „News“ kannst du nach „Sonderresets“ filtern. Die Daten stammen von [codex-reset.com](https://codex-reset.com/). Dein persönlicher Reset bleibt am Wochenring ablesbar.
- **Verbrauch.** Wähle im Diagramm Eingabe, Ausgabe, Cache, Reasoning oder Kosten. Tippe auf Messpunkte für Details. Stunden mit demselben Berliner Uhrzeitlabel werden zusammengefasst, auch bei der Rückstellung auf Winterzeit. Auf schmalen Bildschirmen kannst du in der Heatmap die Tageshälfte wechseln.
- **Projekte.** Öffne „Zuordnung“, um Verzeichnisse umzubenennen, zu gruppieren oder auszublenden. Gleichnamige Ordner auf verschiedenen Geräten werden getrennt angezeigt. Weise den Verzeichnissen auf beiden Geräten ausdrücklich denselben Projektnamen zu, um sie gemeinsam auszuwerten. Über „Zuordnung“ bleiben ausgeblendete Verzeichnisse erreichbar. Die kurze Kennung bezeichnet die Kombination aus Gerät und gehashtem Pfad. Die letzte Sitzung hilft bei der Zuordnung, sofern sie im ausgewählten Zeitraum sichtbar ist.
- **Chats.** Durchsuche alle Sitzungstypen, filtere beispielsweise nach Benutzerchat oder Subagent und wähle über das Reglersymbol die sichtbaren Spalten. Eine Zeile öffnet die Details. Zugehörige Sitzungen lassen sich über die Verknüpfungen aufrufen, wenn dafür Messungen im Zeitraum vorliegen.
- **Kosten.** Die vier Tokenzahlen auf der Übersicht enthalten eine Schätzung in Euro. Ein Stern kennzeichnet Teilbeträge. Die Kostenseite startet im laufenden Kalendermonat. Der Kostenlink am Ende der Übersicht übernimmt den gewählten Zeitraum. Du kannst direkt zwischen dem laufenden Monat und dem Vormonat wechseln. In Euro erscheinen die geschätzten Modellkosten neben dem Vergleichswert von 100 € für einen Monat. Der Vergleich erzeugt keine Buchung.
- **Preise und Berechnung** zeigt die Standardpreise pro Million Tokens, Links zu den Modellseiten und den angenommenen Wechselkurs. Unter „Eigene Einträge“ lassen sich Preise für exakt benannte Modelle, Wechselkurse und Rechnungen verwalten. Eigene Preise und Kurse gelten ab dem angegebenen Datum. Die Schätzung umfasst die erfassten Codex-Messungen und lässt Hermes, externe Werkzeuge und Steuern außen vor. Weitere Einzelheiten stehen in [ANALYSEN.md](../ANALYSEN.md#api-vergleich).
- **Hinweise.** Die Glocke öffnet die internen Benachrichtigungen. Ein Klick wechselt den Lesestatus. Die Einstellungen erlauben das Deaktivieren einzelner Typen. News und Glocke teilen sich den Lesestatus.
- **News.** „Im Fokus“ zeigt relevante Meldungen der letzten 30 Tage, der Zähler nur neue ungelesene Meldungen der letzten sieben Tage. „Alle“ enthält auch ältere Meldungen, Hintergrundberichte und Vorabversionen. Die Suche sowie die Auswahl eines Themas oder einer Quelle durchsuchen das gesamte lokale Archiv. Der Filter „Ungelesen“ gilt für die aktuelle Auswahl.
- **Lesestatus.** Der Punkt kennzeichnet eine ungelesene Meldung. Ein Klick auf den Punkt oder das Häkchen wechselt den Lesestatus. Der Titel öffnet die Originalquelle und markiert die Meldung als gelesen. Die Sammelaktion gilt für alle Treffer des aktuellen Filters, auch für noch nicht eingeblendete. „Rückgängig“ stellt die zuletzt als gelesen markierten Treffer wieder her. „Deine Nutzung“ führt zur lokalen Statistik des genannten Modells.
- **Geräte (Mehrgerätebetrieb).** Je Gerät siehst du den letzten Kontakt, die Anzahl der Projekte und Chats mit Messwerten sowie die Tokens von heute. „Projekte ansehen“ wählt dieses Gerät und den gesamten Zeitraum. Unter „Sync-Details“ kannst du die importierten Daten prüfen und den Gerätezugang widerrufen. Bisherige Messwerte bleiben erhalten. Für Einzelheiten zur Kopplung siehe [COLLECTOR-SETUP.md](../COLLECTOR-SETUP.md).
- **Passkeys.** In den Einstellungen einen Passkey für den gemeinsamen Monitor-Zugang erstellen. Nach einer frischen Passwortanmeldung genügt ein Klick mit Bestätigung im Passwortmanager. Nach fünf Minuten und bei einer Passkey-Sitzung ist zur Einrichtung wieder das Passwort erforderlich. Eine Anleitung steht unter [Installation](../INSTALLATION.md#passkey-für-den-gemeinsamen-zugang).
- **Einstellungen.** Sprache, Darstellung und Tabellenspalten bleiben im jeweiligen Browser. Die übrigen Einstellungen gelten serverweit. Ein JSON-Export enthält die gespeicherten Zuordnungen, Kosten und Lesestände. Für eine vollständige Wiederherstellung wird ein Datenbankbackup benötigt.

Der Name „Codex Monitor“ führt zur Übersicht. Bei sichtbarem Dashboard fragt die Oberfläche den Server ungefähr einmal pro Minute nach neuen Verbrauchsdaten. Die letzte Synchronisierung bezeichnet die jüngste Übertragung eines aktiven Geräts. Kontingentmessungen und Nachrichten können einen älteren Stand haben.

## PWA

Die Anwendung enthält ein Manifest, lokale Symbole und einen Service Worker. Nach Einrichtung eines vertrauenswürdigen HTTPS-Zugangs lässt sich das Dashboard über die Installationsfunktion eines unterstützten Browsers zum Startbildschirm hinzufügen. Auf dem iPhone in Safari „Teilen“ und „Zum Home-Bildschirm“ verwenden. Die Web-App benötigt eine Verbindung zum Monitor. Der Service Worker speichert keine Statistikdaten und zeigt bei fehlender Verbindung einen Hinweis. Interne Meldungen setzen keine Browserfreigabe voraus. Ein Push-Dienst ist nicht eingerichtet.

## Build

Im Ordner `ui` mit Node.js 22.23.1 und npm 10.9.8 geprüft.

```sh
npm ci
npm run check
npm run build
```

Danach enthält `dist/` die statischen Dateien für das Docker-Image. Für den laufenden Betrieb ist kein Node.js erforderlich. React, ECharts, Lucide und die mit Tailwind erzeugten Styles liegen lokal im Build. Der Vite-Entwicklungsserver dient allein der Frontend-Entwicklung. Die vollständige Anwendung läuft unter der gemeinsamen HTTPS-Adresse des FastAPI-Servers.

## Codeübersicht

- `src/main.tsx` verwaltet Anmeldung, Seitenwechsel, Zeiträume und Aktualisierungen.
- `src/data.ts` definiert die Schnittstellentypen und Berechnungen für Anzeige und Gruppierung.
- `src/charts.tsx` enthält Verbrauchsdiagramme, Kontingentanzeigen und Heatmap.
- `src/browse.tsx` enthält Tabellen, Detailansichten und Projektkorrekturen.
- `src/admin.tsx` verwaltet Kosten, Geräte und Einstellungen. `src/News.tsx` enthält den Nachrichtenbereich.
- `src/style.css` enthält Layout und responsive Regeln.
- `src/Themes.tsx` steuert die Vorschauen, den Systemmodus und die lokale Speicherung. `src/ThemeEditor.tsx` und `src/themeColors.ts` verwalten Entwurf, Farbwahl und Kontrast. `src/themes.css` definiert die Farben für Oberfläche und Diagramme.

## Tagesplanung

Die erste Zahl zeigt den Spielraum für heute oder die bereits erreichte Überschreitung. Ein Punkt entspricht einem Prozent des Wochenlimits. Der Strich im Balken markiert das Tagesziel. Der schraffierte Teil zeigt den Verbrauch über Plan. Daneben zeigen die beiden Skalen die jeweils letzten gültigen Kontingentstände. Die Tagesplanung ist eine Empfehlung.

- **Wochenplan** zeigt die noch nutzbaren Punkte pro Tag und den angestrebten gesamten Wochenverbrauch am Tagesende. Am Resettag gilt das Ziel bis zum ausgewiesenen Zeitpunkt. Wähle einen Tag, um eine Pause einzuplanen oder wieder aufzuheben. Die Änderung wird sofort gespeichert. „Rückgängig“ stellt die vorherige Planung wieder her, solange die letzte Änderung noch in der Ansicht vorliegt.
- Über die **Uhr am Tag** kannst du die Pausendauer in 15-Minuten-Schritten ändern. Die Vorschau zeigt sofort, wie sich das heutige Budget und die Verteilung der Woche ändern. „Übernehmen“ speichert die Änderung für dieses Datum. Mit „Abbrechen“ oder Escape verwirfst du den Entwurf. Für pausierte Tage und Pausen mit festen Uhrzeiten öffnet sich die ausführliche Planung direkt am gewählten Datum.
- **Auszeiten** öffnet die Planung für einzelne Stunden. In der oberen Reihe kannst du die nächsten sieben Tage direkt anwählen. Der Strich unter dem Datum zeigt den Anteil der Pause am Tag. Ein Klick auf ein Datum wechselt zur Einzelplanung. Wähle das Datum und unter „Gültig für“ den einzelnen Tag, den Wochentag oder jeden Tag. Unter „Dauer“ stellst du die Zeit ohne Codex in 15-Minuten-Schritten ein. Bei zwölf Stunden Pause zählt der Tag halb so viel wie ein voller Nutzungstag. „Von / bis“ berücksichtigt stattdessen die tatsächliche Überschneidung mit dem Limitfenster. Eine Nachtpause von 22 bis 6 Uhr betrifft am gewählten Datum die Stunden von 0 bis 6 und von 22 bis 24 Uhr.
- Die **Vorschau** zeigt die Verteilung vor dem Speichern. Du kannst im selben Entwurf mehrere Termine bearbeiten. Eine Datumsregel hat Vorrang vor dem Wochentag, dieser vor der täglichen Vorgabe. „0 h“ hebt eine allgemeinere Pause für die Auswahl auf. „Regel entfernen“ stellt den allgemeineren Wert wieder her. Ein ausgeschalteter Kalendertag bleibt frei, bis du „Tag aktivieren“ wählst. Auszeiten ändern die Empfehlungen im Monitor. Codex bleibt jederzeit nutzbar.
- **Kalender** lässt dich Wochentage und einzelne Datumsabweichungen kombinieren. „Mo – Fr“ und „Jeden Tag“ ändern die Regel, eingerahmte Termine behalten Vorrang. „Ausnahmen löschen“ entfernt die Einzeltermine im Entwurf. Die Vorschau zeigt die Auswirkung vor dem Speichern. „Abbrechen“ verwirft den Entwurf.
- **Kalender → Budget & Reserve** zeigt eine Balkenvorschau der geplanten Tagesreste. Du kannst bis zu 30 % des gesamten Wochenlimits zurücklegen. „Gleichmäßig“ verteilt das Budget nach nutzbarer Zeit. „Mehr am Anfang“ oder „Mehr am Ende“ gewichtet zusätzlich die Position im Wochenfenster. Beide Kalenderansichten teilen denselben Entwurf. Die Änderung gilt erst nach dem Speichern.
- **Simulieren** zeigt, was zusätzlicher Verbrauch heute für die verbleibenden Tage bedeutet. Schieberegler und Schnellwahl beeinflussen ausschließlich die Vorschau. „Stopp für heute“ berechnet die Verteilung mit null weiterem Verbrauch. Beim Schließen gilt wieder die gespeicherte Planung.
- **Planverlauf** zeigt die gemessene Nutzung und die gestrichelte Verteilung bis zum Reset. Tippe auf die Kurve, um Messwerte und Tagesziele abzufragen. In einer Simulation erscheint sie automatisch.
- **Zeitfilter** verändern nur historische Auswertungen. Der Tagesplan folgt der Berliner Zeit und dem zuletzt gemessenen Wochenlimit.

## Messskalen und App-Symbol

Messringe und App-Symbol stammen aus einer lokalen Blender-Szene. Die Anwendung lädt die passende Skala für das helle oder dunkle Farbschema. Der Browser zeichnet den farbigen Bogen und die Zahlen aus den tatsächlichen Messungen. Für den normalen Betrieb ist Blender entbehrlich. Bei Bedarf im Projektordner mit Blender 5.3 neu erzeugen.

    blender --background --factory-startup --threads 4 --python-exit-code 1 --python design/dial.py

Die Übersicht liegt in src/Overview.tsx, die Planungsansicht in src/Planner.tsx und die Verteilung in src/plan.ts. Die Layoutregeln in src/minimal.css, src/flow.css, src/studio.css und src/layout.css ergänzen die allgemeinen Stile.

In src/motion.ts stehen die Bewegungspräferenz und die Sichtbarkeitsprüfung. Die SVG-Geometrie der Messringe muss beim Ändern der Blender-Skala zum inneren Radius passen.
