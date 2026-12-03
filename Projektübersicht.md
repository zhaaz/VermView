# VermView – Projektübersicht

**Stand:** 2. Dezember 2026
**Version:** 0.1.0  
**Status:** Lauffähiger lokaler Prototyp; Kernfunktionen für Stammdaten, Belegung,
Vorgänge, Rechnungen sowie Backup und Wiederherstellung sind umgesetzt. Die plattformübergreifende
Auslieferung und weitere Release-Stabilisierung fehlen noch.

## Ziel des Projekts

VermView ist eine lokale Windows- und macOS-Einzelplatzanwendung zur Verwaltung von bis zu etwa
30 Unterkünften. Die Anwendung unterstützt den vollständigen Arbeitsablauf von der
Verfügbarkeitsprüfung über Reservierung und Buchung bis zur Rechnung und Auswertung.

## Technischer Überblick

| Bereich | Umsetzung |
|---|---|
| Sprache | Python 3.12 bis 3.14 |
| Oberfläche | PySide6 |
| Datenbank | SQLite mit SQLAlchemy |
| Migrationen | Alembic, aktuell 9 versionierte Migrationen |
| PDF-Ausgabe | ReportLab-basierte Angebots-, Rechnungs- und Stornoerzeugung |
| Tests | pytest, aktuell 68 Tests |
| Codequalität | Ruff |
| Paketierung | PyInstaller; Windows-Installer lokal gebaut und geprüft, macOS-Build vorbereitet |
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

- fachlicher Ablauf Anfrage → Buchung → Ausgecheckt; Stornierung nach Buchung
- direkte und über Booking.com eingegangene Buchungen mit eigener Kalenderfarbe
- geführte Statuswechsel mit sichtbarer Historie
- direkter Wechsel von Angebot zu Buchung sowie konfliktgeprüfte Reaktivierung stornierter
  Vorgänge
- optionale Reservierungsfrist mit Hinweis statt automatischer Stornierung
- Konfliktprüfung für Buchungen und Unterkunftssperren
- alle aktiven Vorgänge einschließlich Anfragen blockieren Überschneidungen; Abreise und neue
  Anreise am selben Kalendertag bleiben ausdrücklich zulässig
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
- Kalender V2 als primäre, parallel zum alten Kalender testbare Arbeitsoberfläche
- kompakter zweizeiliger Kalenderkopf mit Monat/Jahr sowie Wochentag und Tagesnummer
- bundesweite deutsche Feiertage, Wochenenden und heutiger Tag hervorgehoben
- Vorgänge durch Aufziehen eines Zeitraums anlegen
- Vorgänge per Drag-and-drop verschieben und an beiden Rändern verlängern oder verkürzen
- direkte Speicherung von Kalenderbewegungen mit Rückgängig über `Strg+Z`
- Vorgänge für Apartmentwechsel in zwei verknüpfte Teilvorgänge aufteilen
- stornierte Vorgänge standardmäßig ausgeblendet und optional gelb einblendbar
- Apartmentfarben auf eine schmale Kennzeichnung begrenzt
- bearbeitbare Kalenderkategorien mit Farbe, Symbol, Aktivstatus und Sperrverhalten
- Light- und Dark-Mode
- optionales, nur in leere Projekte ladbares Kalender-Testdatenpaket

### Rechnungen und Auswertungen

- gemeinsamer Dokumente-Reiter direkt im Vorgang
- versionierte Angebote mit fortlaufender Nummer, unveränderlichen Snapshots und PDF-Ausgabe
- abgeleiteter Dokumentstatus für erstellte Angebote und Rechnungen
- Rechnung direkt aus einer Buchung oder einem abgeschlossenen Vorgang erstellen
- fortlaufende Rechnungsnummern im Format `R-JJJJ-0001`
- unveränderliche Snapshots von Kunde, Aussteller und Positionen
- frei bearbeitbare Positionen mit Menge, Einheit, Brutto-Einzelpreis und Steuersatz je Position
- unverbindliche PDF-Vorschau ohne Nummernverbrauch oder Datenbankeintrag
- Rechnungsentwurf übernimmt standardmäßig die Positionen des neuesten Angebots
- verbindlich erstellte Rechnungen sind unveränderlich und können nur über eine separate,
  ebenfalls unveränderliche Stornorechnung aufgehoben werden
