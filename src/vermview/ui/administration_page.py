from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.paths import AppPaths
from vermview.services.backup_service import BackupError, BackupInfo, BackupService
from vermview.services.diagnostics_service import create_diagnostic_report


class AdministrationPage(QWidget):
    def __init__(
        self, database_path: Path, session_factory: sessionmaker[Session]
    ) -> None:
        super().__init__()
        root = database_path.parent.parent
        self.paths = AppPaths(
            root=root,
            data=root / "data",
            documents=root / "documents",
            backups=root / "backups",
            logs=root / "logs",
            exports=root / "exports",
        )
        self.session_factory = session_factory
        self.backup_service = BackupService(
            database_path,
            root / "documents",
            root / "backups",
        )
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Verwaltung", objectName="PageTitle"))
        layout.addWidget(
            QLabel("Datensicherung und Wiederherstellung", objectName="PageSubtitle")
        )
        layout.addSpacing(12)

        card = QFrame(objectName="Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 22, 24, 22)
        card_layout.setSpacing(12)
        card_layout.addWidget(QLabel("Datensicherung", objectName="CardTitle"))
        explanation = QLabel(
            "Eine Sicherung enthält die Datenbank sowie erzeugte Angebote und Rechnungen. "
            "VermView prüft Datenbank und Prüfsummen vor der Verwendung.",
            objectName="MutedText",
        )
        explanation.setWordWrap(True)
        card_layout.addWidget(explanation)

        actions = QHBoxLayout()
        create_button = QPushButton("Sicherung erstellen")
        create_button.clicked.connect(self._create_backup)
        actions.addWidget(create_button)
        external_button = QPushButton("Extern speichern unter …")
        external_button.clicked.connect(self._create_external_backup)
        actions.addWidget(external_button)
        verify_button = QPushButton("Sicherung prüfen")
        verify_button.clicked.connect(self._verify_backup)
        actions.addWidget(verify_button)
        restore_button = QPushButton("Sicherung wiederherstellen")
        restore_button.clicked.connect(self._restore_backup)
        actions.addWidget(restore_button)
        actions.addStretch(1)
        card_layout.addLayout(actions)

        self.status = QLabel("Noch keine Sicherungsaktion in dieser Sitzung.")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(self.status.textInteractionFlags())
        card_layout.addWidget(self.status)
        layout.addWidget(card)

        warning = QFrame(objectName="Card")
        warning_layout = QVBoxLayout(warning)
        warning_layout.setContentsMargins(24, 22, 24, 22)
        warning_layout.addWidget(QLabel("Wichtiger Hinweis", objectName="CardTitle"))
        warning_text = QLabel(
            "Bewahre regelmäßig eine zusätzliche Sicherung auf einem anderen Datenträger "
            "oder an einem getrennten Speicherort auf. Eine Sicherung auf demselben Computer "
            "schützt nicht bei Defekt, Diebstahl oder Schadsoftware.",
            objectName="MutedText",
        )
        warning_text.setWordWrap(True)
        warning_layout.addWidget(warning_text)
        layout.addWidget(warning)

        diagnostics = QFrame(objectName="Card")
        diagnostics_layout = QVBoxLayout(diagnostics)
        diagnostics_layout.setContentsMargins(24, 22, 24, 22)
        diagnostics_layout.setSpacing(10)
        diagnostics_layout.addWidget(QLabel("Diagnose", objectName="CardTitle"))
        diagnostics_text = QLabel(
            "Erstellt einen technischen Bericht ohne Namen, Anschriften, Buchungsdaten, "
            "Dokumentinhalte oder vollständige Dateipfade.",
            objectName="MutedText",
        )
        diagnostics_text.setWordWrap(True)
        diagnostics_layout.addWidget(diagnostics_text)
        diagnostic_button = QPushButton("Diagnosebericht erstellen")
        diagnostic_button.clicked.connect(self._create_diagnostic_report)
        diagnostics_layout.addWidget(diagnostic_button)
        layout.addWidget(diagnostics)
        layout.addStretch(1)

    @staticmethod
    def _description(info: BackupInfo) -> str:
        created = info.created_at.astimezone().strftime("%d.%m.%Y %H:%M:%S")
        return (
            f"Erstellt: {created} · VermView {info.app_version} · "
            f"Schema {info.schema_version} · {info.file_count} Dateien"
        )

    def _create_backup(self) -> None:
        try:
            info = self.backup_service.create_backup()
        except BackupError as exc:
            QMessageBox.critical(self, "Sicherung fehlgeschlagen", str(exc))
            return
        self.status.setText(f"Sicherung erstellt: {info.path}\n{self._description(info)}")
        QMessageBox.information(
            self,
            "Sicherung erstellt",
            f"Die Sicherung wurde erfolgreich erstellt.\n\n{info.path}",
        )

    def _create_external_backup(self) -> None:
        suggested = f"VermView-Sicherung-{self._backup_date()}.vvbackup"
        filename, _filter = QFileDialog.getSaveFileName(
            self,
            "Sicherung extern speichern",
            suggested,
            "VermView-Sicherungen (*.vvbackup)",
        )
        if not filename:
            return
        destination = Path(filename)
        if destination.suffix.lower() != ".vvbackup":
            destination = destination.with_suffix(".vvbackup")
        try:
            info = self.backup_service.create_backup(destination)
        except BackupError as exc:
            QMessageBox.critical(self, "Sicherung fehlgeschlagen", str(exc))
            return
        self.status.setText(f"Externe Sicherung erstellt: {info.path}")
        QMessageBox.information(
            self, "Sicherung erstellt", f"Die externe Sicherung wurde gespeichert.\n\n{info.path}"
        )

    @staticmethod
    def _backup_date() -> str:
        from datetime import datetime

        return datetime.now().astimezone().strftime("%Y%m%d-%H%M")

    def _select_backup(self, title: str) -> Path | None:
        filename, _filter = QFileDialog.getOpenFileName(
            self,
            title,
            str(self.backup_service.backups_path),
            "VermView-Sicherungen (*.vvbackup);;Alle Dateien (*)",
        )
        return Path(filename) if filename else None

    def _verify_backup(self) -> None:
        backup_path = self._select_backup("Sicherung prüfen")
        if backup_path is None:
            return
        try:
            info = self.backup_service.verify_backup(backup_path)
        except BackupError as exc:
            QMessageBox.critical(self, "Sicherung ungültig", str(exc))
            return
        self.status.setText(
            f"Sicherung erfolgreich geprüft: {info.path}\n{self._description(info)}"
        )
        QMessageBox.information(
            self, "Sicherung gültig", f"Alle Prüfsummen stimmen.\n\n{self._description(info)}"
        )

    def _restore_backup(self) -> None:
        backup_path = self._select_backup("Sicherung wiederherstellen")
        if backup_path is None:
            return
        try:
            info = self.backup_service.verify_backup(backup_path)
        except BackupError as exc:
            QMessageBox.critical(self, "Sicherung ungültig", str(exc))
            return
        question = (
            "Der aktuelle Datenbestand wird durch diese Sicherung ersetzt. Vorher erstellt "
            "VermView automatisch eine Rückfallsicherung. Nach erfolgreicher "
            "Wiederherstellung wird das Programm beendet.\n\n"
            f"{self._description(info)}\n\nWirklich fortfahren?"
        )
        if (
            QMessageBox.question(
                self,
                "Wiederherstellung bestätigen",
                question,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return

        engine = self.session_factory.kw.get("bind")
        if engine is not None:
            engine.dispose()
        try:
            result = self.backup_service.restore_backup(backup_path)
        except BackupError as exc:
            QMessageBox.critical(self, "Wiederherstellung fehlgeschlagen", str(exc))
            return
        QMessageBox.information(
            self,
            "Wiederherstellung abgeschlossen",
            "Die Daten wurden wiederhergestellt. VermView wird jetzt beendet. "
            f"Die Rückfallsicherung liegt unter:\n\n{result.safety_backup.path}",
        )
        QCoreApplication.quit()

    def _create_diagnostic_report(self) -> None:
        try:
            result = create_diagnostic_report(self.paths)
        except OSError as exc:
            QMessageBox.critical(self, "Diagnose fehlgeschlagen", str(exc))
            return
        self.status.setText(f"Diagnosebericht erstellt: {result.path}")
        QMessageBox.information(
            self,
            "Diagnosebericht erstellt",
            f"Datenbankstatus: {result.database_status}\n\n{result.path}",
        )
