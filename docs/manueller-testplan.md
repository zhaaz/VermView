# Manueller Testplan mit Demo-Daten

Die Demo-Datenbank wird in einem eigenen Datenverzeichnis erzeugt und enthält ausschließlich
künstliche Angaben. Für einen frischen Durchlauf wird ein neuer, leerer Ordner verwendet.

## 1. Testbestand und Stammdaten

1. Anwendung mit der Demo-Datenbank starten.
2. Die Bereiche **Unterkünfte**, **Kunden** und **Stammdaten** öffnen.
3. Prüfen, ob 20 Unterkünfte, 5 Kunden und die „VermView Testvermietung GmbH“ vorhanden sind.
4. Einen Stammdatenwert ändern, speichern und den Bereich erneut öffnen.

**Erwartung:** Der geänderte Wert bleibt gespeichert; produktive Daten sind nicht betroffen.

## 2. Kalender über drei Jahre

1. Im Belegungskalender nacheinander **1 Jahr**, **2 Jahre** und **3 Jahre** auswählen.
2. Horizontal durch den Zeitraum scrollen.
3. Einige farbige Angebote, Reservierungen und Buchungen per Doppelklick öffnen.

**Erwartung:** Der angezeigte Endtermin passt zur Auswahl, alle 20 Unterkünfte bleiben sichtbar
und Vorgänge lassen sich aus dem Kalender öffnen.

## 3. Verfügbarkeit und neuer Kunde

1. **Verfügbarkeit prüfen** öffnen.
2. Einen zukünftigen Zeitraum und drei Gäste eingeben.
3. Eine freie Unterkunft auswählen, direkt einen neuen Testkunden anlegen und eine Reservierung
   speichern.

**Erwartung:** Der Kunde erscheint in der Kundenliste, die Reservierung in den Vorgängen und als
farbiger Balken im Kalender.

## 4. Statusablauf und Historie

1. Einen Vorgang mit Status **Angebot** öffnen.
2. Auf **Reservierung** umstellen und speichern.
3. Erneut öffnen, auf **Buchung** umstellen und speichern.
4. Den Vorgang nochmals öffnen und den Reiter **Historie** prüfen.

**Erwartung:** Es werden nur zulässige Folgestatus angeboten. Die Historie zeigt Anlage und beide
Statusänderungen mit Zeitstempel.

## 5. Stornierung und Kalenderabgleich

1. Eine zukünftige Buchung im Kalender öffnen und den Zeitraum merken.
2. Den Status auf **Storniert** setzen und speichern.
3. Für denselben Zeitraum und dieselbe Gästezahl erneut die Verfügbarkeit prüfen.

**Erwartung:** Der stornierte Vorgang bleibt in der Vorgangsliste und seiner Historie erhalten,
verschwindet aus der Belegung und blockiert die Unterkunft nicht mehr.
