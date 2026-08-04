"""Meta-repo registry tests — B1 creational + B2 structural (12 demos)."""

from motiflab.registry import discover_demo_dirs, doctor_issues, load_registry

EXPECTED = {
    "factory-method",
    "abstract-factory",
    "builder",
    "prototype",
    "singleton",
    "adapter",
    "bridge",
    "composite",
    "decorator",
    "facade",
    "flyweight",
    "proxy",
}

CAT_OOD = {
    "factory-method": "cat-ood-b1-factory-method",
    "abstract-factory": "cat-ood-b1-abstract-factory",
    "builder": "cat-ood-b1-builder",
    "prototype": "cat-ood-b1-prototype",
    "singleton": "cat-ood-b1-singleton",
    "adapter": "cat-ood-b2-adapter",
    "bridge": "cat-ood-b2-bridge",
    "composite": "cat-ood-b2-composite",
    "decorator": "cat-ood-b2-decorator",
    "facade": "cat-ood-b2-facade",
    "flyweight": "cat-ood-b2-flyweight",
    "proxy": "cat-ood-b2-proxy",
}

BAND = {
    **{k: "B1" for k in (
        "factory-method",
        "abstract-factory",
        "builder",
        "prototype",
        "singleton",
    )},
    **{k: "B2" for k in (
        "adapter",
        "bridge",
        "composite",
        "decorator",
        "facade",
        "flyweight",
        "proxy",
    )},
}


def test_registry_twelve_demos():
    reg = load_registry()
    assert set(reg.keys()) == EXPECTED
    assert len(reg) == 12


def test_demo_dirs_match_registry():
    assert set(discover_demo_dirs()) == EXPECTED


def test_doctor_ok():
    issues = doctor_issues()
    assert issues == [], issues


def test_registry_cat_ood_band_smoke():
    reg = load_registry()
    for demo_id, cat in CAT_OOD.items():
        meta = reg[demo_id]
        assert meta.cat_ood == cat
        assert meta.band == BAND[demo_id]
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
