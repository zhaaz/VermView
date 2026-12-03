# -*- mode: python ; coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path

project_root = Path(SPECPATH).parent
migrations = project_root / "src" / "vermview" / "migrations"
migration_data = []
for source in migrations.rglob("*"):
    if source.is_file() and "__pycache__" not in source.parts and source.suffix != ".pyc":
        relative = source.relative_to(migrations)
        destination = (Path("vermview/migrations") / relative.parent).as_posix()
        migration_data.append((str(source), destination))

analysis = Analysis(
    [str(project_root / "src" / "vermview" / "__main__.py")],
    pathex=[str(project_root / "src")],
    binaries=[],
    datas=migration_data,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(analysis.pure)

executable = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="VermView",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
collection = COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="VermView",
)

if sys.platform == "darwin":
    application = BUNDLE(
        collection,
        name="VermView.app",
        icon=None,
        bundle_identifier="de.vermview.app",
        info_plist={
            "CFBundleDisplayName": "VermView",
            "CFBundleName": "VermView",
            "NSHighResolutionCapable": True,
        },
    )
