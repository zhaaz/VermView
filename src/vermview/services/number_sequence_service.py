from __future__ import annotations

from sqlalchemy.orm import Session

from vermview.models import NumberSequence


def next_number(
    session: Session,
    *,
    sequence_name: str,
    prefix: str,
    width: int = 4,
) -> str:
    if not sequence_name or not prefix:
        raise ValueError("Nummernfolge und Präfix dürfen nicht leer sein.")
    if width < 1:
        raise ValueError("Die Nummernbreite muss mindestens 1 betragen.")

    sequence = session.get(NumberSequence, sequence_name)
    if sequence is None:
        value = 1
        sequence = NumberSequence(name=sequence_name, next_value=2)
        session.add(sequence)
    else:
        value = sequence.next_value
        sequence.next_value += 1
    session.flush()
    return f"{prefix}-{value:0{width}d}"
