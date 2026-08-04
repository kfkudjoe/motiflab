"""Thin demo registry: filesystem under demos/ is discovery SoT; YAML is metadata only."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from motiflab.paths import demos_dir, registry_path

# Minimal YAML subset reader (stdlib-only): supports our thin registry shape.
# Avoid PyYAML dependency on chassis.


@dataclass(frozen=True)
class DemoMeta:
    demo_id: str
    cat_ood: str = ""
    band: str = ""
    intent: str = ""
    smoke: bool = False


def _parse_simple_registry(text: str) -> dict[str, Any]:
    """Parse demos/registry.yaml with a tiny subset parser (version + demos map)."""
    data: dict[str, Any] = {"version": 1, "demos": {}}
    current_id: str | None = None
    in_demos = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line.startswith("version:"):
            try:
                data["version"] = int(line.split(":", 1)[1].strip())
            except ValueError:
                data["version"] = 1
            continue
        if line.strip() == "demos:":
            in_demos = True
            continue
        if not in_demos:
            continue
        # demo key at 2-space indent: "  strategy:"
        if line.startswith("  ") and not line.startswith("    ") and line.strip().endswith(":"):
            current_id = line.strip()[:-1]
            data["demos"][current_id] = {}
            continue
        if current_id and line.startswith("    "):
            key, _, val = line.strip().partition(":")
            val = val.strip().strip("\"'")
            if key == "smoke":
                data["demos"][current_id][key] = val.lower() in ("true", "yes", "1")
            else:
                data["demos"][current_id][key] = val
    return data


def load_registry(path: Path | None = None) -> dict[str, DemoMeta]:
    p = path or registry_path()
    if not p.is_file():
        return {}
    raw = _parse_simple_registry(p.read_text(encoding="utf-8"))
    out: dict[str, DemoMeta] = {}
    for demo_id, meta in (raw.get("demos") or {}).items():
        if not isinstance(meta, dict):
            meta = {}
        out[demo_id] = DemoMeta(
            demo_id=demo_id,
            cat_ood=str(meta.get("cat_ood", "")),
            band=str(meta.get("band", "")),
            intent=str(meta.get("intent", "")),
            smoke=bool(meta.get("smoke", False)),
        )
    return out


def discover_demo_dirs() -> list[str]:
    root = demos_dir()
    if not root.is_dir():
        return []
    ids: list[str] = []
    for child in sorted(root.iterdir()):
        if child.is_dir() and not child.name.startswith("."):
            ids.append(child.name)
    return ids


def doctor_issues() -> list[str]:
    """Return human-readable issues; empty list means healthy chassis."""
    issues: list[str] = []
    root = demos_dir()
    reg_path = registry_path()
    if not root.is_dir():
        issues.append("missing demos/ directory")
        return issues
    if not reg_path.is_file():
        issues.append("missing demos/registry.yaml")
        return issues
    reg = load_registry()
    disk = set(discover_demo_dirs())
    reg_ids = set(reg.keys())
    for orphan in sorted(reg_ids - disk):
        issues.append(f"registry id without demos/ dir: {orphan}")
    for missing in sorted(disk - reg_ids):
        issues.append(f"demos/ dir without registry entry: {missing}")
    for demo_id in sorted(disk & reg_ids):
        d = root / demo_id
        for req in ("Dockerfile", "tests"):
            if req == "tests":
                if not (d / "tests").is_dir():
                    issues.append(f"{demo_id}: missing tests/")
            elif not (d / req).is_file():
                issues.append(f"{demo_id}: missing {req}")
        # package entry: motiflab_demo/__main__.py or pyproject
        if not (d / "motiflab_demo" / "__main__.py").is_file() and not (
            d / "pyproject.toml"
        ).is_file():
            # allow either package layout
            if not any(d.glob("**/__main__.py")):
                issues.append(f"{demo_id}: missing CLI entry (__main__.py)")
    # encyclopedia / book walls at registry level
    text = reg_path.read_text(encoding="utf-8")
    # Construct tokens so product-wide smoke greps do not false-positive this source.
    banned_tokens = (
        "REF" + "-BOOK",
        ".pdf",
        "algospec" + ".catalog",
    )
    for banned in banned_tokens:
        if banned in text:
            issues.append(f"registry banned token: {banned}")
    home_token = "/" + "home" + "/"
    if home_token in text:
        issues.append("registry banned token: absolute home path")
    return issues
