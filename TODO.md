# VermView – TODO

**Stand:** 2. Dezember 2026

Diese Liste beschreibt die nächsten konkreten Arbeitspakete. Erledigte historische Punkte
bleiben in `docs/roadmap.md` und im Änderungslog der `Projektübersicht.md` nachvollziehbar.

## Als Nächstes – Blanko-Abnahme und neue Planung

- [ ] neuen, vollständig leeren VermView-Datenordner anlegen
- [ ] Erststart und automatische Datenbankmigration ohne vorhandene Daten prüfen
- [x] neuen Kalender ohne Testdaten prüfen
- [ ] Kalender-Testdatenpaket in einem zweiten leeren Projekt laden
- [ ] Zeitraum aufziehen und neue Anfrage beziehungsweise Buchung speichern
- [ ] direkte Buchung und Booking.com-Buchung farblich vergleichen
- [ ] Vorgang horizontal und in ein anderes Apartment verschieben
- [ ] Anreise und Abreise über die Balkenränder verändern
- [ ] letzte Bewegung mit `Strg+Z` rückgängig machen
- [ ] Vorgang teilen und zweiten Teil einem anderen Apartment zuordnen
- [ ] stornierte Vorgänge ein- und ausblenden
- [ ] Dark Mode und 4-, 6- sowie 8-Wochen-Ansicht prüfen
- [ ] Verhalten auf einem kleinen Laptopfenster prüfen
- [ ] vollständigen Grundablauf ohne vorbereitete Testdaten durchführen:
  - [ ] eigene Stammdaten anlegen
  - [ ] Eigentümer, Objekt, Unterkunft und Kunde anlegen
  - [ ] Anfrage und direkte Buchung anlegen
  - [ ] Stornierung und konfliktgeprüfte Reaktivierung prüfen
  - [ ] Wechselbelegung am gemeinsamen Abreise-/Anreisetag prüfen
  - [ ] Unterkunft und Vorgang per Doppelklick aus dem Kalender öffnen
  - [ ] Kalendereinstellungen ändern und nach Neustart kontrollieren
- [ ] automatisierte Tests und Ruff erneut ausführen
- [ ] Auffälligkeiten und Bedienprobleme aus dem Blanko-Test festhalten
- [ ] daraus eine priorisierte Liste der nächsten Entwicklungsschritte erstellen

## Danach: Priorität 1 – Datensicherheit und Wiederherstellung

- [x] manuelles Backup aus dem Bereich **Verwaltung** ermöglichen
- [x] automatische, versionierte Backups vorsehen
- [x] Backup-Manifest mit App-, Schema- und Erstellungsversion speichern
- [x] Prüfsummen für Datenbank und Dokumente erzeugen und prüfen
- [x] Aufbewahrungsregeln für ältere Sicherungsstände festlegen
- [x] Wiederherstellung mit ausdrücklicher Bestätigung implementieren
- [x] Wiederherstellung zunächst in einem Prüfverzeichnis validieren
- [x] Datenbankintegrität vor und nach Wiederherstellung prüfen
- [x] Rechnungs-PDFs gemeinsam mit der Datenbank sichern
- [ ] Backup- und Restore-Fälle automatisiert und manuell testen

## Priorität 2 – Dokumente und Zahlungsablauf vervollständigen

- [x] Angebots-PDF mit unveränderlichem Daten-Snapshot erstellen
- [x] fortlaufende Angebotsnummern und versionierte Ablage umsetzen
- [x] Angebot und Rechnung direkt im Vorgang anzeigen und erstellen
- [x] Positionen mit eigenem Steuersatz manuell bearbeiten und ergänzen
- [x] PDF-Vorschau vor der verbindlichen Dokumenterstellung ergänzen
- [x] Rechnungspositionen aus dem neuesten Angebot übernehmen
- [x] unveränderliche Stornorechnung mit optionalem Grund ergänzen
- [x] Zahlungsstatus `offen`, `teilweise bezahlt` und `bezahlt` in der UI pflegen
- [x] Zahlungsdatum und interne Zahlungsnotiz zugänglich machen
- [ ] Regeln für Korrekturrechnungen und erneute Rechnung nach Storno festlegen
- [ ] Gültigkeitsdatum und optionalen Freitext für Angebote ergänzen
- [ ] festlegen, ob und wie Dokumente als „versendet“ markiert werden
- [ ] Rechnungslayout fachlich und visuell abnehmen
- [ ] Sonderfälle für Steuersätze und Beherbergungsteuer testen

