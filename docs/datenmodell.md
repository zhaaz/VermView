# Datenmodell

Das Datenmodell wird mit SQLAlchemy abgebildet und über Alembic versioniert. Jede fachliche Tabelle erhält eine stabile technische ID sowie Erstellungs- und Änderungszeitpunkte.

## Zentrale Tabellen

### apartments

| Feld | Zweck |
|---|---|
| id | interne ID |
| code | eindeutige Nummer oder Kurzbezeichnung |
| name | Anzeigename |
| color | Farbe im Belegungskalender |
| description | Beschreibung |
| size_sqm | optionale Größe |
| equipment | Ausstattung |
| notes | interne Notizen |
| is_active | aktive Nutzung oder archiviert |
| created_at, updated_at | Zeitstempel |

Apartments werden archiviert und nicht gelöscht, sobald Vorgänge mit ihnen verbunden sind.

### customers

| Feld | Zweck |
|---|---|
| id | interne ID |
| customer_number | eindeutige Kundennummer |
| customer_type | Privatperson oder Firma |
| company_name | Firmenname |
| first_name, last_name | Ansprechpartner oder Privatkunde |
| street, postal_code, city, country | Rechnungsanschrift |
| email, phone | Kontaktdaten |
| notes | interne Notizen |
| is_active | aktiv oder archiviert |
| created_at, updated_at | Zeitstempel |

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
| departure_date | erster wieder freier Tag |
| total_net | vereinbarter Nettobetrag |
| tax_rate | bei Erstellung verwendeter Steuersatz |
| total_gross | vereinbarter Bruttobetrag |
| guest_name | optionaler abweichender Gast |
| reservation_expires_at | optionale Wiedervorlage |
| payment_status | open, partial oder paid |
| payment_date | optionales Zahlungsdatum |
| notes | interne Notizen |
| created_at, updated_at | Zeitstempel |

Beträge werden als Dezimalwerte und niemals als Gleitkommazahlen gespeichert.

### apartment_blocks

| Feld | Zweck |
|---|---|
| id | interne ID |
| apartment_id | gesperrtes Apartment |
| start_date, end_date | Zeitraum, Ende ausschließlich |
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
| line_items_snapshot | unveränderliche Rechnungspositionen |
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

- Firmendaten, Standardsteuersatz und lokale Einstellungen
- sichere Zähler für Vorgangs-, Kunden- und Rechnungsnummern
- keine Passwörter oder Geheimnisse im Klartext

## Konfliktregel

Zwei blockierende Zeiträume überschneiden sich, wenn:

`existing.start < new.end AND existing.end > new.start`

Angebote und stornierte Vorgänge werden bei dieser Prüfung ignoriert. Die Prüfung erfolgt in der Fachlogik und erneut innerhalb der Speichertransaktion.

## Löschregeln

Fachlich relevante Datensätze werden grundsätzlich archiviert oder storniert. Harte Löschungen sind nur bei irrtümlich angelegten, noch unreferenzierten Stammdaten vorgesehen und werden protokolliert.
