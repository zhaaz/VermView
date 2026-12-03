# Roadmap

## Phase 0 – Konzept und Projektgrundlage

- [x] fachlichen Umfang festlegen
- [x] erstes Datenmodell festlegen
- [x] Bedien- und Sicherheitskonzept festlegen
- [ ] offene Fachentscheidungen prüfen
- [x] Python-Projekt, Qualitätssicherung und Tests einrichten

## Phase 1 – Lauffähiger Kern

- [x] Hauptfenster und modernes Grunddesign
- [x] zentrale Konfiguration und Datenverzeichnisse
- [x] SQLite, SQLAlchemy und erste Alembic-Migration
- [x] Unterkunftsverwaltung
- [x] optionale Objekt- und Eigentümerinformationen direkt an der Unterkunft
- [x] Kundenverwaltung mit aufgeschlüsselten Kontakt- und Adressdaten
- [x] technisches Logging
- [x] fachliche Audit-Log-Datenstruktur
- [x] künstliche Demo-Daten
- [x] umfangreiche Testdatenbank mit Stammdaten, Unterkünften, Kunden und Vorgängen

**Abnahme:** Anwendung startet in PyCharm, Daten bleiben nach Neustart erhalten, Stammdaten lassen sich sicher bearbeiten und archivieren.

## Phase 2 – Belegung und Vorgänge

- [x] Datenmodell für Angebote, Reservierungen und Buchungen
- [x] Datenmodell für Sperrzeiten und transaktionale Vorgangsnummern
- [x] Vorgangsverwaltung für Angebote, Reservierungen und Buchungen
- [x] kontrollierte Statuswechsel und Vorgangshistorie
- [x] Datums- und Konfliktprüfung
- [x] maximale Gästezahl je Apartment
- [x] schnelle Verfügbarkeitsprüfung nach Zeitraum und Gästezahl
- [x] Reservierung direkt aus der Verfügbarkeitsprüfung starten
- [x] neuen Kunden direkt im Reservierungsablauf anlegen und übernehmen
- [x] Verfügbarkeitsprüfung in eigenem Arbeitsfenster
- [x] erste Tagesraster-Belegungsansicht als Startseite
- [x] Vorgang per Doppelklick im Kalender öffnen
- [x] Vorgang direkt im Bearbeitungsdialog sicher löschen
- [x] vollständige Kundendaten im Vorgang anzeigen und direkt bearbeiten
- [x] kompakter Vorgangsdialog für Laptop-Bildschirme
- [x] Datumsfelder direkt als TT.MM.JJJJ beschreibbar
- [x] deutsche Beschriftungen, Datumsformate und Kalenderüberschriften
- [x] Kalender und Vorgangsliste beim Seitenwechsel synchronisieren
- [x] Kalenderansicht für 1, 2 oder 3 Jahre
- [x] Historie im Vorgangsdialog
- [x] einfache Verfügbarkeitsprüfung

**Abnahme:** Doppelbelegungen werden verhindert, die Kalenderansicht stimmt mit den gespeicherten Daten überein und eine Anfrage lässt sich ohne Umweg als Reservierung anlegen.

## Phase 3 – Dokumente und Rechnungen

- [x] Vermieter-Stammdaten
- [x] Basis-Rechnungsvorlage
- [x] transaktionssichere Rechnungsnummern
- [x] PDF-Erzeugung und unveränderlicher Snapshot
- Angebots-PDF
- Zahlungsstatus ohne Buchhaltungsfunktion

**Abnahme:** Eine ausgestellte Rechnung ist reproduzierbar, eindeutig nummeriert und wird durch spätere Stammdatenänderungen nicht verändert.

## Phase 4 – Backup und Stabilisierung

- manuelle und automatische Backups
- Manifest und Prüfsummen
- geprüfte Wiederherstellung
- Diagnosebericht
- Fehlerfälle und Wiederanlauf testen
- automatisierte Fachlogiktests

**Abnahme:** Gesicherte Testdaten können nachweislich vollständig wiederhergestellt werden.

## Phase 5 – Bedienkomfort und Auslieferung

- [x] kompaktes Tages-Dashboard
- [x] Wochensteuerung, Heute-Sprung und freie Datumswahl
- optionale Monatsnavigation
- Filter und Suche
- [x] erste Jahresauswertung nach Unterkunft
- [x] integrierte Hilfe zum Arbeitsablauf
- Oberflächenpolitur und Tastaturbedienung
- PyInstaller-Build
- Installation und Updatekonzept
- Anwenderdokumentation

**Abnahme:** VermView lässt sich auf einem sauberen Windows-Testsystem installieren und mit einer Testdatenbank bedienen.

## Spätere Erweiterungen

- geschützter Webviewer mit rein lesendem Zugriff
- Mehrbenutzerbetrieb mit zentraler PostgreSQL-Datenbank
- Dokumentenablage
- Erinnerungen und Wiedervorlagen
- Auslastungs- und Umsatzstatistiken
- konfigurierbare Preisregeln
- DATEV- oder andere Exporte
