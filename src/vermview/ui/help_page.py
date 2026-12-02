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
                "Erster Rundgang mit Testdaten",
                "Lege unter Unterkünfte eine Testunterkunft mit Farbe und Gästezahl an. "
                "Öffne Belegung und prüfe einen freien Zeitraum für zwei Gäste. "
                "Wähle die Unterkunft aus, lege einen Testkunden an und speichere eine "
                "Reservierung. Öffne den Balken im Kalender per Doppelklick und ändere "
                "den Status auf Buchung. Nutze eine separate Testdatenbank zum Üben.",
            ),
            (
                "Welche Tage bleiben frei?",
                "Eine Reservierung vom 3. bis 5. Dezember blockiert alle drei Tage. "
                "Die nächste Anreise ist am 6. Dezember möglich. Für die Abrechnung "
                "entspricht der Aufenthalt zwei Nächten. Angebote halten keine Unterkunft frei.",
            ),
            (
                "Wenn sich etwas ändert",
                "Öffne den Vorgang im Kalender oder in der Vorgangsliste. Prüfe bei einer "
                "Terminänderung die Verfügbarkeit erneut. Wähle bei einer Absage den "
                "Status Storniert. Der Zeitraum wird frei und die Historie bleibt sichtbar.",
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
                "unter Verwaltung → Sicherung erstellen ein ZIP mit Datenbank und Rechnungen erstellt werden. "
                "Für eine Wiederherstellung wähle das ZIP und einen übergeordneten Ordner. "
                "Starte VermView anschließend mit dem angezeigten Datenordner.",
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
