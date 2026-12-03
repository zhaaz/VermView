from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUTPUT = Path("output/pdf/VermView-Testanleitung-macOS.pdf")


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "TitleVV",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=25,
        textColor=colors.HexColor("#172033"),
        alignment=TA_CENTER,
        spaceAfter=3 * mm,
    )
    subtitle = ParagraphStyle(
        "SubtitleVV",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#526078"),
        alignment=TA_CENTER,
        spaceAfter=5 * mm,
    )
    heading = ParagraphStyle(
        "HeadingVV",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=14,
        textColor=colors.HexColor("#3449A5"),
        spaceBefore=1.5 * mm,
        spaceAfter=1.5 * mm,
    )
    body = ParagraphStyle(
        "BodyVV",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=11.4,
        textColor=colors.HexColor("#172033"),
        spaceAfter=1.1 * mm,
    )
    small = ParagraphStyle(
        "SmallVV",
        parent=body,
        fontSize=8.2,
        leading=10.2,
        textColor=colors.HexColor("#526078"),
    )

    def bullets(items: list[str]) -> list[Paragraph]:
        return [Paragraph(f"- {item}", body) for item in items]

    story = [
        Paragraph("VermView 0.1.0 testen", title),
        Paragraph("Kurzanleitung für die macOS-Testfassung", subtitle),
    ]
    left = [Paragraph("Installation", heading)] + bullets(
        [
            "Passende DMG-Datei wählen: Apple Silicon für M1/M2/M3/M4, Intel für ältere Macs.",
            "DMG öffnen und VermView in den Ordner Programme ziehen.",
            "Beim ersten Start: Rechtsklick auf VermView, dann Öffnen. Falls macOS "
            "blockiert: Systemeinstellungen > Datenschutz & Sicherheit > Dennoch öffnen.",
            "Nur die direkt erhaltene VermView-Datei freigeben. Diese Testfassung ist "
            "noch nicht von Apple notarisiert.",
        ]
    )
    right = [Paragraph("Vor dem Test", heading)] + bullets(
        [
            "Ausschließlich erfundene Namen, Anschriften und Beträge verwenden.",
            "Keine echten Gäste-, Bank- oder Steuerdaten eintragen.",
            "Fenster einmal normal und einmal möglichst klein verwenden.",
            "Dark Mode unter Einstellungen ein- und ausschalten.",
        ]
    )
    cards = Table([[left, right]], colWidths=[82 * mm, 82 * mm], hAlign="CENTER")
    cards.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F6FA")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D7DEEB")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D7DEEB")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend([cards, Spacer(1, 3 * mm), Paragraph("Was bitte testen?", heading)])
    story.extend(
        bullets(
            [
                "Start und Bedienung: Öffnen alle Seiten? Sind Texte, Felder und Dropdowns "
                "vollständig sichtbar?",
                "Einstellungen: Dark Mode, einfache/erweiterte Kalendernavigation und "
                "Standardansicht ändern; VermView neu starten und Speicherung prüfen.",
                "Stammdaten: Einen erfundenen Betrieb, Eigentümer, Objekt, Unterkunft und "
                "Kunden anlegen.",
                "Kalender: Angebot oder Buchung anlegen, verschieben, verlängern, teilen "
                "und mit Cmd+Z rückgängig machen.",
                "Dokumente: Angebot und Rechnung mit mindestens zwei Positionen erstellen; "
                "PDF öffnen und Beträge sowie Umlaute prüfen.",
                "Rechnungen: Zahlungsstatus Offen, Teilweise bezahlt und Bezahlt ausprobieren.",
                "Dashboard und Auswertungen: Prüfen, ob neue Vorgänge und Beträge "
                "plausibel erscheinen.",
                "Verwaltung: Datensicherung erzeugen und prüfen. Wiederherstellung nur mit "
                "den erfundenen Testdaten verwenden.",
            ]
        )
    )
    story.extend(
        [
            Spacer(1, 2 * mm),
            Paragraph("Rückmeldung", heading),
            Paragraph(
                "Bitte je Fund notieren: Seite - ausgeführter Schritt - erwartetes Ergebnis - "
                "tatsächliches Ergebnis. Bei Darstellungsfehlern bitte Screenshot und "
                "Mac-Modell/macOS-Version mitsenden.",
                body,
            ),
            KeepTogether(
                [
                    Spacer(1, 2 * mm),
                    Paragraph(
                        "Wichtig: Die Testfassung ist für eine private Erprobung gedacht. Vor "
                        "dem Löschen der App kann unter Verwaltung eine Sicherung angelegt werden.",
                        small,
                    ),
                ]
            ),
        ]
    )
    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=12 * mm,
        title="VermView Testanleitung macOS",
        author="VermView",
    )
    document.build(story)
    return OUTPUT.resolve()


if __name__ == "__main__":
    print(build())
