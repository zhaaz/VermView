# Bedienkonzept

## Gestaltungsziel

Die Oberfläche soll modern, ruhig und für den täglichen Betrieb schnell erfassbar sein. VermView verwendet PySide6 mit Qt Widgets, ein konsistentes Farbsystem, klare Typografie, großzügige Abstände und verständliche Statusdarstellungen.

## Hauptfenster

Das Fenster besteht aus:

- linker, einklappbarer Navigation
- Kopfbereich mit Seitentitel, Datumssprung und globaler Suche
- zentralem Arbeitsbereich
- dezentem Statusbereich für Speicher-, Backup- und Fehlermeldungen

Navigation der Basisversion:

1. Belegung
2. Vorgänge
3. Kunden
4. Unterkünfte
5. Rechnungen
6. Auswertungen
7. Verwaltung

Objekte und Eigentümer werden als optionale Informationen direkt im Unterkunftsdialog gepflegt. Eigene Verwaltungsseiten können später wieder eingeblendet werden.

## Belegungsansicht

- Unterkünfte als feste Zeilen
- Tage als Spalten
- horizontales Scrollen durch den Zeitraum
- kompakte Zeilen für den gleichzeitigen Überblick über möglichst viele Unterkünfte
- erste Ansicht mit Tagesraster; Wochen- und Monatszoom folgen
- farbige Balken anhand der Apartmentfarbe
- zusätzlicher Status durch Symbol, Kontur oder Muster, damit Farbe nicht die einzige Information ist
- Kunden- oder Gastname im Balken
- deutlich markierte Tagesgrenze und Schaltfläche „Heute“
- Klick auf einen Balken öffnet den Vorgang
- Änderungen erfolgen ausschließlich im Eingabefenster, nicht per Drag-and-drop
- Sperrzeiten werden optisch von Vermietungen unterschieden

## Dialoge

Unterkunfts-, Eigentümer-, Kunden- und Vorgangsdialoge folgen demselben Muster:

- logisch gruppierte Felder
- Pflichtfelder klar gekennzeichnet
- Datumsfelder erlauben direkte Tastatureingabe im Format TT.MM.JJJJ und Kalenderauswahl
- zusammengehörige Felder werden auf kleineren Bildschirmen platzsparend nebeneinander angeordnet
- sofort verständliche Validierung
- Speichern nur bei gültigen Daten
- Warnung bei ungespeicherten Änderungen
- Historie eines Vorgangs in einem eigenen Reiter
- vollständige Kundenzusammenfassung im Vorgang und direkter Zugang zum Kundendialog
- archivierte Stammdaten gezielt anzeigen und reaktivieren
- endgültiges Löschen nur nach deutlicher Bestätigung und bei unbenutzten Datensätzen

## Verfügbarkeitsprüfung

Die Verfügbarkeitsprüfung öffnet ein eigenes Fenster, damit der Kalender den verfügbaren Platz vollständig nutzen kann. Nach Eingabe von Anreise, Abreise und Gästezahl werden passende freie Unterkünfte angezeigt und können direkt reserviert werden. Im anschließenden Schritt wird ein vorhandener Kunde gewählt oder ein neuer Kunde unmittelbar erfasst und automatisch in die Reservierung übernommen.

Die Prüfung unterscheidet fachlich:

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
