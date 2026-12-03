# VermView – Release-, Update- und Rollback-Prozess

## Versionsnummer

VermView verwendet `MAJOR.MINOR.PATCH`:

- `MAJOR`: inkompatible fachliche oder technische Änderung
- `MINOR`: neue abwärtskompatible Funktionen
- `PATCH`: Fehlerkorrekturen ohne neue fachliche Funktion

Vor einem Release müssen dieselben Werte in `pyproject.toml`, `src/vermview/__init__.py` und
dem Standardwert in `packaging/windows/vermview.iss` stehen. Ein automatisierter Test prüft
diese Übereinstimmung. Die Versionsnummer erscheint im Hauptfenster und im Backup-Manifest.

## Freigabeschritte

1. Fachentscheidungen und Release-Umfang festhalten.
2. Versionsnummer an allen drei Stellen erhöhen.
3. `pytest` und `ruff check src tests` vollständig ausführen.
4. Migrationen gegen eine leere Datenbank und gegen einen Kopiestand der zuletzt veröffentlichten
   Schemaversion prüfen.
5. Manuellen Testplan mit leerem Datenbestand und Demo-Daten durchführen.
6. Windows-Paket bauen, auf einem sauberen System installieren und testen.
7. macOS-Paket auf einem Mac bauen, signieren, notarisierten DMG-Test durchführen und auf den
   unterstützten Architekturen prüfen.
8. Prüfsummen der veröffentlichten Installer erzeugen und gemeinsam mit Release-Hinweisen
   bereitstellen.

## Update

Vor jeder notwendigen Datenbankmigration erzeugt VermView automatisch eine vollständige
`.vvbackup`-Sicherung. Ein Programmupdate darf die produktiven Datenordner nicht löschen oder
verschieben. Der Windows-Installer aktualisiert nur die Programmdateien. Unter macOS wird die
vorhandene Anwendung im Ordner **Programme** ersetzt; `Dokumente/VermView` bleibt unberührt.

Nach dem Update sind mindestens Programmstart, Schemaversion, Kalender, ein vorhandener Vorgang,
Dokumentanzeige und eine neue manuelle Sicherung zu prüfen.

## Rollback

Ein älteres Programm darf nicht ungeprüft mit einer bereits migrierten Datenbank gestartet
werden. Ein vollständiger Rollback besteht deshalb aus zwei zusammengehörigen Schritten:

1. neue Programmversion deinstallieren beziehungsweise durch die vorherige Version ersetzen;
2. die unmittelbar vor der Migration erzeugte Sicherung mit der dazugehörigen Programmversion
   wiederherstellen.

Vor dem Rollback wird der aktuelle Stand zusätzlich gesichert. Neuere Änderungen nach dem Update
gehen beim Zurückspielen eines älteren Sicherungsstands verloren und müssen dem Anwender vor der
Bestätigung ausdrücklich mitgeteilt werden.

## Freigabeartefakte

- Windows: signierter Installer `VermView-VERSION-Setup.exe`
- macOS: signiertes und notarisiertes `VermView-VERSION.dmg`
- SHA-256-Prüfsummen beider Dateien
- Release-Hinweise mit Version, Datum, Änderungen, bekannten Einschränkungen und Schemaversion
- aktuelle Kurzanleitung
