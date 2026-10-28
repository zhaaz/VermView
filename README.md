# VermView

VermView ist eine lokale Windows-Anwendung zur Verwaltung eines Boardinghouses mit bis zu etwa 30 Apartments.

Geplant sind:

- Apartment-, Eigentümer- und Kundenverwaltung
- grafische Belegungsübersicht
- Angebote, Reservierungen, Buchungen und Sperrzeiten
- Verfügbarkeits- und Konfliktprüfung
- PDF-Rechnungen mit fortlaufenden Rechnungsnummern
- Änderungsprotokoll und technisches Fehlerprotokoll
- automatische, versionierte Backups

## Geplante Technik

- Python 3.12
- PySide6 / Qt Widgets
- SQLite
- SQLAlchemy 2
- Alembic
- ReportLab oder HTML-basierter PDF-Export
- pytest
- PyInstaller

## Projektstatus

Das Projekt befindet sich in der Konzeptphase. Die Dokumentation unter [docs](docs/) beschreibt den vereinbarten Umfang und die technische Grundlage.

## Wichtiger Datenschutzhinweis

Produktive Daten gehören niemals in Git. Insbesondere dürfen folgende Dateien nicht committed werden:

- SQLite-Datenbanken
- Backups
- Rechnungen und Angebote
- Kundendokumente
- Protokolle mit Laufzeitdaten
- lokale Konfigurations- und Zugangsdaten
