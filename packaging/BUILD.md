# VermView-Pakete erstellen

PyInstaller erzeugt Pakete immer auf dem jeweiligen Zielbetriebssystem. Der Windows-Build wird
daher unter Windows, der Apple-Build auf einem Mac erstellt. Ein Windows-Rechner kann kein
zuverlässiges macOS-`.app`-Paket erzeugen.

## Vorbereitung

```text
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Paket erzeugen

```text
python -m PyInstaller --clean --noconfirm packaging/vermview.spec
```

Unter Windows entsteht `dist/VermView/VermView.exe`. Unter macOS entsteht zusätzlich
`dist/VermView.app`. Die Konfiguration nimmt die Alembic-Migrationen und alle durch PyInstaller
erkannten Python-, Qt-, SQLAlchemy- und ReportLab-Abhängigkeiten in das Paket auf.

## Windows-Installer

Nach dem PyInstaller-Build kann mit Inno Setup 6 ein deutschsprachiger Benutzer-Installer
erstellt werden:

```text
ISCC.exe /DMyAppVersion=0.1.0 packaging\windows\vermview.iss
```

Der Installer liegt anschließend unter `dist/installer`. Die Deinstallation entfernt das
Programm, lässt die produktiven Daten unter `Dokumente\VermView` aber bewusst bestehen.

## Apple-DMG

Auf einem Mac wird nach dem PyInstaller-Build ein per Drag-and-drop installierbares DMG erzeugt:

```text
chmod +x packaging/macos/create_dmg.sh
packaging/macos/create_dmg.sh 0.1.0
```

Für eine öffentliche Weitergabe werden Signierung und Notarisierung über Umgebungsvariablen
aktiviert:

```text
export APPLE_SIGN_IDENTITY="Developer ID Application: …"
export APPLE_NOTARY_PROFILE="vermview-notary"
packaging/macos/create_dmg.sh 0.1.0
```

Das Notarisierungsprofil wird zuvor einmalig mit Apples `xcrun notarytool store-credentials`
im Schlüsselbund des Build-Macs eingerichtet. Zugangsdaten gehören nicht ins Projekt.

## Automatisierte native Builds

Der GitHub-Actions-Workflow `.github/workflows/release-build.yml` baut Windows und macOS auf
nativen Runnern, führt Tests und Ruff aus, startet beide eingefrorenen Programme mit isolierten
Testdaten und lädt Windows-Installer beziehungsweise DMG als Artefakte hoch. Er kann manuell
gestartet werden und läuft außerdem für Tags mit Präfix `v`.

Die CI-Artefakte sind ohne eingerichtete Signatur nur für interne Tests bestimmt. Eine öffentliche
macOS-Auslieferung benötigt weiterhin Developer-ID-Signierung und Apple-Notarisierung.

## Noch vor einer öffentlichen Freigabe

- Windows-Installer auf einem sauberen Windows-Benutzerkonto testen.
- macOS-Paket auf unterstützten Intel- beziehungsweise Apple-Silicon-Systemen testen.
- Apple Developer ID, Hardened Runtime, Signierung und Notarisierung einrichten.
- Signierte Pakete installieren, aktualisieren, deinstallieren sowie mit leerem und bestehendem
  Datenbestand prüfen.
