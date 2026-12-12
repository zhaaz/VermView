# Versionshistorie

## 0.2.1 – 12. Dezember 2026

- Flacherer Kalenderkopf für mehr sichtbare Unterkünfte.
- Einzelne Buchungen können per Rechtsklick eine eigene Kalenderfarbe erhalten.
  Diese Farben werden lokal gespeichert. Die Standardfarbe lässt sich jederzeit wiederherstellen.

## 0.2.0 – 4. Dezember 2026

- Obere Navigation mit beschrifteten Reitern und eigener Seite „Über VermView“.
- Kompakter Kalenderkopf mit Heute- und Datumssprung, breiterem Datumsfeld
  und zusammengefassten Kalenderaktionen.
- Frei wählbare Kalenderfarben und sofortiges Speichern der Einstellungen.
- Einheitliche Button-Größen in Kalender und Einstellungen.
- Verbesserungen für Kontrast und Feldhöhen in macOS-Dialogen.
  Die Sichtprüfung auf einem Mac steht noch aus.

## 0.1.0 – 3. Dezember 2026

- Erste Testfassung mit Kalender, Dashboard, Vorgängen, Angeboten, Rechnungen
  und Datensicherung.
- macOS-Testpakete für Apple Silicon und Intel mit einseitiger Testanleitung.
- Quellstand: `v0.1.0-test.1`.

## Ältere Stände wieder öffnen

Jeder Versions-Tag markiert den zugehörigen Quellstand. Für die Weitergabe
zusätzlich die fertigen Pakete pro Version und Plattform separat archivieren.

Mit Git lässt sich ein alter Stand in einem separaten Ordner öffnen:

```powershell
git worktree add --detach ..\VermView-0.1.0 v0.1.0-test.1
```

Zum Testen einer älteren Version einen separaten Datenordner verwenden.
Für eine Rückkehr im Betrieb eine Sicherung aus dem passenden Versionsstand
bereithalten. Ein Quellcode-Tag stellt keine Datenbank oder Dokumente wieder her.
