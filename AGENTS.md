Deutsch · [English](AGENTS.en.md)

# Hinweise zur Weiterentwicklung

- Produktivdaten ausschließlich aus echten Quellen beziehen. Testdaten nur in isolierten Tests. Codex-Dateien bleiben schreibgeschützt. Nur explizite Metadatenfelder in schema.py und collector/main.py zulassen.
- Bei Änderungen an Tokenlogik Tests für alte und neue Protokolle, vererbte Verläufe und idempotente Importe ergänzen. Unbekannte Werte als unbekannt behandeln. Niemals Kontingent aus Tokens ableiten.
- Neue Datenbankänderungen als fortlaufende SQL-Dateien ergänzen. Vor einer produktiven Migration Sicherung prüfen. Kein Reset vorhandener Volumes.
- Für Frontendänderungen im Ordner ui den Build und anschließend im Projektordner die Playwright-Prüfung ausführen. Deutsch ist die Standardsprache der Oberfläche. Englisch ist optional. Datumsangaben folgen der gewählten Sprache. Für Kalendergrenzen gilt in beiden Sprachen `Europe/Berlin`. Die Übersicht bleibt kompakt.
- Keine Geheimnisse, .env, lokale Daten, Backups oder privaten Zertifikate versionieren. Keine Veröffentlichung ohne ausdrücklichen Auftrag.
- Tests und Voraussetzungen sind in TESTBERICHT.md beschrieben.
