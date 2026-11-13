# VermView – TODO

**Stand:** 6. November 2026

Diese Liste beschreibt die nächsten konkreten Arbeitspakete. Erledigte historische Punkte
bleiben in `docs/roadmap.md` und im Änderungslog der `Projektübersicht.md` nachvollziehbar.

## Als Nächstes – Blanko-Abnahme und neue Planung

- [ ] neuen, vollständig leeren VermView-Datenordner anlegen
- [ ] Erststart und automatische Datenbankmigration ohne vorhandene Daten prüfen
- [ ] vollständigen Grundablauf ohne vorbereitete Testdaten durchführen:
  - [ ] eigene Stammdaten anlegen
  - [ ] Eigentümer, Objekt, Unterkunft und Kunde anlegen
  - [ ] Angebot, Reservierung und direkte Buchung anlegen
  - [ ] Reservierungsfrist und Ablaufhinweis prüfen
  - [ ] Stornierung und konfliktgeprüfte Reaktivierung prüfen
  - [ ] Wechselbelegung am gemeinsamen Abreise-/Anreisetag prüfen
  - [ ] Unterkunft und Vorgang per Doppelklick aus dem Kalender öffnen
  - [ ] Kalendereinstellungen ändern und nach Neustart kontrollieren
- [ ] automatisierte Tests und Ruff erneut ausführen
- [ ] Auffälligkeiten und Bedienprobleme aus dem Blanko-Test festhalten
- [ ] daraus eine priorisierte Liste der nächsten Entwicklungsschritte erstellen

## Danach: Priorität 1 – Datensicherheit und Wiederherstellung

- [ ] manuelles Backup aus dem Bereich **Verwaltung** ermöglichen
- [ ] automatische, versionierte Backups vorsehen
- [ ] Backup-Manifest mit App-, Schema- und Erstellungsversion speichern
- [ ] Prüfsummen für Datenbank und Dokumente erzeugen und prüfen
- [ ] Aufbewahrungsregeln für ältere Sicherungsstände festlegen
- [ ] Wiederherstellung mit ausdrücklicher Bestätigung implementieren
- [ ] Wiederherstellung zunächst in einem Prüfverzeichnis validieren
- [ ] Datenbankintegrität vor und nach Wiederherstellung prüfen
- [ ] Rechnungs-PDFs gemeinsam mit der Datenbank sichern
- [ ] Backup- und Restore-Fälle automatisiert und manuell testen

## Priorität 2 – Dokumente und Zahlungsablauf vervollständigen

- [x] Angebots-PDF mit unveränderlichem Daten-Snapshot erstellen
- [x] fortlaufende Angebotsnummern und versionierte Ablage umsetzen
- [x] Angebot und Rechnung direkt im Vorgang anzeigen und erstellen
- [ ] Zahlungsstatus `offen`, `teilweise bezahlt` und `bezahlt` in der UI pflegen
- [ ] Zahlungsdatum und interne Zahlungsnotiz zugänglich machen
- [ ] Regeln für Korrektur- und Stornorechnungen festlegen
- [ ] Gültigkeitsdatum und optionalen Freitext für Angebote ergänzen
- [ ] festlegen, ob und wie Dokumente als „versendet“ markiert werden
- [ ] Rechnungslayout fachlich und visuell abnehmen
- [ ] Sonderfälle für Steuersätze und Beherbergungsteuer testen

## Priorität 3 – Bedienkomfort

- [ ] Verwaltungsseite statt Platzhalter umsetzen
- [ ] Dashboard mit relevanten Tageshinweisen und Kennzahlen ergänzen
- [ ] Suche und Filter für Kunden, Unterkünfte, Vorgänge und Rechnungen ergänzen
- [ ] Tages-, Wochen- und Monatsnavigation im Kalender ausbauen
- [ ] Tastaturreihenfolge, Shortcuts und Standardaktionen prüfen
- [ ] Fokus-, Fehler- und Bestätigungszustände vereinheitlichen
- [ ] Oberfläche auf typischen Laptop-Auflösungen vollständig testen
- [ ] Barrierearme Kontraste und Skalierung unter Windows prüfen

## Priorität 4 – Stabilisierung und Diagnose

- [ ] Diagnosebericht ohne unnötige personenbezogene Daten erzeugen
- [ ] Fehlerfälle bei beschädigter oder gesperrter Datenbank testen
- [ ] Wiederanlauf nach abgebrochenen Schreibvorgängen testen
- [ ] Audit-Abdeckung aller fachlich wichtigen Änderungen prüfen
- [ ] Migrationspfade von jeder veröffentlichten Schema-Version testen
- [ ] Tests für Rechnungs-PDF und Dokument-Prüfsummen erweitern
- [ ] Testabdeckung messen und kritische Lücken schließen
- [ ] Performance mit 30 Unterkünften und mehrjährigen Demo-Daten prüfen

## Priorität 5 – Windows-Auslieferung

- [ ] PyInstaller-Konfiguration erstellen
- [ ] Datenbankmigrationen und Qt-Ressourcen in den Build aufnehmen
- [ ] Build auf einem sauberen Windows-Testsystem prüfen
- [ ] Installations- und Deinstallationsverfahren festlegen
- [ ] Speicherorte und Benutzerrechte für Produktivdaten prüfen
- [ ] Versionsanzeige und Release-Prozess festlegen
- [ ] Update- und Rollback-Konzept dokumentieren
- [ ] Anwenderdokumentation und Kurzanleitung erstellen

## Offene Fachentscheidungen

- [ ] Nummernformat und Rechtswirkung von Angeboten festlegen
- [ ] festlegen, wann vergangene Buchungen technisch auf `Abgeschlossen` gesetzt werden
- [ ] Regeln für endgültiges Löschen gegenüber Stornieren festlegen
- [ ] entscheiden, ob Aufenthalte ohne Übernachtung zulässig sind
- [ ] Regeln für Teilzahlungen und nachträgliche Zahlungskorrekturen festlegen
- [ ] Aufbewahrungsdauer und Zielort automatischer Backups festlegen
- [ ] Anforderungen an Rechnungsstorno und Korrekturrechnung abstimmen
- [ ] entscheiden, welche Kennzahlen das Dashboard zuerst zeigen soll

## Qualität vor jedem Release

- [ ] `pytest` vollständig erfolgreich
- [ ] `ruff check src tests` ohne Beanstandungen
- [ ] manuellen Testplan mit frischem Demo-Datenbestand durchführen
- [ ] neue Migration gegen leere und bestehende Datenbank testen
- [ ] sicherstellen, dass keine Produktivdaten oder erzeugten Dokumente in Git liegen
- [ ] `Projektübersicht.md`, `TODO.md` und `README.md` aktualisieren
