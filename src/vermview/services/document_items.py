from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
ALLOWED_TAX_RATES = (Decimal("0.00"), Decimal("7.00"), Decimal("19.00"))


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class DocumentLineItem:
    description: str
    quantity: Decimal
    unit: str
    unit_gross: Decimal
    tax_rate: Decimal

    def __post_init__(self) -> None:
        description = self.description.strip()
        unit = self.unit.strip()
        try:
            quantity = Decimal(str(self.quantity))
            unit_gross = money(Decimal(str(self.unit_gross)))
            tax_rate = Decimal(str(self.tax_rate)).quantize(CENT)
        except InvalidOperation as error:
            raise ValueError("Menge, Preis und Steuersatz müssen gültige Zahlen sein.") from error
        if not description:
            raise ValueError("Jede Position benötigt eine Bezeichnung.")
        if quantity <= 0:
            raise ValueError("Die Menge jeder Position muss größer als null sein.")
        if unit_gross < 0:
            raise ValueError("Der Einzelpreis darf nicht negativ sein.")
        if tax_rate < 0 or tax_rate > 100:
            raise ValueError("Der Steuersatz muss zwischen 0 und 100 Prozent liegen.")
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "unit", unit or "Stk.")
        object.__setattr__(self, "quantity", quantity)
        object.__setattr__(self, "unit_gross", unit_gross)
        object.__setattr__(self, "tax_rate", tax_rate)

    @property
    def gross_amount(self) -> Decimal:
        return money(self.quantity * self.unit_gross)

    @property
    def net_amount(self) -> Decimal:
        divisor = Decimal("1.00") + self.tax_rate / Decimal("100.00")
        return money(self.gross_amount / divisor)

    @property
    def tax_amount(self) -> Decimal:
        return self.gross_amount - self.net_amount

    def as_snapshot(self) -> dict[str, str]:
        return {
            "description": self.description,
            "quantity": str(self.quantity),
            "unit": self.unit,
            "unit_gross": str(self.unit_gross),
            "net_amount": str(self.net_amount),
            "tax_rate": str(self.tax_rate),
            "tax_amount": str(self.tax_amount),
            "gross_amount": str(self.gross_amount),
        }


def validate_line_items(items: list[DocumentLineItem]) -> list[DocumentLineItem]:
    if not items:
        raise ValueError("Bitte mindestens eine Rechnungsposition hinzufügen.")
    return [DocumentLineItem(**item.__dict__) for item in items]


def snapshot_json(items: list[DocumentLineItem]) -> str:
    return json.dumps([item.as_snapshot() for item in items], ensure_ascii=False)


def items_from_snapshot(value: str) -> list[DocumentLineItem]:
    result: list[DocumentLineItem] = []
    for raw in json.loads(value):
        gross = Decimal(str(raw.get("gross_amount", "0")))
        quantity = Decimal(str(raw.get("quantity", "1")))
        unit_gross = raw.get("unit_gross")
        if unit_gross is None:
            unit_gross = gross / quantity if quantity else gross
        result.append(
            DocumentLineItem(
                description=str(raw.get("description", "Position")),
                quantity=quantity,
                unit=str(raw.get("unit", "Stk.")),
                unit_gross=Decimal(str(unit_gross)),
                tax_rate=Decimal(str(raw.get("tax_rate", "0"))),
            )
        )
    return result


def totals(items: list[DocumentLineItem]) -> tuple[Decimal, Decimal, Decimal]:
    return (
        sum((item.net_amount for item in items), Decimal("0.00")),
        sum((item.tax_amount for item in items), Decimal("0.00")),
        sum((item.gross_amount for item in items), Decimal("0.00")),
    )


def tax_summary(items: list[DocumentLineItem]) -> dict[Decimal, tuple[Decimal, Decimal]]:
    result: dict[Decimal, tuple[Decimal, Decimal]] = {}
    for item in items:
        net, tax = result.get(item.tax_rate, (Decimal("0.00"), Decimal("0.00")))
        result[item.tax_rate] = (net + item.net_amount, tax + item.tax_amount)
    return result
