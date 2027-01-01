Deutsch · [English](ANALYSEN.en.md)

# Berechnungen und Datenqualität · 0.1.0

## Was die Zahlen bedeuten

Die Tokenstatistik summiert die vom Collector ermittelten Differenzen für sichtbare Projekte. Kontingentstände kommen separat vom Konto. Auch wenn ein Projekt ausgeblendet wird, gilt das gemeldete Limit weiterhin für das ganze Konto und alle Geräte.

Für Heute, Gestern, Woche ab Montag und Monat gelten Berliner Kalendergrenzen. Ein Tag der Zeitumstellung kann 23 oder 25 Stunden haben. Ohne Messwerte bleibt der Wert unbekannt. Bei Lücken ist eine Summe nur der erfasste Anteil. Ein neuer Collector kann frühere Ereignisse nachliefern.

## Modelle über den gesamten Zeitraum

Für „Modelle“ werden die gemessenen Tokenzuwächse aller sichtbaren, synchronisierten Projekte bis zur aktuellen Zeit zusammengezählt. Die Datumsauswahl der Übersicht schränkt diese Auswertung nicht ein. Der Quellenfilter und die Projektzuordnungen gelten weiterhin. Die Historie beginnt mit der ersten verfügbaren positiven Messung. Monate ohne Messungen sind im Diagramm als graue Punkte gekennzeichnet.

„Alle Aktivitäten“ umfasst auch automatische Prüfungen, Subagenten und Systemsitzungen. „Nur Chats“ berücksichtigt ausschließlich als Benutzerchat erfasste Messungen. Die Rangliste verwendet die gemeldeten Modellkennungen. Messungen ohne Kennung erscheinen unter „Unbekannt“ und fließen in die Tokenanteile ein. Die Anzahl der Modelle umfasst nur bekannte Kennungen.

Jeder Berliner Kalendertag, jede Sitzung und jedes Projekt zählt pro Modell einmal. Wechselt eine Sitzung das Modell, kann sie in mehreren Zeilen erscheinen. In der Gesamtansicht zählt sie einmal. Cache ist in der Eingabe enthalten, Reasoning in der Ausgabe. Fehlt bei mindestens einer Messung ein Teilwert, zeigt die betreffende Summe einen Strich. Die Anteile beziehen sich auf Tokens und erlauben keinen Rückschluss auf das verbleibende Kontingent.

## API-Vergleich

