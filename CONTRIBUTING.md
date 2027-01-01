Deutsch · [English](CONTRIBUTING.en.md)

# Mitmachen

Ein guter Fehlerbericht enthält die Version oder Commit-ID, Betriebssystem, Browser, eine kurze Schrittfolge sowie erwartetes und tatsächliches Verhalten. Verwende erfundene Projekt- und Modellnamen. Für vertrauliche Probleme gibt es einen [privaten Meldeweg](SECURITY.md).

## Lokale Entwicklung

1. Erstelle einen Fork und einen Branch für deine Änderung. Verwende eine isolierte Installation für Tests mit Datenbank oder Browser.
2. Führe die passenden [Tests](TESTBERICHT.md) aus. Für den Frontend-Build genügen `cd ui`, `npm ci` und `npm run build`. Die vollständige Oberfläche benötigt die HTTPS-API.
3. Ergänze einen Regressionstest. Aktualisiere die zugehörige Anleitung, wenn sich die Bedienung oder der Datenfluss ändert.
4. Prüfe mit `git diff --cached --stat` und anschließend lokal mit `git diff --cached`, was du veröffentlichst. Gib im Pull Request die getesteten Plattformen und bekannte Grenzen an.

## Konventionen

- Die Oberfläche startet auf Deutsch und lässt sich auf Englisch umstellen. Formatiere Datumsangaben in der gewählten Sprache. Für Kalendergrenzen gilt in beiden Sprachen `Europe/Berlin`. Behandle fehlende Werte ausdrücklich als unbekannt. Kontingentprozente stammen ausschließlich aus Kontomessungen.
- Ergänze Quellen nur mit einer expliziten Feldliste in Collector und Schema. Arbeite an Formaten mit synthetischen Testfällen. Berücksichtige Wiederholungen, geerbte Sitzungen, Zählerwechsel und unterbrochene Übertragungen.
- Lege Datenbankänderungen fortlaufend unter `migrations/` an. Prüfe Migration und Wiederherstellung auf einer leeren Testinstanz. Bereits ausgelieferte Migrationen bleiben unverändert.
- Ergänze UI-Änderungen mit Tastatur- und Mobiltests. Veröffentliche Bilder nur mit vollständig erfundenen Daten. Die beiden Demo-Abbildungen in `docs/` wurden mit einer isolierten API-Attrappe erzeugt.

## Vor dem Push

Die [Ignore-Regeln](.gitignore) greifen für neue Dateien. Bereits versionierte Dateien und Änderungen im Verlauf brauchen eine eigene Kontrolle. Prüfe den tatsächlichen Branch, beispielsweise mit [Gitleaks](https://github.com/gitleaks/gitleaks) und geschwärzter Ausgabe.

```sh
git status --short
git diff --check
sh scripts/check-publication.sh
gitleaks git --redact=100 .
```

Das lokale Prüfskript vergleicht den Git-Index mit den Ignore-Regeln und kontrolliert die Beispielkonfiguration. Bei einem Fund zuerst klären, was betroffen ist. Für Details und den Umgang mit Zugangsdaten siehe [SECURITY.md](SECURITY.md).
