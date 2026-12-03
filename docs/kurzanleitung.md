# VermView – Kurzanleitung

## Installation

### Windows

Den bereitgestellten `VermView-…-Setup.exe` starten und den Anweisungen folgen. Für die
Installation sind standardmäßig keine Administratorrechte erforderlich. Die produktiven Daten
liegen getrennt vom Programm unter `Dokumente\VermView` und bleiben bei einer Deinstallation
erhalten.

### Apple macOS

Die bereitgestellte `.dmg`-Datei öffnen und `VermView.app` in den Ordner **Programme** ziehen.
Für eine öffentliche Weitergabe muss das Paket mit einer Apple Developer ID signiert und von
Apple notarisiert sein. Produktive Daten liegen unter `Dokumente/VermView`.

## Erster Start

Beim ersten Start legt VermView die Ordnerstruktur und eine leere Datenbank automatisch an.
Danach in dieser Reihenfolge vorgehen:

1. Unter **Stammdaten** die Angaben des Rechnungsausstellers und die Bankverbindung erfassen.
2. Unter **Unterkünfte** Eigentümer, Objekt und mindestens eine Unterkunft anlegen.
3. Unter **Kunden** die ersten Kunden erfassen.
4. Im **Kalender** einen Zeitraum aufziehen und Anfrage, Reservierung oder Buchung anlegen.

Die Funktion **Testdaten laden** im Kalender darf nur in einem leeren Datenbestand verwendet
werden und enthält ausschließlich erfundene Angaben.

## Kalender und Vorgänge

- Einen freien Zeitraum mit gedrückter Maustaste aufziehen, um einen Vorgang anzulegen.
- Einen Balken ziehen, um Zeitraum oder Unterkunft zu ändern.
- An den Balkenrändern ziehen, um Anreise oder Abreise anzupassen.
- Doppelklick öffnet den Vorgang; Rechtsklick ermöglicht das Teilen bei einem Unterkunftswechsel.
- `Strg+Z` macht die letzte reversible Änderung rückgängig, `Strg+Y` stellt sie wieder her.
- Stornierte Vorgänge können über den Kalenderfilter eingeblendet werden.

## Angebote, Rechnungen und Zahlungen

Angebote und Rechnungen werden im Reiter **Dokumente** eines Vorgangs erstellt. Vor der
verbindlichen Erstellung kann eine Vorschau geprüft werden. Ausgestellte Rechnungen sind
unveränderlich; eine Aufhebung erfolgt über eine eigene Stornorechnung.

Unter **Rechnungen → Zahlung bearbeiten** stehen die Zustände **Offen**, **Teilweise bezahlt**
und **Bezahlt** zur Verfügung. Zahlungsdatum und interne Notiz sind optional und erscheinen
nicht auf dem Rechnungs-PDF.

## Datensicherung

VermView erstellt beim ersten Start eines Tages und vor einer Datenbankmigration automatisch
eine Sicherung. Zusätzlich regelmäßig unter **Verwaltung**:

1. **Sicherung erstellen** für einen Stand im VermView-Datenordner verwenden.
2. **Extern speichern unter …** wählen und die Datei auf einem anderen Datenträger oder an einem
   logisch getrennten Speicherort ablegen.
3. Mit **Sicherung prüfen** kann eine `.vvbackup`-Datei jederzeit kontrolliert werden.

Eine lokale Sicherung auf demselben Computer schützt nicht vor Defekt, Diebstahl oder
Schadsoftware.

Die letzten 30 täglichen Automatiksicherungen werden aufbewahrt. Manuelle, externe und
Vor-Migrations-Sicherungen löscht VermView nicht automatisch.

## Wiederherstellung

Unter **Verwaltung → Sicherung wiederherstellen** die gewünschte `.vvbackup`-Datei auswählen.
VermView prüft Manifest, Prüfsummen und Datenbankintegrität zunächst in einem separaten Bereich.
Vor dem Austausch wird automatisch eine Rückfallsicherung des aktuellen Stands erstellt. Nach
erfolgreicher Wiederherstellung beendet sich VermView und muss neu gestartet werden.

## Diagnose

Unter **Verwaltung → Diagnosebericht erstellen** lässt sich ein technischer JSON-Bericht für die
Fehlersuche erzeugen. Er enthält keine Kunden-, Eigentümer-, Buchungs- oder Dokumentinhalte und
keine vollständigen Dateipfade.
