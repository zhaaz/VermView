# Fachliches Grundkonzept

## Ziel

VermView verwaltet die Vermietung von Wohnungen, Apartments und anderen Unterkünften. Die erste Version ist eine lokale Windows-Einzelplatzanwendung. Sie soll ohne Datenbankkenntnisse vollständig über eine moderne grafische Oberfläche bedienbar sein.

Ein geschützter Webviewer kann später ergänzt werden, ist aber nicht Bestandteil der ersten Version.

## Größenordnung

- bis zu etwa 30 Unterkünfte
- üblicherweise 10 bis 25, maximal etwa 50 Vorgänge je Apartment und Jahr
- ein Benutzer und ein Windows-PC in Version 1
- lokale SQLite-Datenbank

## Kernfunktionen

### Stammdaten

- Unterkünfte ohne vorbereitende Stammdaten anlegen, bearbeiten und archivieren
- frei wählbare Unterkunftsfarbe und maximale Gästezahl
- optionale Objekte/Standorte mit vollständiger Anschrift
- optionale Eigentümerinformationen mit Telefon, Mobilnummer, E-Mail und Anschrift
- Objekt und Eigentümer direkt im Unterkunftsdialog anlegen oder später ergänzen
- Privat- und Firmenkunden speichern
- Kundenkontakte mit Telefon, Mobilnummer und E-Mail
- Rechnungsanschriften in getrennten Feldern für Straße, Hausnummer, Zusatz, Postleitzahl, Ort und Land

### Vorgänge

- Angebot
- Reservierung
- Buchung
- abgeschlossener Aufenthalt
- Stornierung
- Apartment-Sperrzeit ohne Kundenbezug

Ein Vorgang enthält mindestens Apartment, Zeitraum, Kunde, vereinbarten Gesamtpreis, Status und interne Notizen.

### Zeitlogik

Anreise- und Abreisetag sind einschließlich. Eine Buchung vom 3. bis 5. Dezember blockiert den 3., 4. und 5. Dezember vollständig. Das Apartment darf erst ab dem 6. Dezember erneut belegt werden. Diese Regel kann später als konfigurierbare Übergabe- oder Reinigungspufferregel erweitert werden.

Reservierungen und Buchungen blockieren den Zeitraum. Angebote und stornierte Vorgänge blockieren ihn nicht. Sperrzeiten blockieren ihn immer. Konflikte müssen vor dem Speichern geprüft werden.

### Rechnungen

- deutsche Basisrechnung als PDF
- Rechnungsaussteller getrennt vom Apartment-Eigentümer
- konfigurierbare Umsatzsteuersätze je Rechnungsposition
- optionale Übernachtungs-/Beherbergungsteuer als eigene Position
- fortlaufende, eindeutige Rechnungsnummer mit konfigurierbarem Format
- Leistungszeitraum, berechnete Nächte und Festpreis aus dem Vorgang
- Belegungstage und berechnete Nächte werden getrennt behandelt
- Zahlungsstatus: offen, teilweise bezahlt oder bezahlt
- optionales Zahlungsdatum und interne Zahlungsnotiz
- keine Buchhaltung und keine Kontenführung in Version 1
- ausgestellte Rechnungen bleiben als unveränderlicher Daten- und Dokumentstand erhalten
- Korrekturen erfolgen später über Storno- oder Korrekturrechnungen

### Protokolle

VermView führt zwei getrennte Protokolle:

1. Ein fachliches Änderungsprotokoll dokumentiert wichtige Änderungen an Unterkünften, Eigentümern, Kunden, Vorgängen, Rechnungen und Backups.
2. Ein technisches Log dokumentiert Fehler und Diagnosedaten ohne unnötige personenbezogene Inhalte.

### Datensicherheit

- transaktionales Speichern in SQLite
- automatische und manuelle Backups
- mehrere versionierte Sicherungsstände
- Integritätsprüfung der Datenbank und der Sicherungen
- Wiederherstellung nur als bewusst bestätigter Vorgang
- Rechnungs-PDFs und zugehörige Daten werden gemeinsam gesichert
- später zusätzliches Sicherungsziel auf NAS, OneDrive oder externer Festplatte

## Nicht Bestandteil der ersten Version

- Mehrbenutzerbetrieb
- Webzugriff
- Buchhaltung oder DATEV-Export
- Onlinebuchung und Zahlungsanbieter
- automatische Preisberechnung nach Saison, Woche oder Monat
- Drag-and-drop zum Verschieben von Buchungen
- automatische E-Mail-Zustellung
- Meldescheinverwaltung