## Priorität 3 – Bedienkomfort

- [x] Verwaltungsseite statt Platzhalter umsetzen
- [x] Dashboard mit relevanten Tageshinweisen und Kennzahlen ergänzen
- [x] Suche und Filter für Kunden, Unterkünfte, Vorgänge und Rechnungen ergänzen
- [x] Wochensteuerung, Heute-Sprung und freie Datumswahl im Kalender ergänzen
- [ ] optionale Monatsnavigation im Kalender ergänzen
- [ ] Tastaturreihenfolge, Shortcuts und Standardaktionen prüfen
- [x] zentrale Rückgängig-/Wiederholen-Historie für reversible Vorgänge und Stammdaten ergänzen
- [ ] Fokus-, Fehler- und Bestätigungszustände vereinheitlichen
- [ ] Oberfläche auf typischen Laptop-Auflösungen vollständig testen
- [ ] Barrierearme Kontraste und Skalierung unter Windows prüfen

## Priorität 4 – Stabilisierung und Diagnose

- [x] Diagnosebericht ohne unnötige personenbezogene Daten erzeugen
- [x] Fehlerfall bei beschädigter Datenbank kontrolliert behandeln und testen
- [x] Fehlerfall bei gesperrter Datenbank kontrolliert behandeln und testen
- [x] Wiederanlauf nach abgebrochenen Schreibvorgängen testen
- [x] Audit-Abdeckung aller fachlich wichtigen Änderungen einschließlich Backups prüfen
- [x] Migrationspfade von jeder veröffentlichten Schema-Version testen
- [x] Tests für Rechnungs-PDF und Dokument-Prüfsummen erweitern
- [ ] Testabdeckung messen und kritische Lücken schließen
- [ ] Performance mit 30 Unterkünften und mehrjährigen Demo-Daten prüfen

## Priorität 5 – Windows-Auslieferung

- [x] PyInstaller-Konfiguration erstellen
- [x] Datenbankmigrationen und Qt-Ressourcen in den Build aufnehmen
- [ ] Build auf einem sauberen Windows-Testsystem prüfen
- [x] Installations- und Deinstallationsverfahren festlegen
- [ ] Speicherorte und Benutzerrechte für Produktivdaten prüfen
- [x] Versionsanzeige und Release-Prozess festlegen
- [x] Update- und Rollback-Konzept dokumentieren
- [x] Anwenderdokumentation und Kurzanleitung erstellen

## Offene Fachentscheidungen

- [ ] Nummernformat und Rechtswirkung von Angeboten festlegen
- [ ] festlegen, wann vergangene Buchungen technisch auf `Abgeschlossen` gesetzt werden
- [ ] Regeln für endgültiges Löschen gegenüber Stornieren festlegen
- [ ] entscheiden, ob Aufenthalte ohne Übernachtung zulässig sind
- [ ] Regeln für Teilzahlungen und nachträgliche Zahlungskorrekturen festlegen
- [x] Aufbewahrungsdauer und Zielort automatischer Backups festlegen
- [ ] Anforderungen an Korrekturrechnungen und Neuausstellung nach Storno abstimmen
- [x] erste Dashboard-Kennzahlen festlegen: An-/Abreisen, Belegung, Fristen,
  offene Rechnungen und letzter Sicherungsstand
- [ ] festlegen, ob eine Teilung später als ein gemeinsamer Rechnungsvorgang behandelt wird
- [ ] landesspezifische Feiertage zusätzlich zu den bundesweiten Feiertagen klären

## Qualität vor jedem Release

- [x] `pytest` vollständig erfolgreich
- [x] `ruff check src tests scripts` ohne Beanstandungen
- [ ] manuellen Testplan mit frischem Demo-Datenbestand durchführen
- [x] neue Migration gegen leere und bestehende Datenbank testen
- [x] sicherstellen, dass keine Produktivdaten oder erzeugten Dokumente in Git liegen
- [x] `Projektübersicht.md`, `TODO.md` und `README.md` aktualisieren
