# Abnahmeszenario für VermView

Dieses Szenario liegt vollständig außerhalb der ausgelieferten Anwendung. Es verwendet nur
erfundene Daten und einen eigenen Datenordner. Ein vorhandener Datenbestand wird nicht
überschrieben.

## Datenbestand erzeugen und starten

Im Projektverzeichnis in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_acceptance_scenario .local-data\abnahme
$env:VERMVIEW_DATA_DIR="$PWD\.local-data\abnahme"
.\.venv\Scripts\python.exe -m vermview
```

Für eine Wiederholung wird ein neuer Ordner verwendet, beispielsweise
`.local-data\abnahme-2`. So bleibt jede Abnahme nachvollziehbar und von Produktivdaten getrennt.

## Geführter Rundgang

1. **Dashboard:** Anreisen, Abreisen, Belegung, offene Beträge und Sicherungsstand auf
   Plausibilität prüfen.
2. **Einstellungen:** Dark Mode ein- und ausschalten. Kalendernavigation zunächst auf
   „Einfach“, danach auf „Erweitert“ stellen und die Standardansicht verändern.
3. **Kalender:** Heute-Sprung, Wochenwechsel und freie Datumswahl prüfen. Einen Vorgang
   verschieben, verlängern und mit `Strg+Z` zurücknehmen.
4. **Vorgänge:** Angebot öffnen, als Reservierung und anschließend als Buchung speichern.
   Eine überfällige Reservierungsfrist im Dashboard kontrollieren.
5. **Unterkunftswechsel:** Eine Buchung teilen und den zweiten Teil einer anderen Unterkunft
   zuweisen.
6. **Rechnungen:** Rechnung erstellen, Zahlungsstatus auf „Teilweise bezahlt“ und danach auf
   „Bezahlt“ ändern. PDF öffnen und Prüfsumme kontrollieren lassen.
7. **Stornierung:** Einen Vorgang stornieren und im Kalender mit dem Filter für stornierte
   Vorgänge sichtbar machen.
8. **Auswertungen:** Belegte Tage, Buchungen und Umsatz für das aktuelle Jahr prüfen.
9. **Sicherung:** Unter Verwaltung eine Sicherung anlegen, prüfen und den Speicherort
   kontrollieren. Die Wiederherstellung nur mit einer zusätzlich gesicherten Abnahmedatenbank
   durchführen.

## Abnahmekriterien

- Keine produktiven Daten wurden verwendet oder verändert.
- Alle Seiten öffnen ohne Fehlermeldung bei 1050 × 680 Pixeln.
- Änderungen erscheinen nach dem Speichern sofort in Kalender und Dashboard.
- Konflikte und unzulässige Statuswechsel werden verständlich abgewiesen.
- Erzeugte PDFs lassen sich öffnen und bestehen die Integritätsprüfung.
- Einstellungen bleiben nach einem Neustart erhalten.
- Sicherung und Diagnosebericht werden erfolgreich erzeugt.

Festgestellte Abweichungen werden mit Seite, Handlung, erwartetem und tatsächlichem Ergebnis
notiert.
