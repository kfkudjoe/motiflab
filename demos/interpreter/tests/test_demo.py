"""Tests for Interpreter demo — mission filter AST evaluate."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    And,
    Context,
    Expression,
    Literal,
    Not,
    Or,
    TagMatch,
    build_sample_filter,
    describe,
    interpret,
    main,
)


def test_literal_true_false() -> None:
    empty: Context = frozenset()
    assert interpret(Literal(True), empty) is True
    assert interpret(Literal(False), empty) is False


def test_tag_match_present_and_absent() -> None:
    ctx: Context = frozenset({"scout", "night"})
    assert interpret(TagMatch("scout"), ctx) is True
    assert interpret(TagMatch("medic"), ctx) is False


def test_tag_match_rejects_empty() -> None:
    with pytest.raises(ValueError, match="tag"):
        TagMatch("")
    with pytest.raises(ValueError, match="tag"):
        TagMatch("  ")


def test_and_or_not_truth_table() -> None:
    t, f = Literal(True), Literal(False)
    empty: Context = frozenset()
    assert interpret(And(t, t), empty) is True
    assert interpret(And(t, f), empty) is False
    assert interpret(Or(f, t), empty) is True
    assert interpret(Or(f, f), empty) is False
    assert interpret(Not(t), empty) is False
    assert interpret(Not(f), empty) is True


def test_nested_expression() -> None:
    # (scout OR medic) AND NOT compromised
    expr: Expression = And(
        Or(TagMatch("scout"), TagMatch("medic")),
        Not(TagMatch("compromised")),
    )
    assert interpret(expr, frozenset({"scout"})) is True
    assert interpret(expr, frozenset({"medic", "night"})) is True
    assert interpret(expr, frozenset({"scout", "compromised"})) is False
    assert interpret(expr, frozenset({"rifle"})) is False


def test_sample_filter_agents() -> None:
    filt = build_sample_filter()
    # (scout|medic) & !compromised & night
    assert interpret(filt, frozenset({"scout", "night"})) is True
    assert interpret(filt, frozenset({"medic", "night"})) is True
    assert interpret(filt, frozenset({"medic"})) is False  # missing night
    assert (
        interpret(filt, frozenset({"scout", "night", "compromised"})) is False
    )
    assert interpret(filt, frozenset({"rifle", "night"})) is False


def test_interpret_delegates_to_node() -> None:
    """Public interpret() is the client entry; same result as expr.interpret."""
    expr = TagMatch("ops")
    ctx = frozenset({"ops"})
    assert interpret(expr, ctx) is expr.interpret(ctx) is True


def test_expression_protocol_satisfied() -> None:
    nodes: list[Expression] = [
        Literal(True),
        TagMatch("x"),
        And(Literal(True), TagMatch("x")),
        Or(Literal(False), TagMatch("x")),
        Not(Literal(False)),
    ]
    ctx = frozenset({"x"})
    for n in nodes:
        assert isinstance(n, Expression)
        assert isinstance(n.interpret(ctx), bool)


def test_describe_covers_nodes() -> None:
    expr = And(TagMatch("a"), Not(Or(Literal(False), TagMatch("b"))))
    s = describe(expr)
    assert "tag:a" in s
    assert "AND" in s
    assert "NOT" in s
    assert "OR" in s


def test_main_prints_name_wall_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Name wall: Interpreter = evaluate sentences of language/AST" in out
    assert "filter AST:" in out
    assert "interpret(filter, agent_tags):" in out
    assert "OK: interpreter demo" in out
