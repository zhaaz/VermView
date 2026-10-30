# VermView

VermView ist eine lokale Windows-Anwendung zur Verwaltung eines Boardinghouses mit bis zu etwa 30 Apartments.

Der aktuelle Entwicklungsstand enthält:

- moderne PySide6-Hauptoberfläche mit vorbereiteter Navigation
- lokale SQLite-Datenbank
- versionierte Datenbankmigrationen mit Alembic
- Grundtabellen für Eigentümer, Objekte, Apartments, Kunden und Audit-Ereignisse
- Eigentümerverwaltung mit Suche, Bearbeitung und Archivierung
- Objektverwaltung mit Anschriften und Gastinformationen
- Apartmentverwaltung mit verpflichtender Objekt- und Eigentümerzuordnung
- Kundenverwaltung für Privat- und Firmenkunden mit Kontakt- und Rechnungsanschrift
- Datenbankgrundlage für Angebote, Reservierungen, Buchungen und Apartment-Sperrzeiten
- Vorgangsverwaltung für Angebote, Reservierungen und Buchungen
- inklusive Verfügbarkeitsprüfung und Verwaltung von Apartment-Sperrzeiten
- Reaktivierung archivierter Stammdaten und geschütztes Löschen unbenutzter Einträge
- technische, rotierende Logdatei
- Schutz vor mehrfachem Programmstart

## Voraussetzungen

- Python 3.12, 3.13 oder 3.14
- Git
- PyCharm oder eine andere Python-Entwicklungsumgebung

## Lokale Einrichtung

Im PyCharm-Terminal im Projektordner:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Anschließend starten:

```powershell
python -m vermview
```

Alternativ kann in PyCharm eine Run-Konfiguration für das Modul `vermview` angelegt werden.

## Entwicklungsdaten getrennt halten

Ohne weitere Einstellung speichert VermView unter `Dokumente\VermView`. Für Entwicklung und Tests kann ein abweichender Ordner gesetzt werden:

```powershell
$env:VERMVIEW_DATA_DIR="$PWD\.local-data"
python -m vermview
```

`.local-data` wird nicht in Git aufgenommen.

## Künstliche Demo-Daten

Für eine gefahrlose Erprobung kann eine separate Datenbank mit künstlichen Eigentümern,
Objekten, Apartments und Kunden erzeugt werden:

```powershell
python -m vermview.demo_data --data-dir "$PWD\.local-data\demo"
$env:VERMVIEW_DATA_DIR="$PWD\.local-data\demo"
python -m vermview
```

Das Zielverzeichnis muss ausdrücklich angegeben werden. Der Befehl verändert keine vorhandene
Datenbank. Für einen neuen Demo-Stand wird daher ein neues leeres Testverzeichnis verwendet.
Alle enthaltenen Namen, Anschriften und Kontaktdaten sind erfunden.

## Tests

```powershell
pytest
```

## Dokumentation

Die Dokumentation unter [docs](docs/) beschreibt den vereinbarten Umfang, das Datenmodell und die Roadmap.

## Wichtiger Datenschutzhinweis

Produktive Daten gehören niemals in Git. Insbesondere dürfen Datenbanken, Backups, Rechnungen, Angebote, Kundendokumente, Laufzeitprotokolle und lokale Konfigurationen nicht committed werden.

