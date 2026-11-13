# Datenmodell

Das Datenmodell wird mit SQLAlchemy abgebildet und über Alembic versioniert. Jede fachliche Tabelle erhält eine stabile technische ID sowie Erstellungs- und Änderungszeitpunkte.

## Zentrale Tabellen

### owners

Eigentümer werden unabhängig von Apartments gepflegt, da eine Person oder Firma mehrere Apartments besitzen kann.

| Feld | Zweck |
|---|---|
| id | interne ID |
| owner_number | eindeutige Eigentümernummer |
| owner_type | Privatperson oder Firma |
| company_name | optionaler Firmenname |
| first_name, last_name | Name bei Privatperson |
| contact_person | optionaler Ansprechpartner |
| email | E-Mail-Adresse |
| phone | Telefonnummer |
| mobile | Mobilnummer |
| street, house_number | Straße und Hausnummer |
| address_extra | optionaler Anschriftzusatz |
| postal_code, city, country | Postleitzahl, Ort und Land |
| notes | interne Notizen |
| is_active | aktiv oder archiviert |
| created_at, updated_at | Zeitstempel |

Eigentümer sind optionale Zusatzinformationen einer Unterkunft. Eine Zuordnung kann direkt im Unterkunftsdialog angelegt, geändert oder entfernt werden. Eine spätere Eigentümerhistorie mit Gültigkeitszeiträumen kann ergänzt werden, ohne die Eigentümerstammdaten zu verändern.

### properties

Objekte/Standorte werden getrennt von Apartments gepflegt, weil mehrere Apartments dieselbe Anschrift und dieselben Hinweise verwenden können.

| Feld | Zweck |
|---|---|
| id | interne ID |
| code | eindeutige Kurzbezeichnung |
| name | Anzeigename des Objekts |
| street, house_number | Straße und Hausnummer |
| address_extra | optionaler Anschriftzusatz |
| postal_code, city, country | Postleitzahl, Ort und Land |
| guest_information | objektbezogene Hinweise für Dokumente |
| notes | interne Notizen |
| is_active | aktiv oder archiviert |
| created_at, updated_at | Zeitstempel |

### apartments

| Feld | Zweck |
|---|---|
| id | interne ID |
| code | eindeutige Nummer oder Kurzbezeichnung |
| name | Anzeigename |
| owner_id | optionaler aktueller Eigentümer; intern über eine unsichtbare Leerzuordnung abgebildet |
| property_id | optionales Objekt/Standort; intern über eine unsichtbare Leerzuordnung abgebildet |
| color | Farbe im Belegungskalender |
| description | Beschreibung |
| size_sqm | optionale Größe |
| equipment | Ausstattung |
| notes | interne Notizen |
| is_active | aktive Nutzung oder archiviert |
| created_at, updated_at | Zeitstempel |

Unterkünfte werden archiviert und nicht gelöscht, sobald Vorgänge mit ihnen verbunden sind. Objekt und Eigentümer können leer bleiben oder später ergänzt werden.

### customers

| Feld | Zweck |
|---|---|
| id | interne ID |
| customer_number | eindeutige Kundennummer |
| customer_type | Privatperson oder Firma |
| company_name | optionaler Firmenname |
| first_name, last_name | Name des Privatkunden |
| contact_person | optionaler Ansprechpartner bei Firmen |
| email | E-Mail-Adresse |
| phone | Telefonnummer |
| mobile | Mobilnummer |
| street, house_number | Straße und Hausnummer der Rechnungsanschrift |
| address_extra | optionaler Anschriftzusatz |
| postal_code, city, country | Postleitzahl, Ort und Land |
| notes | interne Notizen |
| is_active | aktiv oder archiviert |
| created_at, updated_at | Zeitstempel |

Kundennummern werden automatisch im Format `K-0001` vergeben. Archivierte Kunden können
reaktiviert werden. Ein noch nicht in Vorgängen verwendeter Kunde kann nach ausdrücklicher
Bestätigung endgültig gelöscht werden; die Löschung bleibt im Audit-Protokoll nachvollziehbar.

