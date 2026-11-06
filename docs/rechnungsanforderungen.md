# Rechnungsanforderungen aus der Musterrechnung

Die bereitgestellte Rechnung dient als fachliche Referenz, nicht als unveränderliche Gestaltungsvorlage. VermView soll die Inhalte übernehmen, das Layout aber später übersichtlicher und moderner gestalten.

## Erkannte Stammdaten

### Rechnungsaussteller

Der Rechnungsaussteller ist von den Apartment-Eigentümern getrennt. Benötigt werden:

- vollständiger Firmenname und Rechtsform
- postalische Anschrift
- Telefon/Mobilnummer und E-Mail
- Umsatzsteuer-ID und Steuernummer
- Handelsregister und Registernummer
- Geschäftsführung
- Bankname, IBAN und BIC

Diese Daten werden bei Ausstellung als unveränderlicher Snapshot in der Rechnung gespeichert.

### Objekt und Apartment

- Objektbezeichnung und vollständige Objektanschrift
- Apartmentbezeichnung
- Hinweise wie Nichtraucher, Frühstück oder Personenzahl
- objekt- oder apartmentspezifische Gastinformationen

Mehrere Apartments können zu demselben Objekt gehören.

## Rechnungsdaten

- Rechnungsnummer; die Vorlage verwendet das Muster `JJ-laufende Nummer`
- Rechnungsdatum
- Rechnungsempfänger mit vollständiger Anschrift
- optionaler Bezug auf Buchung, E-Mail oder Auftrag
- Leistungszeitraum
- Gast bzw. Personenzahl

## Positionen und Steuern

Eine Rechnung benötigt frei strukturierbare Positionen mit:

- Beschreibung
- Menge und Einheit, z. B. Nächte
- Einzelpreis
- Nettobetrag, Steuerbetrag und Bruttobetrag
- Umsatzsteuersatz je Position

Die Musterrechnung enthält eine Unterkunftsposition und eine gesonderte Beherbergungsteuer. VermView darf deshalb keinen einzelnen globalen Steuersatz fest im Programm hinterlegen.

Die Beherbergungsteuer soll konfigurierbar als Prozentsatz einer definierten Bemessungsgrundlage berechnet werden können und als eigene Rechnungsposition erscheinen.

## Zeitlogik

Der Abreisetag steht wieder für eine neue Anreise zur Verfügung. Die berechneten Nächte
entsprechen der Datumsdifferenz. Beispiel:

- Aufenthalt 23.10. bis 01.11.
- 9 berechnete Nächte
- eine neue Vermietung darf am 01.11. beginnen

Reinigungs- oder Übergabezeiten, die einen Wechsel am selben Tag verhindern, werden als
Sperrzeit geführt.

## Summen

- Zwischensumme
- Gesamtsumme
- Steueraufschlüsselung je Steuersatz
- Netto-, Steuer- und Bruttosumme
- gesonderte Darstellung der Beherbergungsteuer

## Zahlung und Zusatztexte

- Zahlungsziel, z. B. sofort
- Zahlungsempfänger und Bankverbindung
- Aufbewahrungshinweis
- optionale zweite Seite mit Objektregeln, Check-out-Informationen, Zusatzleistungen, Stornobedingungen und AGB-Hinweis

## Abgrenzung

Die in den PDF-Metadaten erwähnte TSE ist für VermView zunächst nicht relevant, da Version 1 keine Kasse und keine Zahlungsabwicklung enthält.
