# VermView – Projektübersicht

**Stand:** 6. November 2026  
**Version:** 0.1.0  
**Status:** Lauffähiger lokaler Prototyp; Kernfunktionen für Stammdaten, Belegung,
Vorgänge und Rechnungen sind umgesetzt. Backup, Wiederherstellung und Auslieferung fehlen noch.

## Ziel des Projekts

VermView ist eine lokale Windows-Einzelplatzanwendung zur Verwaltung von bis zu etwa
30 Unterkünften. Die Anwendung unterstützt den vollständigen Arbeitsablauf von der
Verfügbarkeitsprüfung über Reservierung und Buchung bis zur Rechnung und Auswertung.

## Technischer Überblick

| Bereich | Umsetzung |
|---|---|
| Sprache | Python 3.12 bis 3.14 |
| Oberfläche | PySide6 |
| Datenbank | SQLite mit SQLAlchemy |
| Migrationen | Alembic, aktuell 7 versionierte Migrationen |
| PDF-Ausgabe | Qt-basierte Rechnungserzeugung |
| Tests | pytest, aktuell 36 Tests |
| Codequalität | Ruff |
| Paketierung | Hatchling; Windows-Build noch offen |
| Betriebsart | Lokal, ein Benutzer, Schutz vor Mehrfachstart |

Die Anwendung folgt im Wesentlichen einer dreigeteilten Struktur:

- `src/vermview/models/`: persistente Datenmodelle
- `src/vermview/services/`: Fachlogik und Datenzugriff
- `src/vermview/ui/`: Seiten, Dialoge und Darstellung

Weitere zentrale Bereiche sind `migrations/` für Datenbankänderungen, `tests/` für
automatisierte Prüfungen und `docs/` für Fach- und Bedienkonzepte.

## Aktuell umgesetzt

### Stammdaten

- Eigentümer, Objekte und Unterkünfte anlegen, bearbeiten, archivieren und reaktivieren
- Eigentümer und Objekt optional direkt einer Unterkunft zuordnen
- maximale Gästezahl und Kalenderfarbe je Unterkunft
- Privat- und Firmenkunden mit Kontakt- und Rechnungsanschrift
- geschütztes Löschen noch nicht verwendeter Stammdaten
- eigene Vermieter- und Rechnungsdaten

### Belegung und Vorgänge

- Angebote, Reservierungen, Buchungen, abgeschlossene und stornierte Vorgänge
- geführte Statuswechsel mit sichtbarer Historie
- direkter Wechsel von Angebot zu Buchung sowie konfliktgeprüfte Reaktivierung stornierter
  Vorgänge
- optionale Reservierungsfrist mit Hinweis statt automatischer Stornierung
- Konfliktprüfung für Buchungen und Unterkunftssperren
- Verfügbarkeitsprüfung nach Zeitraum und Gästezahl
- direkte Reservierung und Kundenanlage aus dem Arbeitsablauf
- Belegungskalender mit fixierter Unterkunftsspalte
- Unterkunft direkt per Doppelklick aus dem Belegungskalender bearbeiten
- personalisierbare Kalenderdarstellung mit Kalenderwochen, Monats- und Jahreszeilen,
  Wochenend- und Heute-Markierung, Tagesbreite, Statusfilter und Transparenzstufen
- Wechselbelegung: Eine neue Vermietung kann am Abreisetag des vorherigen Vorgangs beginnen
- Statusdarstellung über Transparenz und Kontur: Angebot gestrichelt, Reservierung
  durchgezogen, Buchung deckend und abgeschlossene Buchung transparent grau
- Ansichten von zwei bis sechs Wochen sowie einem bis drei Jahren
- deutsche Datumsformate und direkt beschreibbare Datumsfelder

### Rechnungen und Auswertungen