- Steuerzusammenfassung für gemischte Steuersätze innerhalb eines Dokuments
- PDF-Ausgabe mit SHA-256-Prüfsumme
- Schutz des zugrunde liegenden Vorgangs nach Rechnungsausstellung
- Zahlungsstatus offen, teilweise bezahlt und bezahlt mit Datum, Notiz und Audit-Eintrag
- erste Jahresauswertung nach Unterkunft
- integrierte Hilfe zum Arbeitsablauf

### Betrieb und Qualität

- automatische Datenbankmigration beim Start
- technische, rotierende Protokolldatei
- fachliches Audit-Modell für wichtige Änderungen
- künstlicher Demo-Datenbestand
- Schutz vor mehrfachem Programmstart
- Trennung von Entwicklungs- und Produktivdaten über `VERMVIEW_DATA_DIR`
- manuelle und tägliche automatische Sicherungen sowie Sicherung vor Migrationen
- Backup-Manifest mit Versionen, Dateigrößen und SHA-256-Prüfsummen
- validierte Wiederherstellung mit Datenbankprüfung und Rückfallsicherung

## Noch nicht umgesetzt oder unvollständig

- Aufbewahrungsregeln und getrenntes externes Sicherungsziel
- Diagnosebericht
- Dashboard, Suche und weiterführende Filter
- vollständige Tastaturbedienung und Oberflächenpolitur
- Prüfung auf sauberen Windows- und macOS-Zielsystemen
- macOS-Signierung und Apple-Notarisierung
- Windows-Code-Signierung für eine öffentliche Weitergabe

Der Bereich **Verwaltung** ermöglicht das Erstellen, Prüfen und Wiederherstellen von
Datensicherungen. Die priorisierte Planung steht in [TODO.md](TODO.md).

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

Letzte lokale Verifikation am 2. Dezember 2026:

- 68 Tests erfolgreich
- Ruff ohne Beanstandungen
- Windows-PyInstaller-Build erfolgreich gestartet
- Windows-Installer erfolgreich installiert, gestartet und deinstalliert
- alle historischen Schemaversionen erfolgreich auf `20261202_10` migriert

## Nächster geplanter Schritt

Kalender V2 wird einmal mit einem vollständig leeren Projekt und einmal mit dem integrierten
Testdatenpaket manuell geprüft. Auffälligkeiten bei Aufziehen, Verschieben, Größenänderung,
Teilen, Dark Mode und kleinen Laptop-Auflösungen werden anschließend priorisiert.

## Änderungslog

### 2. Dezember 2026 – Datensicherheit, Zahlungen und Auslieferung

- manuelle, externe und tägliche automatische Sicherungen ergänzt
- Manifest, Prüfsummen, Integritätsprüfung und validierte Wiederherstellung umgesetzt
- konservative Aufbewahrung der letzten 30 täglichen Automatiksicherungen festgelegt
- Zahlungsstatus, Zahlungsdatum, interne Zahlungsnotiz und Audit-Einträge ergänzt
- datensparsamen Diagnosebericht implementiert
- zehnte Datenbankmigration und Upgrade-Tests aller historischen Schemastände ergänzt
- PyInstaller-Konfiguration für Windows und macOS erstellt
- Windows-Setup gebaut sowie Installation, Programmstart und Deinstallation geprüft
- macOS-DMG-, Signierungs-, Notarisierungs- und nativen CI-Buildablauf vorbereitet
- Kurzanleitung sowie Release-, Update- und Rollback-Dokumentation ergänzt

### 14. November 2026 – Angebots-, Rechnungs- und Stornoablauf

