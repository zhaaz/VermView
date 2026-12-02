from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget


class HelpPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Hilfe", objectName="PageTitle"))
        layout.addWidget(
            QLabel("Der Arbeitsablauf von der Anfrage bis zur Rechnung", objectName="PageSubtitle")
        )
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(14)
        sections = (
            (
                "Erste Übung mit einer Testdatenbank",
                "Pflege unter Stammdaten fiktive Absenderdaten. Lege unter Unterkünfte "
                "eine Testwohnung für zwei Gäste an. Lege einen Testkunden mit vollständiger "
                "Rechnungsanschrift an. Verwende für diese Übung einen separaten Datenordner.",
            ),
            (
                "Angebot erstellen und prüfen",
                "Öffne Vorgänge und lege ein Angebot für die Testwohnung an. Wähle einen "
                "freien Zeitraum mit zwei Nächten und trage 180 € als Bruttobetrag ein. "
                "Speichere den Vorgang, öffne ihn erneut und wähle unter Dokumente "
                "Angebot erstellen. In der Liste erscheint ein nummeriertes PDF. Prüfe "
                "Empfänger, Zeitraum und Betrag im PDF.",
            ),
            (
                "Testbuchung und Rechnung",
                "Öffne das Angebot erneut und speichere es als Reservierung. Öffne den "
                "Vorgang wieder und speichere ihn als Buchung. Im Kalender sollte die "
                "Unterkunft einschließlich des Abreisetags blockiert sein. Öffne den "
                "gespeicherten Vorgang und wähle unter Dokumente Rechnung erstellen. "
                "Wähle für den Test den Steuersatz und bestätige. Öffne anschließend "
                "das PDF und prüfe Rechnungsnummer, Empfänger und den Bruttobetrag von 180 €.",
            ),
            (
                "1. Grunddaten vorbereiten",
                "Unter Stammdaten werden die eigenen Absender-, Steuer- und Bankangaben gepflegt. "
                "Unterkünfte enthalten Name, Farbe und maximale Gästezahl. Kunden können vorab "
                "oder direkt während einer Anfrage angelegt werden.",
            ),
            (
                "2. Anfrage und Verfügbarkeit",
                "Im Belegungskalender Verfügbarkeit prüfen wählen, Zeitraum und Gästezahl "
                "eingeben und eine freie Unterkunft auswählen. Der Kunde kann in demselben "
                "Ablauf neu erfasst werden.",
            ),
            (
                "3. Angebot, Reservierung und Buchung",
                "Ein Vorgang kann als Angebot, Reservierung oder direkte Buchung beginnen. "
                "Der geführte Ablauf lautet Angebot → Reservierung → Buchung → Abgeschlossen. "
                "Angebote, Reservierungen und Buchungen können storniert werden.",
            ),
            (
                "4. Kalender bedienen",
                "Die farbige Unterkunftsspalte bleibt beim horizontalen Scrollen stehen. Über "
                "Ansicht werden Zeiträume bis drei Jahre gewählt. Mit dem Sprungdatum lässt sich "
                "direkt zu einem Tag oder Monat wechseln. Ein Doppelklick öffnet den Vorgang.",
            ),
            (
                "5. Rechnung ausstellen",
                "Unter Rechnungen wird eine Buchung ausgewählt. Beim Ausstellen werden Nummer, "
                "Kundenanschrift, Absenderdaten, Leistungszeitraum und Betrag festgeschrieben und "
                "eine PDF-Datei erzeugt. Der berechnete Vorgang ist anschließend geschützt.",
            ),
            (
                "6. Auswertungen",
                "Die Jahresauswertung zeigt aktive Unterkünfte, belegte Tage, Reservierungen, "
                "Buchungen und vereinbarte Bruttoumsätze. Die Werte werden zusätzlich je "
                "Unterkunft aufgeschlüsselt.",
            ),
            (
                "7. Testdaten und Sicherheit",
                "Demo-Daten werden in einem eigenen Datenordner erzeugt. Produktive Datenbanken, "
                "PDFs, Protokolle und Backups gehören nicht in Git. Vor größeren Änderungen sollte "
                "eine Datensicherung angelegt werden.",
            ),
        )
        for title, description in sections:
            heading = QLabel(title, objectName="CardTitle")
            text = QLabel(description, objectName="MutedText")
            text.setWordWrap(True)
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            content_layout.addWidget(heading)
            content_layout.addWidget(text)
        content_layout.addStretch(1)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
