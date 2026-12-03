from __future__ import annotations

import re
import tomllib
from pathlib import Path

from vermview import __version__


def test_release_versions_are_consistent() -> None:
    project_root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((project_root / "pyproject.toml").read_text(encoding="utf-8"))
    installer = (project_root / "packaging" / "windows" / "vermview.iss").read_text(
        encoding="utf-8"
    )
    match = re.search(r'#define MyAppVersion "([^"]+)"', installer)

    assert match is not None
    assert project["project"]["version"] == __version__ == match.group(1)