- gemeinsamen Positionseditor für Angebote und Rechnungen ergänzt
- manuelle Positionen mit Menge, Einheit, Brutto-Einzelpreis und individuellem Steuersatz
  ermöglicht
- PDF-Vorschau als klar gekennzeichneten Entwurf ohne Dokumentnummer und Datenbankänderung
  umgesetzt
- Rechnungspositionen standardmäßig aus dem neuesten Angebot des Vorgangs übernommen
- verbindliche Rechnungserstellung weiterhin als unveränderlichen Snapshot ausgeführt
- separate, unveränderliche Stornorechnung mit optionalem Stornierungsgrund ergänzt
- Dokumentenlisten und Rechnungsübersicht um Stornostatus und Stornoaktion erweitert
- PDF-Ausgabe auf ReportLab umgestellt und Angebots-, Vorschau-, Rechnungs- sowie
  Stornolayout visuell geprüft
- neunte Datenbankmigration und Test für gemischte Steuersätze, Vorschau, Angebotsübernahme
  und Stornierung ergänzt

### 13. November 2026 – Kalender V2

- bisherigen Projektstand vor Beginn als Commit `0af9cc1` gesichert
- Kalender V2 als neue primäre, separat testbare Oberfläche ergänzt
- zweizeiligen Tageskopf, bundesweite Feiertage und kompakte Laptop-Darstellung umgesetzt
- Aufziehen, Drag-and-drop, Größenänderung, Doppelklick und direktes Speichern ergänzt
- Rückgängig-Funktion für Verschieben und Größenänderung über `Strg+Z` umgesetzt
- Aufteilung eines Vorgangs auf zwei verknüpfte Apartmentaufenthalte ergänzt
- Buchungsquelle `Direkt` beziehungsweise `Booking.com` und zugehörige Farben ergänzt
- konfigurierbare Kalenderkategorien und Dark Mode ergänzt
- geschütztes Testdatenpaket für leere Projekte direkt im Kalender bereitgestellt
- achte Datenbankmigration und vier zusätzliche V2-Tests ergänzt
- Kalenderzeilen und Vorgangsbalken für kleine Bildschirme kompakter gestaltet
- mehrfaches Öffnen des Vorgangsdialogs nach einer Bereichsauswahl verhindert
- Dark-Mode-Kontraste für Titel, Dialogflächen, Gruppen, Tabs, Tabellen und deaktivierte
  Bedienelemente korrigiert
- Dropdown-Listen im Dark Mode mit lesbaren Normal-, Hover- und Auswahlzuständen ergänzt
- Heute- und Feiertagsmarkierung im dunklen Kalender dezenter gestaltet
- horizontales Verschieben des Kalenderbereichs mit gedrückter mittlerer Maustaste ergänzt
- leere optische Zusatzzeile unterhalb der letzten Unterkunft entfernt
- Kalenderstandard auf ein Jahr gesetzt und Zwei-Jahres-Ansicht ergänzt
- Heute-Markierung wie Feiertage über die gesamte Spalte geführt, jedoch dezent blau
- überflüssige Zurück-/Weiter-Navigation entfernt; „Heute“ fährt innerhalb des bestehenden
  Kalenderzeitraums zur heutigen Spalte als erster sichtbarer Tagesspalte
- zentrale sitzungsweite Rückgängig-/Wiederholen-Historie mit `Strg+Z` und `Strg+Y` ergänzt
- Anlegen, Bearbeiten, Statuswechsel, Verschieben, Größenänderung und Teilen von Vorgängen
  reversibel umgesetzt; ursprüngliche Vorgangs-ID und Nummer bleiben beim Wiederholen erhalten
- Kunden- und Unterkunftsanlage, Änderungen, Archivierung und Reaktivierung sowie Änderungen
  der eigenen Stammdaten in die gemeinsame Historie aufgenommen
- Aktionsmeldungen und verständliche Fehler bei nicht mehr rückgängig machbaren Aktionen ergänzt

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
