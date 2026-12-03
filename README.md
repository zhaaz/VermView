# VermView

VermView ist eine lokale Desktop-Anwendung für Windows und macOS zur Verwaltung von bis zu etwa
30 Unterkünften.

Der aktuelle Entwicklungsstand enthält:

- moderne PySide6-Hauptoberfläche mit vorbereiteter Navigation
- kompaktes Dashboard für An- und Abreisen, Belegung, Fristen, Rechnungen und Backups
- lokale SQLite-Datenbank
- versionierte Datenbankmigrationen mit Alembic
- Grundtabellen für Eigentümer, Objekte, Unterkünfte, Kunden und Audit-Ereignisse
- einfache Unterkunftsverwaltung; Objekt und Eigentümer sind optionale Zusatzinformationen
- Eigentümer und Objekte können direkt beim Bearbeiten einer Unterkunft angelegt werden
- Kundenverwaltung für Privat- und Firmenkunden mit Kontakt- und Rechnungsanschrift
- Datenbankgrundlage für Angebote, Reservierungen, Buchungen und Unterkunfts-Sperrzeiten
- Vorgangsverwaltung für Angebote, Reservierungen und Buchungen
- geführte Statuswechsel mit sichtbarer Vorgangshistorie
- eigene Stammdaten für spätere Angebote und Rechnungen
- fixierte Unterkunftsspalte, Jahreshinweis und Datumssprung im Belegungskalender
- Rechnungserstellung mit fortlaufender Nummer, Daten-Snapshots und PDF-Ausgabe
- Zahlungsstatus mit optionalem Zahlungsdatum und interner Notiz
- Angebotserstellung direkt im Vorgang mit versionierten Nummern, Daten-Snapshots und PDF-Ausgabe
- gemeinsamer Dokumente-Reiter für Angebote und Rechnungen
- Jahresauswertung nach Unterkunft und integrierte Hilfe zum Arbeitsablauf
- inklusive Verfügbarkeitsprüfung und Verwaltung von Apartment-Sperrzeiten
- Schutz vor überlappenden aktiven Vorgängen bei weiterhin erlaubtem Wechsel am Abreisetag
- Reaktivierung archivierter Stammdaten und geschütztes Löschen unbenutzter Einträge
- technische, rotierende Logdatei
- Schutz vor mehrfachem Programmstart
- Kalender mit Wochensteuerung, Datumssprung, Zeitraumsauswahl, Drag-and-drop,
  Größenänderung, Teilen und `Strg+Z`
- sitzungsweite Rückgängig-/Wiederholen-Historie über `Strg+Z` und `Strg+Y`
- kompakter zweizeiliger Kalenderkopf für kleine Laptopbildschirme
- direkte und Booking.com-Buchungen mit eigener Farbe
- bundesweite deutsche Feiertage, Dark Mode und konfigurierbare Kategorien
- manuelle und tägliche automatische Datensicherungen mit Manifest und Prüfsummen
- validierte Wiederherstellung mit automatischer Rückfallsicherung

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
Objekten, Unterkünften, Kunden, Stammdaten und Vorgängen erzeugt werden:

```powershell
python -m vermview.demo_data --data-dir "$PWD\.local-data\demo"
$env:VERMVIEW_DATA_DIR="$PWD\.local-data\demo"
python -m vermview
```

Das Zielverzeichnis muss ausdrücklich angegeben werden. Der Befehl verändert keine vorhandene
Datenbank. Für einen neuen Demo-Stand wird daher ein neues leeres Testverzeichnis verwendet.
Alle enthaltenen Namen, Anschriften und Kontaktdaten sind erfunden.

Der Testbestand enthält 20 Unterkünfte, 5 Kunden, eigene Vermieter-Stammdaten und 14
Vorgänge in unterschiedlichen Status. Die Vorgänge liegen vorwiegend in den kommenden drei
Jahren, damit die langen Kalenderansichten geprüft werden können. Im Kalender lässt sich die
Ansicht auf 2, 4 oder 6 Wochen sowie auf 1, 2 oder 3 Jahre einstellen.
Ein konkreter Ablauf steht im [manuellen Testplan](docs/manueller-testplan.md).

Alternativ kann in einem vollständig leeren Projekt direkt oben rechts im **Kalender**
die Schaltfläche **Testdaten laden** verwendet werden. Dieses kompakte Paket enthält vier
Apartments, drei Kunden und sechs typische Kalenderfälle. Sobald eigene Apartments, Kunden
oder Vorgänge existieren, verweigert die Funktion das Laden und verändert keine Daten.

## Kalender testen

- In einer freien Apartmentzeile mit gedrückter Maustaste einen Zeitraum aufziehen.
- Balken in ein anderes Datum oder Apartment ziehen; die Änderung wird direkt gespeichert.
- Am linken oder rechten Balkenrand ziehen, um den Aufenthalt zu verkürzen oder zu verlängern.
- Mit `Strg+Z` reversible Änderungen zurücknehmen und mit `Strg+Y` wiederholen.
- Einen Vorgang per Doppelklick öffnen oder per Rechtsklick an einem Tag teilen.
- Stornierte Vorgänge über den Filter gelb einblenden.

## Tests

```powershell
pytest
```

## Datensicherung und Wiederherstellung

Unter **Verwaltung** kann jederzeit eine Sicherung erstellt oder geprüft werden. Eine
`.vvbackup`-Datei enthält die SQLite-Datenbank sowie alle erzeugten Angebote und Rechnungen.
VermView legt außerdem beim ersten Programmstart eines Tages und vor einer notwendigen
Datenbankmigration automatisch eine Sicherung im Ordner `backups` des Datenverzeichnisses an.

Vor einer Wiederherstellung prüft VermView Dateigrößen, SHA-256-Prüfsummen, Schemaversion und
Datenbankintegrität in einem getrennten Prüfverzeichnis. Der aktuelle Stand wird zusätzlich als
Rückfallsicherung gespeichert. Nach erfolgreicher Wiederherstellung beendet sich VermView und
muss neu gestartet werden.

Mindestens eine aktuelle Sicherung sollte regelmäßig auf einen anderen Datenträger oder an einen
logisch getrennten Speicherort kopiert werden.

## Dokumentation

Die Dokumentation unter [docs](docs/) beschreibt den vereinbarten Umfang, das Datenmodell und die Roadmap.
Hinweise zum Erstellen eigenständiger Windows- und macOS-Pakete stehen unter
[packaging/BUILD.md](packaging/BUILD.md).
Eine kompakte Installations- und Bedienungsanleitung steht unter
[docs/kurzanleitung.md](docs/kurzanleitung.md).
Der verbindliche Versions-, Update- und Rollback-Ablauf steht unter
[docs/release-prozess.md](docs/release-prozess.md).

## Wichtiger Datenschutzhinweis

Produktive Daten gehören niemals in Git. Insbesondere dürfen Datenbanken, Backups, Rechnungen, Angebote, Kundendokumente, Laufzeitprotokolle und lokale Konfigurationen nicht committed werden.