- gemeinsamer Dokumente-Reiter direkt im Vorgang
- versionierte Angebote mit fortlaufender Nummer, unveränderlichen Snapshots und PDF-Ausgabe
- abgeleiteter Dokumentstatus für erstellte Angebote und Rechnungen
- Rechnung direkt aus einer Buchung oder einem abgeschlossenen Vorgang erstellen
- fortlaufende Rechnungsnummern im Format `R-JJJJ-0001`
- unveränderliche Snapshots von Kunde, Aussteller und Positionen
- PDF-Ausgabe mit SHA-256-Prüfsumme
- Schutz des zugrunde liegenden Vorgangs nach Rechnungsausstellung
- erste Jahresauswertung nach Unterkunft
- integrierte Hilfe zum Arbeitsablauf

### Betrieb und Qualität

- automatische Datenbankmigration beim Start
- technische, rotierende Protokolldatei
- fachliches Audit-Modell für wichtige Änderungen
- künstlicher Demo-Datenbestand
- Schutz vor mehrfachem Programmstart
- Trennung von Entwicklungs- und Produktivdaten über `VERMVIEW_DATA_DIR`

## Noch nicht umgesetzt oder unvollständig

- Pflege und Anzeige des Zahlungsstatus als vollständiger Arbeitsablauf
- manuelle und automatische Backups
- Backup-Manifest, Prüfsummen und geprüfte Wiederherstellung
- Diagnosebericht und Verwaltungsoberfläche
- Dashboard, Suche und weiterführende Filter
- vollständige Tastaturbedienung und Oberflächenpolitur
- PyInstaller-Build, Installation und Updatekonzept
- Anwenderdokumentation für die Auslieferung

Die Navigation enthält bereits den Bereich **Verwaltung**, dieser ist derzeit jedoch nur
vorbereitet. Die priorisierte Planung steht in [TODO.md](TODO.md).

## Daten und Sicherheit

Produktive Daten liegen außerhalb des Git-Projekts, standardmäßig unter
`Dokumente\VermView`. Entwicklungsdaten können in `.local-data` gehalten werden. Datenbanken,
Backups, Rechnungen, Protokolle und lokale Konfigurationen dürfen nicht in Git eingecheckt
werden.

Die Datenbank nutzt Fremdschlüsselprüfung und ein Busy-Timeout. Nummernkreise werden in
derselben Transaktion wie der jeweilige Datensatz fortgeschrieben. Rechnungen speichern
unveränderliche Daten-Snapshots und die Prüfsumme des erzeugten PDFs.

## Start und Prüfung

```powershell
$env:VERMVIEW_DATA_DIR="$PWD\.local-data"
python -m vermview
```

```powershell
pytest
ruff check src tests
```

Letzte lokale Verifikation am 8. November 2026:

- 36 Tests erfolgreich
- Ruff ohne Beanstandungen

## Nächster geplanter Schritt

VermView wird mit einem vollständig neuen, leeren Datenordner vom Erststart bis zum
vollständigen Buchungsablauf getestet. Anschließend werden die dabei gefundenen
Bedienprobleme und fachlichen Lücken gesammelt und als priorisierte nächste Aufgaben in
`TODO.md` übernommen.

## Änderungslog

### 8. November 2026 – Dokumente im Vorgang

- gemeinsamen Dokumente-Reiter im Vorgang ergänzt
- Angebotserstellung mit Nummernkreis `A-JJJJ-0001`, PDF, SHA-256-Prüfsumme und
  unveränderlichen Kunden-, Aussteller- und Leistungs-Snapshots umgesetzt
- mehrere Angebotsstände je Vorgang ermöglicht
- bestehende Rechnungserstellung direkt in den Vorgang integriert
- Dokumentstatus aus vorhandenen Angeboten und Rechnungen abgeleitet
- endgültiges Löschen von Vorgängen mit bereits erstelltem Angebot verhindert
- siebte Datenbankmigration für Angebotsdokumente ergänzt

### 6. November 2026 – Kalender und Buchungsablauf