Der Monitor berechnet einen Vergleich mit den [Standardtarifen von OpenAI](https://developers.openai.com/api/docs/pricing/). Die lokale Preisliste in `api_prices.py` hat den Stand 31.12.2026. Sie bewertet auch ältere Messungen zu diesen Beispielpreisen. „Preise und Berechnung“ verlinkt für jede Zeile die jeweilige Modellseite. Die Umrechnung verwendet den [EZB-Referenzkurs vom 30.12.2026](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html) von 1,0597 USD pro EUR. Der Monitor teilt USD durch diesen Wert. Ein automatischer Preis- oder Kursabruf erfolgt nicht.

Pro Messung hat der letzte eigene Preis für den exakten Modellnamen mit Gültigkeit am oder vor dem Berliner Messtag Vorrang. Ein eigener Preis ist ein linearer Tarif für alle Kontextlängen. Eigene Kurse in EUR pro USD gelten unabhängig davon ab dem angegebenen Tag. Der EZB-Beispielkurs greift nur für Modelle der hinterlegten Preisliste. Unbekannte Modelle ohne eigenen Preis, fehlende Tokenangaben und unzulässige Kombinationen bleiben unbewertet. Die Abdeckung gibt den Anteil der berechenbaren Tokens am Gesamtverbrauch des gewählten Zeitraums an.

Bei den hinterlegten Standardtarifen außer GPT-5.1-Codex behandelt der Monitor eine Messung mit über 272.000 Eingabetokens einschließlich Cache als lange Anfrage. Dann werden die Eingabe- und Cachepreise verdoppelt und der Ausgabepreis mit 1,5 multipliziert. Die Annahme einer Anfrage je Messung ist näherungsweise. Der Monitor kennt weder exakte Abrechnungsgrenzen noch Ausführungsstufe und Cache-Laufzeit. Für getrennt gemeldete Schreibvorgänge wird, sofern verfügbar, der kurze Schreibtarif verwendet. Sondertarife, Hermes, Werkzeugaufrufe und Steuern sind nicht eingerechnet.

Der Monatsvergleich stellt die Schätzung einem Referenzbetrag von 100 € für einen Kalendermonat gegenüber. Für den laufenden Monat zählt nur die bisher erfasste Nutzung. Bei unvollständiger Abdeckung kann der Betrag höher ausfallen. Die Referenz wird weder als Zahlung verbucht noch zur Schätzung addiert. Reale Rechnungen lassen sich getrennt erfassen.

    Vergleich = ((Eingabe − Cache − Cache-Schreiben) × Eingabepreis
                + Cache × Cachepreis
                + Cache-Schreiben × Schreibpreis
                + Ausgabe × Ausgabepreis) / 1 000 000

Reasoning zählt bereits zur Ausgabe. Bei positiver separat gemeldeter Schreibmenge wird nur mit explizitem Schreibpreis gerechnet. Das setzt voraus, dass die Schreibmenge ein vom Cache-Lesen getrennter Anteil der Eingabe ist. In der geprüften Stichprobe gab es keine positiven Schreibmengen. Fehlt dieses optionale Feld, wird kein gesonderter Schreibvorgang bepreist. Bei widersprüchlichen Mengen entfällt der Vergleich. Rechenoperationen erfolgen dezimal vor der Ausgabe als JSON-Zahl.

## Limits und Prognose

Pro Konto und Fensterschlüssel gilt der letzte beobachtete Stand. Gleichzeitige Meldungen mehrerer Geräte werden einmal berücksichtigt. Eine einzelne Installation setzt ein gemeinsames Codex-Konto voraus.

Ein vermuteter Reset erfordert sinkende Nutzung und eine um mehr als 60 Sekunden nach hinten verschobene Reset-Zeit bei gleichem Plan und gleicher Fensterlänge. Die Toleranz fängt geringe Zeitabweichungen der Protokolle ab. Liegt die neue Messung mehr als eine Minute vor dem bisherigen Termin und beträgt der Verbrauch höchstens fünf Prozent, wird sie als möglicher vorzeitiger Reset gekennzeichnet. Die Historie datiert die Beobachtung. Offline-Zeiten können mehrere Fenster überspringen, ein exakter Reset-Zeitpunkt lässt sich daraus nicht ableiten. News bestätigen keinen persönlichen Reset.

Die lineare Prognose benötigt pro Fenster mindestens sechs zeitlich verschiedene Beobachtungen, vier verschiedene Prozentstände und mindestens ein Fünftel der Fensterdauer, mindestens aber eine Stunde. Die aktuelle Reihe muss einen konsistenten Plan und Reset-Termin sowie nicht sinkende Messwerte besitzen. Der letzte Stand darf höchstens ein Zehntel der Fensterdauer und höchstens eine Stunde alt sein. Nach Ablauf oder bei vollständiger Ausschöpfung entfällt die Hochrechnung.

- Durchschnitt pro Stunde entspricht der Differenz der gemeldeten Prozentpunkte geteilt durch die verstrichenen Stunden. Der Tageswert ist das 24-Fache.
- Tagesbudget entspricht dem Rest in Prozentpunkten geteilt durch die verbleibenden 24-Stunden-Intervalle. Bei weniger als einem Tag bleibt höchstens der Rest verfügbar.
- Risiko vergleicht den hochgerechneten Verbrauch bis zum Reset mit dem gemeldeten Rest. Ab 100 % gilt „Hoch“, ab 80 % „Erhöht“, darunter „Gering“. Das ist eine Heuristik bei unverändertem Tempo. Nur bei hohem Risiko wird ein Erschöpfungszeitpunkt berechnet.

## Hinweise und öffentliche Meldungen

Interne Hinweise werden beim Datenabruf neu berechnet. Schwellen von 50, 75, 90, 95 und 100 % gelten pro laufendem Fenster. Hinweise auf bevorstehende Resets beginnen 30 Minuten vor dem gemeldeten Termin. Beobachtete Resets und ungelesene relevante News bleiben sieben Tage im Hinweisbereich. Ein hoher Verbrauch setzt mindestens sieben erfasste Tage in den letzten 28 Tagen voraus und mehr als das Doppelte ihres Medians am heutigen Tag. Eine Stunde ohne erfolgreichen Kontakt eines zuvor synchronisierten Geräts löst einen Hinweis aus. Das kann ebenso ein ausgeschaltetes Notebook bedeuten. Lese-, Format- und Live-Fehler stammen aus dem letzten Collector-Bericht.

Der Server ruft feste öffentliche Seiten über HTTPS ab. Beim Abruf erfahren die Anbieter die ausgehende IP-Adresse und die Monitor-Version. Es werden keine lokalen Auswertungsergebnisse, Kontoangaben oder Chatdaten mitgeschickt. Informationstexte sind gekürzte Originalauszüge und können englisch sein.

| Quelle | Format |
| --- | --- |
| [ChatGPT & Codex Changelog](https://learn.chatgpt.com/docs/changelog/rss.xml) | RSS |
| [GitHub Releases](https://github.com/openai/codex/releases.atom) | Atom |
| [OpenAI Status](https://status.openai.com/history.rss) | RSS |
| [OpenAI Help Center](https://help.openai.com/en/articles/9624314-model-release-notes) | Model Release Notes, HTML |
| [OpenAI News](https://openai.com/news/rss.xml) | RSS, thematisch gefiltert |

Der Server versucht den Abruf stündlich, wählt pro Quelle höchstens 20 aktuelle Einträge aus und bewahrt die letzten 400 Meldungen gemeinsam auf. Bleibt ein Abruf erfolglos, bleiben frühere Meldungen verfügbar. Die lokale Einordnung berücksichtigt Quelle, Titel und den gespeicherten Kurztext. Sie wird auch auf das Archiv angewendet. Stabile Codex-Versionen, produktbezogene Ankündigungen und Hinweise auf Änderungen bei Modellen, Kontingenten oder Preisen erscheinen bevorzugt. Liegen für eine stabile CLI-Version Meldungen auf GitHub und im Changelog vor, erhält der Changelog im Fokus Vorrang. Vorabversionen, als behoben gemeldete Störungen und Hintergrundberichte bleiben im Archiv. Die Suche und die Erkennung von Modellnamen laufen lokal. Der Link zur Statistik berücksichtigt die gewählte Gerätequelle. Es kann Fehlzuordnungen und übersehene Nachrichten geben. Vor allem die HTML-Struktur im Help Center kann sich ändern. Die Originalquelle ist maßgeblich.

### Globale Reset-Meldungen

Der [öffentliche Verlauf von codex-reset.com](https://codex-reset.com/timeline/) wird separat geprüft. Für eine globale Reset-Meldung müssen die Felder `group=reset`, `announcement_state=announced`, `confirmed=true` und `banked_grant=false` zusammenpassen. Vorschauen und Guthabenmeldungen bleiben außen vor. Ein aktiver Hinweis allein genügt ebenfalls nicht. Die letzte Guthabenzuteilung wird anhand des Felds `banked_grant` separat ausgewiesen.

Unter „News → Sonderresets“ erscheinen aus den letzten sieben Tagen bis zu drei bestätigte globale Meldungen und die jüngste Guthabenmeldung. Ein interner Hinweis erscheint für höchstens 24 Stunden, wenn der letzte Reset-Zeitpunkt aus der frischen Prognose mit dem jüngsten bestätigten Eintrag im frischen Verlauf übereinstimmt. Die Meldung und der Hinweis teilen sich den Lesestatus. Unter „Einstellungen“ lässt sich der Hinweis „Globaler Sonderreset gemeldet“ einzeln abschalten.

Die Prozentangaben stammen von der Quelle. Sie ändern weder den gemessenen Kontostand noch die Reichweite, die Tagesverteilung oder den persönlichen Reset-Termin. Ein seit der Meldung beobachteter Wochenreset wird anhand der lokalen Messregeln gesondert angezeigt. Ein zeitlicher Zusammenhang allein belegt keine Ursache.

## Tests

Im Projektordner mit Python 3.11 oder neuer und lokaler Zeitzonendatenbank ausführen.

    python3 -m unittest discover -s tests -p test_analytics.py -v

Die Tests nutzen ausschließlich isolierte Testdaten und benötigen weder Netzwerk noch Datenbank. Die produktive Anwendung lädt diese Testdaten nie.

## Kalenderbasierte Tagesplanung

Die Übersicht verwendet den zuletzt gemeldeten Stand von codex/10080 und den zugehörigen Reset. Ohne gültigen Wochenstand bleibt der Kalender bedienbar, die Schätzung entfällt. Geplant wird in Prozentpunkten des gesamten Wochenkontingents. Das in der API vorhandene Feld forecasts.budget ist ein rein zeitlicher Vergleichswert und für die kalenderbasierte Anzeige ohne Bedeutung.

Alle Wochentage sind zunächst aktiv. Ausnahmen im Format JJJJ-MM-TT überschreiben die Wochenregel. Der Plan ist Teil der serverseitigen Einstellungen und wird mit der Datenbank gesichert. Ganztägige Nutzungstage haben Gewicht 1, ausgeschlossene Gewicht 0. Für Tage am Anfang und Ende eines Fensters gilt der Zeitanteil innerhalb der sieben Tage. Berliner Tagesgrenzen berücksichtigen auch Zeitumstellungen. Solange heute noch nutzbare Zeit verbleibt, werden für das Tagesziel auch die bereits vergangenen Stunden eingeplant. Endet die letzte Nutzungszeit, wird der Rest auf die Folgetage verteilt.

Unter „Auszeiten“ kannst du die nutzbare Zeit für ein Datum, einen Wochentag oder täglich reduzieren. Das Datum hat die höchste Priorität. Pausen werden nicht addiert. Ein ganztägig deaktivierter Kalendertag hat immer Gewicht 0.

- **Dauer** multipliziert den Zeitanteil im Limitfenster mit dem nutzbaren Anteil am Tag. Zwölf Stunden Pause bedeuten Gewicht 0,5 bei einem vollständigen Tag und 0,25 bei einem Reset um 12 Uhr an einem gewöhnlichen Tag. Der gleiche relative Abschlag auf alle Tage ändert die prozentuale Verteilung untereinander nicht.
- **Von / bis** zieht genau die erfasste Pausenzeit innerhalb des Limitfensters ab. Bei einem Reset um 12 Uhr und einer Pause von 9 bis 13 Uhr bleiben auf einem gewöhnlichen Resettag neun von 24 Stunden. Eine Nachtpause belegt den frühen und den späten Abschnitt desselben Kalenderdatums. Bei der Zeitumstellung zählt eine wiederholte Uhrzeit zweimal und eine übersprungene gar nicht.
- Die **Vorschau** zeigt für heute nur die noch nutzbare Zeit ab jetzt. Bei freier Dauer ist dies eine anteilige Schätzung. Feste Stunden beziehen sich auf Europe/Berlin. Die Zeit beeinflusst ausschließlich die Budgetplanung.

Für den heutigen Verbrauch gilt die Differenz zum letzten Wert vor Mitternacht im selben Limitfenster und Tarif. Bei Beginn des Fensters heute gilt als Ausgangswert 0. Als Näherung gilt nur ein Stand aus der letzten Stunde vor Berliner Mitternacht. Bei einem fehlenden oder widersprüchlichen Ausgangswert wird nur das gemessene Restkontingent verteilt und die Empfehlung als vorläufig ausgewiesen.

Vor der Verteilung wird die Reserve abgezogen. Bei 73 freien Prozentpunkten und 10 % Reserve stehen 63 Punkte für den Plan zur Verfügung. Die Reserve ist höchstens so groß wie der tatsächliche Rest. Die Kontomessung bleibt unverändert. Im Folgenden bezeichnet „Rest“ den verplanbaren Anteil.

1. Zum Rest den heutigen erfassten Verbrauch addieren und nach dem Gewicht des heutigen Tages im Verhältnis zu allen aktiven Tagen bis zum Reset aufteilen.
2. Vom heutigen Ziel den bereits verbrauchten Betrag abziehen, mindestens 0 und höchstens den verbleibenden Wochenrest einplanen.
3. Den übrigen Rest nach den Gewichten der zukünftigen aktiven Tage verteilen. Bei bereits überschrittenem Tagesziel wird das künftige Budget entsprechend kleiner. Ohne aktive Tage bleibt das Kontingent unverplant.
4. Zum Wochenverbrauch nacheinander die Tagesreste addieren, um den empfohlenen Wochenstand am jeweiligen Tagesende zu erhalten. Nur die Anzeige rundet auf zwei Nachkommastellen.

Standardmäßig gilt die gleichmäßige Aufteilung nach Zeitanteilen. Für die beiden zusätzlichen Verteilungen ist p die relative Lage der Mitte des jeweiligen Tagesabschnitts im Limitfenster von 0 bis 1. Bei „Mehr am Anfang“ wird das Zeitgewicht mit 1,5 − p multipliziert, bei „Mehr am Ende“ mit 0,5 + p. Die Verteilung wird auf die Summe der verbleibenden aktiven Gewichte normiert. Der Plan verwendet die eingestellten Auszeiten und benötigt weder eine Tokenumrechnung noch externe KI. Kürzere oder modellspezifische Limits können unabhängig davon früher greifen.

## Simulation und Planverlauf

Die Simulation ersetzt den heute noch eingeplanten Betrag durch eine frei gewählte zusätzliche Nutzung. Dieser Betrag kann höchstens dem gemessenen Rest entsprechen. Das nach Abzug der Reserve verbleibende Kontingent wird nach denselben Tagesgewichten auf die aktiven Folgetage verteilt. Ein simulierter Verbrauch innerhalb der Reserve wird ausdrücklich angezeigt. Pausen nehmen keinen Anteil auf. Fehlen weitere aktive Tage, bleibt der Rest unverplant. Mit dem Schließen verschwindet die Vorschau. Sie erzeugt keine Messwerte, schreibt keine Einstellungen und verändert keine Daten in Codex.

Die Kurve zeigt nur Messungen mit passendem Tarif und Reset im aktuellen Siebentagefenster. Die gestrichelte Verbindung zwischen Tagesendständen ist ein Plan. Sie sagt keine tatsächliche Nutzung innerhalb eines Tages vorher. Tage ohne Messungen sind im Tokenverlauf leer. Die Interaktion mit dem Diagramm zeigt, ob Daten verfügbar sind.

## Zwei Kontingente auf der Übersicht

Die Anzeige trennt `codex/300` und `codex/10080` nach ihrem Schlüssel. Modellkontingente bleiben separat. Die Skala zeigt je Fenster 100 abzüglich des gemeldeten Verbrauchs in Prozent. Ein fehlender Reset oder ein abgelaufenes Fenster verhindert die Anzeige als aktueller Wert. Der nächste gemeldete gültige Stand aktiviert die zugehörige Skala wieder. Messungen älter als 30 Minuten beim kurzen Fenster bzw. eine Stunde beim Wochenfenster tragen den Hinweis „Älterer Stand“. Ein genau laufender Countdown gibt keine Auskunft über die Aktualität des Verbrauchs.

In der Detailansicht umfasst „Letzte 5 Std.“ beim Wochenlimit nur Messungen der letzten 18.000 Sekunden im selben Wochenfenster mit passendem Tarif. Ein Wechsel des Resets begrenzt den Ausschnitt. Die Differenz in Prozentpunkten verwendet die erste und letzte Messung im Ausschnitt, jeweils mit Zeitangabe. Bei weniger als zwei Messzeitpunkten entfällt die Differenz. Der Monitor rechnet keine Wochenpunkte oder Tokens in eine 5-Stunden-Quote um.


## Kurve und Reichweite

Bei Pro ohne aktuelles 300-Minuten-Fenster zeigt die Startseite den gleichen Ausschnitt der Wochenmessungen. Ein positiver Unterschied ist zusätzlicher Wochenverbrauch. Eine Korrektur innerhalb des Fensters lässt die früheren Punkte sichtbar. Fällt der Endstand unter den Anfangsstand, bleibt die Differenz offen. Ab 30 Minuten Messzeit erscheint der Durchschnitt über den angezeigten Zeitraum.

Die Reichweite basiert nur auf der letzten zusammenhängenden Messreihe. Ein Rückgang oder eine Lücke über 30 Minuten beginnt eine neue Reihe. Es müssen mindestens sechs Messungen über mindestens 30 Minuten vorliegen. Die letzte darf höchstens 15 Minuten alt sein. Bei einem Anstieg um mindestens zwei Punkte und positivem Rest wird der Wochenrest durch die Punkte pro Stunde geteilt. Die Schätzung erscheint nur, wenn der Rest bei diesem Tempo vor dem Reset aufgebraucht wäre.

## Zwei Macs und ein Konto

Im [Mehrgerätebetrieb](INSTALLATION.md#mehrere-rechner) verwendet der Import die gemeinsame Ereignis-ID zur Deduplizierung. Bei identischen Kopien zählt der erste meldende Mac. Für die Zuordnung eines Ordners verwendet der Server die Gerätekennung und die vorhandene Pfadkennung. Frühere Zuordnungen ohne Gerätebezug bleiben als Rückfall erhalten. Der Gerätefilter grenzt auch die Vergleichsperiode ein. Die Kontingentmessungen werden unabhängig vom Gerätefilter ausgewertet. Für mehrere getrennte Codex-Konten ist diese Installation nicht ausgelegt.

## Hermes-Nutzung

Die API-Summe enthält die Aufrufe von Hauptagenten, Subagenten und Hilfsaufgaben wie Hintergrundprüfungen, Vorschlägen und Freigaben. Die Daten stammen aus den Modellzählern der jeweiligen Sitzung. Der Sitzungszähler wird nicht zusätzlich summiert. Ein Werkzeugaufruf hat keine feste Entsprechung zu einem Modellaufruf.

Gemäß der lokalen Hermes-Zählweise werden Eingabe ohne Cache, Cache-Lesen, Cache-Schreiben und Ausgabe addiert. Reasoning ist ein Teil der Ausgabe. Hermes-Werte fließen weder in die Codex-Tokenstatistik noch in deren Kontingentberechnung ein. Die verfügbaren Messungen enthalten keine verlässlichen Rechnungsbeträge. Die Zähler geben den gesamten lokal vorhandenen Zeitraum wieder. Aus dem ersten und letzten Zeitpunkt lässt sich kein belastbarer Tagesverlauf einer mehrtägigen Sitzung ableiten.

Die MCP-Tabelle zählt eindeutige benannte Werkzeuge pro Dienst. Unbekannte Werkzeugnamen bleiben in der Aufrufsumme. Bei ausgeblendeten Werkzeugen entfallen auch deren Aufrufe aus den angezeigten Summen. Ein fehlender Erfolgsstatus ist keine Bestätigung eines fehlerfreien Aufrufs.