### bookings

Diese Tabelle bildet Angebote, Reservierungen, Buchungen und abgeschlossene oder stornierte Aufenthalte ab.

| Feld | Zweck |
|---|---|
| id | interne ID |
| booking_number | eindeutige Vorgangsnummer |
| apartment_id | Apartment |
| customer_id | Vertragspartner/Rechnungsempfänger |
| status | offer, reserved, booked, completed oder cancelled |
| arrival_date | erster belegter Tag |
| departure_date | Abreisetag; an diesem Tag darf ein neuer Vorgang beginnen |
| total_net | vereinbarter Nettobetrag |
| tax_rate | bei Erstellung verwendeter Steuersatz |
| total_gross | vereinbarter Bruttobetrag |
| guest_name | optionaler abweichender Gast |
| guest_count | Anzahl der Gäste |
| billable_nights | berechnete Nächte; unabhängig von blockierten Kalendertagen |
| reservation_expires_at | optionale Wiedervorlage |
| payment_status | open, partial oder paid |
| payment_date | optionales Zahlungsdatum |
| notes | interne Notizen |
| created_at, updated_at | Zeitstempel |

Beträge werden als Dezimalwerte und niemals als Gleitkommazahlen gespeichert.
Vorgangsnummern werden transaktional über `number_sequences` im Format `V-0001` vergeben.
Statuswerte, Beträge, Gästezahl und Datumsreihenfolge werden zusätzlich durch
Datenbank-Constraints abgesichert.

Der reguläre Statusablauf lautet Angebot → Reservierung → Buchung → Abgeschlossen. Ein
Angebot darf auch direkt in eine Buchung überführt werden. Angebot, Reservierung und Buchung
können storniert werden. Eine Stornierung kann wieder als Angebot, Reservierung oder Buchung
reaktiviert werden; dabei wird die Verfügbarkeit erneut geprüft. Abgeschlossen bleibt ein
Endzustand. Jede Änderung wird im Audit-Protokoll festgehalten und im Vorgangsdialog als
Historie angezeigt.

Eine Reservierungsfrist ist optional. Nach Ablauf bleibt die Reservierung unverändert bestehen
und blockiert weiterhin den Zeitraum. VermView zeigt einen Hinweis an; eine Stornierung muss
bewusst durch den Benutzer erfolgen.

### business_profiles

Diese einzelne Zeile enthält die eigenen Absenderdaten für spätere Angebote und Rechnungen:
Firma oder Name, Anschrift, Kontakt, Steuerangaben, Bankverbindung und einen optionalen
Dokumenthinweis. Änderungen werden protokolliert. Bei der späteren Dokumenterstellung werden
diese Angaben als unveränderlicher Snapshot in das jeweilige Dokument übernommen.

### apartment_blocks

| Feld | Zweck |
|---|---|
| id | interne ID |
| apartment_id | gesperrtes Apartment |
| start_date, end_date | vollständig blockierter Zeitraum, beide Tage einschließlich |
| reason | Reinigung, Reparatur, Eigennutzung oder Sonstiges |
| notes | interne Notiz |
| created_at, updated_at | Zeitstempel |

### invoices

| Feld | Zweck |
|---|---|
| id | interne ID |
| invoice_number | fortlaufende, eindeutige Rechnungsnummer |
| booking_id | Ursprungsbuchung |
| issued_at | Ausstellungszeitpunkt |
| service_start, service_end | Leistungszeitraum |
| net_amount, tax_rate, tax_amount, gross_amount | festgeschriebene Beträge |
| customer_snapshot | unveränderliche Rechnungsanschrift |
| issuer_snapshot | unveränderliche Vermieterdaten |
| line_items_snapshot | unveränderliche Positionen mit Menge, Einheit, Einzelpreis und Steuersatz |
| pdf_path | gespeicherte PDF-Datei |
| document_hash | Prüfsumme des PDFs |
| created_at | Zeitstempel |

