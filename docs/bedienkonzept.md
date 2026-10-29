# Bedienkonzept

## Gestaltungsziel

Die Oberfläche soll modern, ruhig und für den täglichen Betrieb schnell erfassbar sein. VermView verwendet PySide6 mit Qt Widgets, ein konsistentes Farbsystem, klare Typografie, großzügige Abstände und verständliche Statusdarstellungen.

## Hauptfenster

Das Fenster besteht aus:

- linker, einklappbarer Navigation
- Kopfbereich mit Seitentitel, Datumssprung und globaler Suche
- zentralem Arbeitsbereich
- dezentem Statusbereich für Speicher-, Backup- und Fehlermeldungen

Geplante Navigation:

1. Übersicht
2. Belegung
3. Vorgänge
4. Kunden
5. Objekte
6. Apartments
7. Eigentümer
8. Rechnungen
9. Auswertungen
10. Verwaltung

## Belegungsansicht

- Apartments als feste Zeilen
- Tage als Spalten
- horizontales Scrollen durch den Zeitraum
- erste Ansicht mit Tagesraster; Wochen- und Monatszoom folgen
- farbige Balken anhand der Apartmentfarbe
- zusätzlicher Status durch Symbol, Kontur oder Muster, damit Farbe nicht die einzige Information ist
- Kunden- oder Gastname im Balken
- deutlich markierte Tagesgrenze und Schaltfläche „Heute“
- Klick auf einen Balken öffnet den Vorgang
- Änderungen erfolgen ausschließlich im Eingabefenster, nicht per Drag-and-drop
- Sperrzeiten werden optisch von Vermietungen unterschieden

## Dialoge

Apartment-, Eigentümer-, Kunden- und Vorgangsdialoge folgen demselben Muster:

- logisch gruppierte Felder
- Pflichtfelder klar gekennzeichnet
- sofort verständliche Validierung
- Speichern nur bei gültigen Daten
- Warnung bei ungespeicherten Änderungen
- Historie eines Vorgangs in einem eigenen Reiter
- archivierte Stammdaten gezielt anzeigen und reaktivieren
- endgültiges Löschen nur nach deutlicher Bestätigung und bei unbenutzten Datensätzen

## Verfügbarkeitsprüfung

Nach Eingabe von Anreise und Abreise werden Apartments in drei Gruppen angezeigt:

- verfügbar
- durch Reservierung oder Buchung belegt
- durch Sperrzeit blockiert

Ein Angebot wird als Hinweis angezeigt, verhindert aber keine neue Buchung.

## Dashboard

Die spätere Übersichtsseite zeigt kompakt:

- heutige und kommende Anreisen
- heutige und kommende Abreisen
- auslaufende Reservierungen
- offene Rechnungen
- letzte Backupprüfung
- technische Warnungen

## Barrierearme Darstellung

- gute Kontraste
- Bedienung per Tastatur für häufige Abläufe
- Farbe nie als einzige Statusinformation
- skalierbare Schrift und sinnvolle Mindestgrößen
- verständliche deutsche Beschriftungen statt technischer Begriffe
