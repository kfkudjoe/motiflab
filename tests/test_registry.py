"""Meta-repo registry tests — B1 creational wave (5 demos)."""

from motiflab.registry import discover_demo_dirs, doctor_issues, load_registry

EXPECTED = {
    "factory-method",
    "abstract-factory",
    "builder",
    "prototype",
    "singleton",
}

CAT_OOD = {
    "factory-method": "cat-ood-b1-factory-method",
    "abstract-factory": "cat-ood-b1-abstract-factory",
    "builder": "cat-ood-b1-builder",
    "prototype": "cat-ood-b1-prototype",
    "singleton": "cat-ood-b1-singleton",
}


def test_registry_five_creational():
    reg = load_registry()
    assert set(reg.keys()) == EXPECTED


def test_demo_dirs_match_registry():
    assert set(discover_demo_dirs()) == EXPECTED


def test_doctor_ok():
    issues = doctor_issues()
    assert issues == [], issues


def test_registry_cat_ood_and_smoke():
    reg = load_registry()
    for demo_id, cat in CAT_OOD.items():
        meta = reg[demo_id]
        assert meta.cat_ood == cat
        assert meta.band == "B1"
        assert meta.smoke is True
        assert meta.intent


def test_registry_file_walls():
    from motiflab.paths import registry_path

    p = registry_path()
    assert p.is_file()
    text = p.read_text(encoding="utf-8")
    assert "demos:" in text
    assert ".pdf" not in text
    assert "REF-BOOK" not in text