Rechnungsnummern werden erst bei der endgültigen Ausstellung innerhalb einer Datenbanktransaktion
im Format `R-JJJJ-0001` vergeben. Beim Ausstellen werden Kunden- und Absenderdaten sowie die
Rechnungsposition unveränderlich gespeichert und eine PDF-Datei mit SHA-256-Prüfsumme erzeugt.
Der zugrunde liegende Vorgang ist danach gegen Bearbeitung und Löschung geschützt.

### offers

| Feld | Zweck |
|---|---|
| id | interne ID |
| offer_number | fortlaufende, eindeutige Angebotsnummer |
| booking_id | zugehöriger Vorgang |
| issued_at | Erstellungszeitpunkt |
| service_start, service_end | angebotener Zeitraum |
| gross_amount | festgeschriebener Gesamtpreis |
| customer_snapshot | unveränderliche Kunden- und Anschriftdaten |
| issuer_snapshot | unveränderliche Absenderdaten |
| line_items_snapshot | unveränderliche Leistungspositionen |
| pdf_path | gespeicherte PDF-Datei |
| document_hash | SHA-256-Prüfsumme des PDFs |
| created_at | Zeitstempel |

Angebote erhalten eine Nummer im Format `A-JJJJ-0001`. Mehrere Angebotsstände pro Vorgang
sind zulässig; bestehende Dokumente werden nicht überschrieben. Das Erstellen eines Angebots
ändert den Vorgangsstatus nicht. Vorgänge mit Angebotsdokumenten können weiterbearbeitet und
storniert, aber nicht mehr endgültig gelöscht werden.

### audit_events

| Feld | Zweck |
|---|---|
| id | interne ID |
| occurred_at | Zeitpunkt |
| category | fachliche Kategorie |
| action | Aktion |
| entity_type, entity_id | betroffener Datensatz |
| summary | lesbare Zusammenfassung |
| changes_json | strukturierte Änderungen |
| app_version | Programmversion |

Audit-Einträge werden über die normale Oberfläche nicht geändert oder gelöscht.

### app_settings und number_sequences

- Standardsteuersätze, optionale Beherbergungsteuer und lokale Einstellungen
- sichere Zähler für Vorgangs-, Kunden- und Rechnungsnummern
- keine Passwörter oder Geheimnisse im Klartext

Die Zähler werden in derselben Datenbanktransaktion wie der zugehörige Vorgang erhöht. Ein
fehlgeschlagener Speichervorgang verbraucht dadurch keine Nummer.

## Konfliktregel

Zwei blockierende Vorgänge überschneiden sich, wenn:

`existing.start < new.end AND existing.end > new.start`

Der Abreisetag ist nicht mehr vollständig blockiert. Eine Folgebuchung darf genau am
Abreisetag des vorherigen Vorgangs beginnen. Angebote und stornierte Vorgänge werden bei
dieser Prüfung ignoriert. Sperrzeiten bleiben dagegen einschließlich ihres Enddatums
ganztägig blockierend. Die Prüfung erfolgt in der Fachlogik und erneut innerhalb der
Speichertransaktion.

## Archivierungs- und Löschregeln

Archivierte Stammdaten können reaktiviert werden. Eine Unterkunft kann reaktiviert werden, wenn ihre optional zugeordneten Angaben aktiv sind.

Fachlich verwendete Datensätze werden grundsätzlich archiviert oder storniert. Harte Löschungen sind nur bei irrtümlich angelegten, noch unreferenzierten Stammdaten vorgesehen und werden protokolliert:

- Eigentümer dürfen nur ohne zugeordnete aktive oder archivierte Unterkünfte gelöscht werden.
- Objekte dürfen nur ohne zugeordnete aktive oder archivierte Unterkünfte gelöscht werden.
- Unterkünfte dürfen nur gelöscht werden, solange keine Vorgänge, Sperrzeiten oder Rechnungen darauf verweisen.
