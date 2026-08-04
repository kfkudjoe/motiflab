"""Meta-repo registry tests — chassis only (no pattern demos required)."""

from pathlib import Path

from motiflab.registry import discover_demo_dirs, doctor_issues, load_registry


def test_registry_loads_empty():
    reg = load_registry()
    assert isinstance(reg, dict)
    assert len(reg) == 0


def test_no_demo_dirs_yet():
    assert discover_demo_dirs() == []


def test_doctor_ok_chassis():
    issues = doctor_issues()
    assert issues == [], issues


def test_registry_file_exists():
    # paths relative via package
    from motiflab.paths import registry_path

    p = registry_path()
    assert p.is_file()
    text = p.read_text(encoding="utf-8")
    assert "demos:" in text
    assert ".pdf" not in text
    assert "REF-BOOK" not in text
