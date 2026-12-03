# Datensicherheit und Betrieb

## Standardablage

Die erste Version verwendet standardmäßig:

```text
Dokumente/VermView/
├── data/
│   └── vermview.db
├── documents/
│   ├── invoices/
│   └── offers/
├── backups/
├── logs/
└── exports/
```

Der Pfad wird über Windows-API beziehungsweise Qt ermittelt und nicht fest codiert. Die Anwendung legt benötigte Ordner selbst an.

## SQLite-Betrieb

- Fremdschlüsselprüfung ist aktiviert.
- Schreibvorgänge laufen in Transaktionen.
- WAL-Modus wird geprüft und nur verwendet, wenn er für den lokalen Datenträger geeignet ist.
- Vor kritischen Vorgängen wird eine Integritätsprüfung ermöglicht.
- Die laufende Datenbank liegt nicht in einem aktiv synchronisierten Cloud-Ordner.

## Backups

### Automatisch

- beim ersten erfolgreichen Programmstart eines Tages
- vor einer Datenbankmigration
- unmittelbar vor einer Wiederherstellung als Rückfallsicherung

### Manuell

Über „Verwaltung → Datensicherung erstellen“.

### Inhalt

Ein Backup umfasst konsistent:

- SQLite-Datenbank
- ausgestellte Rechnungen
- erzeugte Angebote
- notwendige Konfiguration ohne Geheimnisse
- Manifest mit Programmversion, Zeitpunkt und Prüfsummen

### Aufbewahrung

VermView bewahrt die letzten 30 täglichen automatischen Sicherungen auf. Ältere tägliche
Automatiksicherungen werden nach einer erfolgreichen neuen Sicherung entfernt. Manuelle,
extern gespeicherte und unmittelbar vor einer Migration erzeugte Sicherungen werden niemals
automatisch gelöscht.

## Wiederherstellung

- vorhandener Stand wird vorab gesichert
- Backup wird auf Vollständigkeit und Prüfsummen geprüft
- Datenbankintegrität wird in einem temporären Arbeitsbereich geprüft
- erst danach wird der aktive Stand ausgetauscht
- nach erfolgreichem Austausch wird die Anwendung kontrolliert beendet und neu gestartet

## Logs

### Audit-Log

Enthält fachliche Änderungen, aber nur die Informationen, die für Nachvollziehbarkeit nötig sind.

### Technisches Log

- rotierende Dateien mit begrenzter Größe und Aufbewahrungsdauer
- Fehlertyp, Zeitpunkt, Programmversion und technische Diagnose
- möglichst keine Namen, Anschriften oder vollständigen Dokumentinhalte
- exportierbarer Diagnosebericht nach Benutzerbestätigung

## Git und Entwicklungsdaten

Datenbanken, Rechnungen, Backups, Kundendokumente und lokale Logs werden über `.gitignore` ausgeschlossen. Entwicklung und Tests verwenden ausschließlich künstliche Testdaten.

## Grenzen

Ein lokales Backup auf demselben PC schützt nicht gegen Defekt, Diebstahl oder Schadsoftware. Vor dem Produktivbetrieb muss deshalb zusätzlich ein zweites, physisch oder logisch getrenntes Backupziel eingerichtet und eine Testwiederherstellung durchgeführt werden.
