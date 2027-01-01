Deutsch · [English](VERGLEICH.en.md)

# Vorbilder für den Codex Monitor

Die Tabellen vergleichen öffentlich dokumentierte Funktionen. Der Codex Monitor ist eigenständig und setzt keines der genannten Programme voraus.

## Bereits im Codex Monitor verfügbar

| Projekt | Idee aus der Referenz | Umsetzung im Codex Monitor |
| --- | --- | --- |
| [CodexBar](https://github.com/steipete/CodexBar/blob/main/docs/ui.md) | Verbrauchstempo und Reset für jedes Zeitfenster getrennt zeigen. | Der Wochenring zeigt Rest und Reset. Bei Pro ohne aktives 5-Stunden-Limit zeigt die kleine Kurve daneben die Änderung des Wochenverbrauchs in den letzten fünf Stunden. Ein gemeldetes 5-Stunden-Limit hat Vorrang. |
| [Codex Quota Calendar](https://github.com/hooosberg/CodexQuotaCalendar) | Tagesziel und voraussichtliche Reichweite verbinden. | Die Übersicht zeigt die Abweichung vom Tagesziel. Eine Reichweite erscheint nur, wenn genügend aktuelle Messungen auf eine Erschöpfung vor dem Reset hindeuten. |
| [Codex Radar](https://github.com/WineChord/codex-radar/blob/main/README.en.md) | Das Verbrauchstempo planen und eine Reserve vorsehen. | Unter **Kalender → Budget & Reserve** kannst du 0 bis 30 % zurücklegen und drei Verteilungen ausprobieren. Die Balken zeigen die Folgen vor dem Speichern. |
| [Budget Codex](https://github.com/Webn-Benjamin/codex-budget-widget) | Das Restbudget nach Arbeitstagen und der genauen Reset-Zeit verteilen. | Die nutzbaren Stunden bis zum Reset bestimmen das Gewicht jedes Tages. Die Vorschau zeigt den nächsten aktiven Tag, auch nach mehreren Pausentagen. Fehlt der Ausgangswert am Tagesbeginn, bleibt die Empfehlung vorläufig. |
| [TokenBar](https://github.com/wuruoye/TokenBar) | Mehrere Geräte mit eigener Kennung in einer gemeinsamen Aktivitätsansicht vergleichen. | Im Seitenkopf wählst du einen Mac oder alle Geräte. Die Kontingente und der Wochenplan gelten weiterhin für das gesamte Konto. |
| [Codex Monitor von Zejzz](https://github.com/Zejzz/codex-monitor#multiple-devices) | Ein lokaler Sammler je Gerät sendet an einen zentralen Empfänger. | Der Mac mini bleibt der gemeinsame Server. Der Zugang für das MacBook entsteht bei der Kopplung mit einem Einmalcode. Die ZIP-Datei enthält keinen Gerätezugang. |

## Agenten und Kontingente

| Projekt | Öffentlich dokumentierte Funktion | Stand im Codex Monitor |
| --- | --- | --- |
| [Agent Monitor von donvito](https://github.com/donvito/agent-monitor) | Aus einem Lauf lassen sich Haupt- und Unteragenten im Baum auswählen. | **Live** und **Topologien** zeigen die letzten 30 Minuten als Zeitachse und als Graph. Ein Klick auf einen Agenten oder ein Ereignis filtert das Protokoll auf die zugehörige Sitzung. |
| [Codex Monitor von Zejzz](https://github.com/Zejzz/codex-monitor) | Laufende Chats stehen oben. Frühere Unteragenten bleiben im Verlauf auffindbar. | Der Server hält nur den letzten Stand pro Gerät im Arbeitsspeicher. Nach 20 Sekunden ohne Collector-Meldung oder 120 Sekunden ohne Ereignis zählt eine Sitzung nicht mehr als laufend. |
| [UsageBar](https://github.com/vineellabs/usagebar) | Codex und Claude stehen nebeneinander. Ein optionaler [Ping](https://github.com/vineellabs/usagebar#what-ping-does) startet einen Modellaufruf. | Codex ist voreingestellt. [Claude Code](COLLECTOR-SETUP.md#agenten-live) nutzt optional lokale Projektprotokolle ohne Modellaufruf. Die Aktivität fließt weder in Kosten noch in Kontingente ein. Grok erscheint nur bei einem passenden Hermes-Eintrag für xAI. |
| [ai-usage-bar](https://github.com/Balanced02/ai-usage-bar) | Eine Markierung vergleicht den Verbrauch mit dem verstrichenen Zeitanteil. Eine Warnung erscheint bei drohender Erschöpfung vor dem Reset. | Der Strich auf beiden Ringen zeigt den verbleibenden Zeitanteil zum Messzeitpunkt. Der farbige Bogen zeigt das freie Kontingent. Unter „Limits und Resets“ stehen Verbrauch und verstrichene Zeit nebeneinander. Der Wochenplan berücksichtigt weiterhin die eingestellten Pausen und die Reserve. |

## Im Alltag

Die folgenden Gerätevergleiche setzen den [Mehrgerätebetrieb](INSTALLATION.md#mehrere-rechner) voraus. Lokal wählst du stattdessen [Agenten und Hermes-Anbieter](ui/README.md#lokale-agenten) auf dem Serverrechner aus.

- **Beide Macs vergleichen.** Wähle oben **Alle Geräte** und dann im Kreisdiagramm **Verteilung → Geräte**. Über den Zeitraum lässt sich beispielsweise die laufende Woche vergleichen.
- **Ein Mac, alle Projekte.** Öffne **Geräte** und wähle beim gewünschten Rechner **Projekte ansehen**. Damit siehst du auch ältere Projekte des Geräts.
- **Ein Projekt auf beiden Macs.** Trage unter **Alle Geräte → Projekte → Zuordnung** für beide Ordner denselben Projektnamen ein. Die lokalen Pfade dürfen voneinander abweichen.
- **Heute Zeit freihalten.** Trage unter **Auszeiten** eine Dauer oder feste Stunden ein. Der Kalender verteilt das verbleibende Wochenbudget unter Berücksichtigung aller geplanten Pausen neu.

Weitere Details stehen in der [Einrichtung](COLLECTOR-SETUP.md) und den [Berechnungsregeln](ANALYSEN.md).
