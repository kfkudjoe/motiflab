"""Meta-repo registry tests — B1+B2+B3 GoF-23 demos."""

from motiflab.registry import discover_demo_dirs, doctor_issues, load_registry

EXPECTED = {
    # B1 creational
    "factory-method",
    "abstract-factory",
    "builder",
    "prototype",
    "singleton",
    # B2 structural
    "adapter",
    "bridge",
    "composite",
    "decorator",
    "facade",
    "flyweight",
    "proxy",
    # B3 behavioral
    "chain-of-responsibility",
    "command",
    "interpreter",
    "iterator",
    "mediator",
    "memento",
    "observer",
    "state",
    "strategy",
    "template-method",
    "visitor",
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
    "chain-of-responsibility": "cat-ood-b3-chain-of-responsibility",
    "command": "cat-ood-b3-command",
    "interpreter": "cat-ood-b3-interpreter",
    "iterator": "cat-ood-b3-iterator",
    "mediator": "cat-ood-b3-mediator",
    "memento": "cat-ood-b3-memento",
    "observer": "cat-ood-b3-observer",
    "state": "cat-ood-b3-state",
    "strategy": "cat-ood-b3-strategy",
    "template-method": "cat-ood-b3-template-method",
    "visitor": "cat-ood-b3-visitor",
}

BAND = {
    **{k: "B1" for k in (
        "factory-method", "abstract-factory", "builder", "prototype", "singleton",
    )},
    **{k: "B2" for k in (
        "adapter", "bridge", "composite", "decorator", "facade", "flyweight", "proxy",
    )},
    **{k: "B3" for k in (
        "chain-of-responsibility", "command", "interpreter", "iterator", "mediator",
        "memento", "observer", "state", "strategy", "template-method", "visitor",
    )},
}


def test_registry_twenty_three_demos():
    reg = load_registry()
    assert set(reg.keys()) == EXPECTED
    assert len(reg) == 23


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
