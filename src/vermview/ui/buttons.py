from typing import Literal

from PySide6.QtWidgets import QPushButton, QSizePolicy

ButtonSize = Literal["short", "medium", "long"]
BUTTON_WIDTHS: dict[ButtonSize, int] = {"short": 80, "medium": 120, "long": 160}


def action_button(label: str, size: ButtonSize) -> QPushButton:
    button = QPushButton(label)
    button.setMinimumSize(BUTTON_WIDTHS[size], 38)
    button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return button
