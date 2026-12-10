"""py.typed markers shipped for type checkers (#184)."""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_py_typed_markers_declared_and_present():
    for package in ("algorithm", "utils"):
        marker = ROOT / package / "py.typed"
        assert marker.is_file(), marker
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = config["tool"]["setuptools"]["package-data"]
    assert package_data["algorithm"] == ["py.typed"]
    assert package_data["utils"] == ["py.typed"]
    manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    assert "algorithm/py.typed" in manifest
    assert "utils/py.typed" in manifest