- zentrale Projektübersicht mit verifiziertem Ist-Stand ergänzt
- priorisierte Aufgabenliste in `TODO.md` ergänzt
- Belegungen als durchgehende Kalenderbalken dargestellt; Start und Ende liegen jeweils in
  der Mitte des Anreise- und Abreisetags
- Vorgangsnummer mittig im sichtbaren Belegungsbalken positioniert
- Vorgangsdialog standardmäßig um rund 20 Prozent verbreitert
- Kalenderbalken über den gesamten Zeitraum zusammengeführt, damit Beschriftungen nicht mehr
  von benachbarten Tageszellen abgeschnitten werden
- Angebote verwenden eine aufgehellte Unterkunftsfarbe statt einer fest vorgegebenen Gelbfarbe
- Abreisetag als möglicher neuer Anreisetag freigegeben und Kalender intern auf halbe Tage
  umgestellt
- Angebot und Reservierung mit 35 Prozent Transparenz dargestellt; Angebot zusätzlich
  gestrichelt, Buchung deckend und abgeschlossene Buchung mit 60 Prozent Transparenz grau
- direkten Statuswechsel Angebot → Buchung, manuelle Behandlung abgelaufener Reservierungen
  und Reaktivierung stornierter Vorgänge ergänzt
- direkten Unterkunftsdialog per Doppelklick auf die Kalenderzeile ergänzt
- lokal gespeicherte Kalendereinstellungen über einen eigenen Darstellungsdialog ergänzt

### 31. Oktober 2026 – Arbeitsablauf, Rechnungen und Auswertungen

- Kalenderaktionen und Bedienung der Belegungsansicht verbessert
- fixierte Unterkunftsspalte und größere Kalenderzeiträume ergänzt
- Rechnungsverwaltung, PDF-Ausgabe und Daten-Snapshots umgesetzt
- erste Jahresauswertung und integrierte Hilfe ergänzt
- Vorgangslebenszyklus und eigene Vermieter-Stammdaten erweitert
- Demo-Daten für langfristige Kalenderansichten ausgebaut
- Vorgangsdialog kompakter gestaltet und deutsche Datumsbedienung verbessert

### 30. Oktober 2026 – Kunden, Vorgänge und Verfügbarkeit

- Kundenverwaltung und sichere Demo-Datenerzeugung ergänzt
- Datenmodell und Verwaltung für Vorgänge und Sperrzeiten umgesetzt
- Verfügbarkeitsprüfung und Konfliktregeln ergänzt
- Belegungskalender zum zentralen Arbeitsbereich gemacht
- Löschen unreferenzierter Vorgänge ergänzt
- unterbrochene Migration der Unterkunftskapazität abgesichert
- Anlage von Unterkünften vereinfacht

### 29. Oktober 2026 – Objekt- und Unterkunftsverwaltung

- Objekt- und Unterkunftsverwaltung ergänzt
- Archivierung, Reaktivierung und geschütztes Löschen von Stammdaten umgesetzt

### 28. Oktober 2026 – Projektgrundlage

- Fachkonzept, Datenmodell, Bedien- und Sicherheitskonzept erstellt
- Python-Projekt, PySide6-Oberfläche und SQLite-Datenbank eingerichtet
- Alembic-Migrationen und Schutz vor Mehrfachstart ergänzt
- erste Eigentümerverwaltung und Rechnungsanforderungen definiert

## Weiterführende Dokumentation

- [README.md](README.md) – Einrichtung, Start und Demo-Daten
- [docs/konzept.md](docs/konzept.md) – fachliches Grundkonzept
- [docs/datenmodell.md](docs/datenmodell.md) – Tabellen und Geschäftsregeln
- [docs/roadmap.md](docs/roadmap.md) – Entwicklungsphasen
- [docs/manueller-testplan.md](docs/manueller-testplan.md) – manueller Testablauf
- [docs/datensicherheit.md](docs/datensicherheit.md) – Speicher- und Sicherheitskonzept
- [docs/rechnungsanforderungen.md](docs/rechnungsanforderungen.md) – Rechnungsanforderungen
