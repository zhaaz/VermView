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

In Version 1 besitzt jedes Apartment genau einen aktuellen Eigentümer. Die Zuordnung kann geändert werden. Eine spätere Eigentümerhistorie mit Gültigkeitszeiträumen kann ergänzt werden, ohne die Eigentümerstammdaten zu verändern. Ein Eigentümer, der noch einem aktiven Apartment zugeordnet ist, kann nicht archiviert werden.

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
| owner_id | verpflichtender aktueller Eigentümer |
| property_id | zugehöriges Objekt/Standort |
| color | Farbe im Belegungskalender |
| description | Beschreibung |
| size_sqm | optionale Größe |
| equipment | Ausstattung |
| notes | interne Notizen |
| is_active | aktive Nutzung oder archiviert |
| created_at, updated_at | Zeitstempel |

Apartments werden archiviert und nicht gelöscht, sobald Vorgänge mit ihnen verbunden sind.
Jedes Apartment muss außerdem einem aktiven Objekt zugeordnet sein. Objekte mit aktiven Apartments können nicht archiviert werden.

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
| departure_date | letzter vollständig blockierter Tag (einschließlich) |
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

Rechnungsnummern werden erst bei der endgültigen Ausstellung innerhalb einer Datenbanktransaktion vergeben. Entwürfe erhalten keine endgültige Rechnungsnummer.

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

- Daten des Rechnungsausstellers: Firma, Anschrift, Kontakt, USt-ID, Steuernummer, Register, Geschäftsführung und Bankverbindung
- Standardsteuersätze, optionale Beherbergungsteuer und lokale Einstellungen
- sichere Zähler für Vorgangs-, Kunden- und Rechnungsnummern
- keine Passwörter oder Geheimnisse im Klartext

Die Zähler werden in derselben Datenbanktransaktion wie der zugehörige Vorgang erhöht. Ein
fehlgeschlagener Speichervorgang verbraucht dadurch keine Nummer.

## Konfliktregel

Zwei blockierende Zeiträume überschneiden sich, wenn:

`existing.start <= new.end AND existing.end >= new.start`

Anreise- und Abreisetag gelten beide als blockiert. Eine Folgebuchung darf daher frühestens am Kalendertag nach der Abreise beginnen. Angebote und stornierte Vorgänge werden bei dieser Prüfung ignoriert. Die Prüfung erfolgt in der Fachlogik und erneut innerhalb der Speichertransaktion.

## Archivierungs- und Löschregeln

Archivierte Stammdaten können reaktiviert werden. Ein Apartment kann nur reaktiviert werden, wenn sein zugeordnetes Objekt und sein Eigentümer aktiv sind.

Fachlich verwendete Datensätze werden grundsätzlich archiviert oder storniert. Harte Löschungen sind nur bei irrtümlich angelegten, noch unreferenzierten Stammdaten vorgesehen und werden protokolliert:

- Eigentümer dürfen nur ohne zugeordnete aktive oder archivierte Apartments gelöscht werden.
- Objekte dürfen nur ohne zugeordnete aktive oder archivierte Apartments gelöscht werden.
- Apartments dürfen nur gelöscht werden, solange keine Vorgänge, Sperrzeiten oder Rechnungen darauf verweisen.
