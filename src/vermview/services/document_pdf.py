from __future__ import annotations

import html
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from vermview.services.document_items import DocumentLineItem, tax_summary, totals


def _currency(value: Decimal) -> str:
    return f"{value:.2f} EUR".replace(".", ",")


def _number(value: Decimal) -> str:
    return format(value.normalize(), "f").replace(".", ",")


def render_document_pdf(
    path: Path,
    *,
    kind: str,
    number: str | None,
    issued_at: datetime,
    service_start: date,
    service_end: date,
    booking_number: str,
    customer: dict[str, str | None],
    issuer: dict[str, str | None],
    items: list[DocumentLineItem],
    footer: str | None = None,
    preview: bool = False,
    reference: str | None = None,
    reason: str | None = None,
    reverse: bool = False,
) -> None:
    def line(*parts: str | None) -> str:
        return " ".join(html.escape(part) for part in parts if part)

    path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    body = ParagraphStyle("DocumentBody", parent=styles["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("DocumentSmall", parent=body, fontSize=7.5, leading=10)
    right = ParagraphStyle("DocumentRight", parent=body, alignment=TA_RIGHT)
    title_style = ParagraphStyle(
        "DocumentTitle", parent=styles["Title"], fontSize=19, leading=23, spaceAfter=8
    )
    total_style = ParagraphStyle(
        "DocumentTotal", parent=styles["Heading2"], alignment=TA_RIGHT, fontSize=14
    )
    issuer_name = issuer.get("company_name") or line(
        issuer.get("first_name"), issuer.get("last_name")
    )
    document_title = f"{kind} {html.escape(number or '')}".strip()
    if preview:
        document_title = f"ENTWURF - {kind}"
    sign = Decimal("-1.00") if reverse else Decimal("1.00")
    net_total, tax_total, gross_total = totals(items)

    story = []
    if preview:
        banner = Table(
            [[Paragraph("VORSCHAU - NOCH NICHT VERBINDLICH ERSTELLT", body)]],
            colWidths=[170 * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF3CD")),
                    ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#D6B656")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend((banner, Spacer(1, 8 * mm)))

    header = Table(
        [
            [
                Paragraph(
                    f"<b>{html.escape(issuer_name or '')}</b><br/>"
                    f"{line(issuer.get('street'), issuer.get('house_number'))}<br/>"
                    f"{line(issuer.get('postal_code'), issuer.get('city'))}",
                    body,
                ),
                Paragraph(
                    f"{html.escape(issuer.get('email') or '')}<br/>"
                    f"{html.escape(issuer.get('phone') or '')}",
                    right,
                ),
            ]
        ],
        colWidths=[100 * mm, 70 * mm],
    )
    story.extend((header, Spacer(1, 12 * mm)))
    story.append(
        Paragraph(
            f"<b>{html.escape(customer.get('name') or '')}</b><br/>"
            f"{line(customer.get('street'), customer.get('house_number'))}<br/>"
            f"{line(customer.get('postal_code'), customer.get('city'))}",
            body,
        )
    )
    story.extend((Spacer(1, 10 * mm), Paragraph(document_title, title_style)))
    details = (
        f"Datum: {issued_at:%d.%m.%Y}<br/>"
        f"{'Vorgänge' if ', ' in booking_number else 'Vorgang'}: {html.escape(booking_number)}<br/>"
        f"Leistungszeitraum: {service_start:%d.%m.%Y} - {service_end:%d.%m.%Y}"
    )
    if reference:
        details += f"<br/>Bezug: {html.escape(reference)}"
    if reason:
        details += f"<br/>Stornierungsgrund: {html.escape(reason)}"
    story.extend((Paragraph(details, body), Spacer(1, 8 * mm)))

    table_data = [["Leistung", "Menge", "E-Preis brutto", "MwSt.", "Gesamt"]]
    for item in items:
        table_data.append(
            [
                Paragraph(html.escape(item.description), body),
                f"{_number(item.quantity)} {item.unit}",
                _currency(item.unit_gross),
                f"{_number(item.tax_rate)} %",
                _currency(sign * item.gross_amount),
            ]
        )
    positions = Table(
        table_data,
        colWidths=[68 * mm, 27 * mm, 30 * mm, 20 * mm, 30 * mm],
        repeatRows=1,
    )
    positions.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF5")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9AA6B2")),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.extend((positions, Spacer(1, 6 * mm)))

    tax_data = [["Steuersatz", "Netto", "MwSt."]]
    for rate, (net, tax) in sorted(tax_summary(items).items()):
        tax_data.append(
            [f"{_number(rate)} %", _currency(sign * net), _currency(sign * tax)]
        )
    tax_data.append(["Summe", _currency(sign * net_total), _currency(sign * tax_total)])
    tax_table = Table(tax_data, colWidths=[27 * mm, 30 * mm, 30 * mm], hAlign="RIGHT")
    tax_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.extend(
        (
            tax_table,
            Spacer(1, 5 * mm),
            Paragraph(f"Gesamt: {_currency(sign * gross_total)}", total_style),
            Spacer(1, 9 * mm),
        )
    )
    if footer:
        story.extend(
            (
                Paragraph(html.escape(footer).replace("\n", "<br/>"), small),
                Spacer(1, 5 * mm),
            )
        )
    story.append(
        Paragraph(
            f"Bank: {html.escape(issuer.get('bank_name') or '')} | "
            f"IBAN: {html.escape(issuer.get('iban') or '')} | "
            f"BIC: {html.escape(issuer.get('bic') or '')}",
            small,
        )
    )
    document = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=document_title,
        author=issuer_name or "VermView",
    )
    document.build(story)
