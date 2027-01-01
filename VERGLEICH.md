Deutsch · [English](VERGLEICH.en.md)

# Sechs Ansätze für den Codex Monitor

Verglichen wurden die öffentlich dokumentierten Funktionen und Bedienabläufe. Die Umsetzung im Monitor ist eigenständig. Die anderen Programme müssen dafür nicht installiert werden.

| Vorbild | Interessante Funktion | Umsetzung im Codex Monitor |
| --- | --- | --- |
| [CodexBar](https://github.com/steipete/CodexBar/blob/main/docs/ui.md) | Verbrauchstempo, verbleibende Zeit und Reset lassen sich für einzelne Zeitfenster anzeigen. | Der Wochenring zeigt den gemeldeten Rest und den Reset. Daneben zeigt eine kleine Kurve beim Pro-Tarif ohne aktives kurzes Fenster die Änderung der letzten fünf Stunden. Ein tatsächlich gemeldetes 5-Stunden-Limit hat Vorrang. |
| [Codex Quota Calendar](https://github.com/hooosberg/CodexQuotaCalendar) | Tagesplanung und Schätzung, wann das Kontingent aufgebraucht sein könnte. | Die Übersicht zeigt die Abweichung vom Tagesziel. Eine geschätzte Reichweite erscheint nur bei ausreichenden aktuellen Messungen und drohendem Verbrauch vor dem Reset. |
| [Codex Radar](https://github.com/WineChord/codex-radar/blob/main/README.en.md) | Wählbare Regeln für das Verbrauchstempo und eine Reserve. | Unter „Kalender → Budget & Reserve“ lassen sich 0 bis 30 Prozent zurücklegen und drei Verteilungen ausprobieren. Die Balken zeigen die Folgen vor dem Speichern. |
| [Budget Codex](https://github.com/Webn-Benjamin/codex-budget-widget) | Arbeitstage, ungenutztes Budget und die Vorschau auf morgen. | Der Rest verteilt sich nach den nutzbaren Stunden bis zum Reset. Die Vorschau zeigt auch bei mehreren Pausentagen den nächsten aktiven Tag. Bei einer Messlücke zum Tagesbeginn bleibt die Empfehlung vorläufig. |
| [TokenBar](https://github.com/wuruoye/TokenBar) | Mehrere Geräte mit eigener Kennung und gemeinsamer Aktivitätsansicht über HTTPS. | Im Kopf der Seite wählst du einen Mac oder alle Geräte. Die Kontingente und der Wochenplan bleiben für das gesamte Konto gültig. |
| [Codex Monitor von Zejzz](https://github.com/Zejzz/codex-monitor#multiple-devices) | Ein lokaler Sammler je Gerät sendet an einen zentralen Empfänger. | Der Mac mini bleibt der gemeinsame Server. Der Zugang für das MacBook entsteht bei der Kopplung mit einem Einmalcode. Die ZIP-Datei enthält keinen Gerätezugang. |

## Im Alltag

- **Beide Macs vergleichen** — Wähle oben „Alle Geräte“ und dann im Kreisdiagramm „Verteilung → Geräte“. Über den Zeitraum lässt sich beispielsweise die laufende Woche vergleichen.
- **Ein Mac, alle Projekte** — Öffne „Geräte“ und wähle beim gewünschten Rechner „Projekte ansehen“. Damit siehst du auch ältere Projekte des Geräts.
- **Ein Projekt auf beiden Macs** — Unter „Alle Geräte → Projekte → Zuordnung“ für beide Ordner denselben Projektnamen eintragen. Dazu müssen die lokalen Pfade nicht übereinstimmen.
- **Heute Zeit freihalten** — Über „Auszeiten“ eine Dauer oder feste Stunden eintragen. Im Kalender wird das verbleibende Wochenbudget mit allen geplanten Pausen neu verteilt.

Weitere Details stehen in der [Einrichtung](COLLECTOR-SETUP.md) und den [Berechnungsregeln](ANALYSEN.md).
