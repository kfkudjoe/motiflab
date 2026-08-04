"""
Interpreter — tiny mission filter language over agent tags.

Name wall: Interpreter = evaluate sentences of a language/AST.
  - Interpreter (GoF): each Expression node knows how to interpret itself
    against a Context. Clients build an AST, then call interpret(ctx) once;
    evaluation walks the tree (no ad-hoc if/else soup for each filter shape).
  - Not: a full programming language, parser, or REPL. This demo is AST-only
    (nodes constructed in Python). No lexer/grammar — the “language” is the
    Expression tree itself.

Domain (mission filter):
  Context   → frozenset of agent capability tags (e.g. {"scout", "night"})
  Expression AST nodes:
    Literal(value: bool)     — constant true/false
    TagMatch(tag: str)       — true iff tag ∈ context
    And(left, right)         — short-circuit AND
    Or(left, right)          — short-circuit OR
    Not(inner)               — negation
  interpret(expr, ctx) → bool

Example filter: And(TagMatch("scout"), Not(TagMatch("compromised")))
  → true only for agents tagged scout and not compromised.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

# Context for interpretation: the set of tags an agent currently holds.
Context = frozenset[str]


# --- Expression protocol -----------------------------------------------------


@runtime_checkable
class Expression(Protocol):
    """Uniform AST surface: every node evaluates to bool against a Context."""

    def interpret(self, ctx: Context) -> bool:
        """Evaluate this expression against agent tags *ctx*."""
        ...


# --- Terminal expressions ----------------------------------------------------


@dataclass(frozen=True)
class Literal:
    """Constant boolean leaf — no dependence on context tags."""

    value: bool

    def interpret(self, ctx: Context) -> bool:
        return self.value


@dataclass(frozen=True)
class TagMatch:
    """True iff *tag* is present in the agent tag context."""

    tag: str

    def __post_init__(self) -> None:
        if not self.tag or not self.tag.strip():
            raise ValueError("tag must be non-empty")
        object.__setattr__(self, "tag", self.tag.strip())

    def interpret(self, ctx: Context) -> bool:
        return self.tag in ctx


# --- Non-terminal (composite) expressions ------------------------------------


@dataclass(frozen=True)
class And:
    """Conjunction: left and right must both interpret true (short-circuit)."""

    left: Expression
    right: Expression

    def interpret(self, ctx: Context) -> bool:
        return self.left.interpret(ctx) and self.right.interpret(ctx)


@dataclass(frozen=True)
class Or:
    """Disjunction: either side true suffices (short-circuit)."""

    left: Expression
    right: Expression

    def interpret(self, ctx: Context) -> bool:
        return self.left.interpret(ctx) or self.right.interpret(ctx)


@dataclass(frozen=True)
class Not:
    """Negation of a single sub-expression."""

    inner: Expression

    def interpret(self, ctx: Context) -> bool:
        return not self.inner.interpret(ctx)


# --- Public evaluate entry (thin alias for client clarity) -------------------


def interpret(expr: Expression, ctx: Context) -> bool:
    """
    Evaluate *expr* against agent tag set *ctx*.

    Clients hold Expression only — they never branch on node kind to compute
    the boolean; each node implements interpret.
    """
    return expr.interpret(ctx)


def build_sample_filter() -> Expression:
    """
    Sample mission filter AST:

        (scout OR medic) AND NOT compromised AND night-capable

    Built as:
        And(
          And(Or(TagMatch("scout"), TagMatch("medic")),
              Not(TagMatch("compromised"))),
          TagMatch("night"),
        )
    """
    role = Or(TagMatch("scout"), TagMatch("medic"))
    clean = Not(TagMatch("compromised"))
    return And(And(role, clean), TagMatch("night"))


def describe(expr: Expression) -> str:
    """Compact AST pretty-print for demo output (not part of interpret)."""
    if isinstance(expr, Literal):
        return "true" if expr.value else "false"
    if isinstance(expr, TagMatch):
        return f"tag:{expr.tag}"
    if isinstance(expr, Not):
        return f"NOT({describe(expr.inner)})"
    if isinstance(expr, And):
        return f"({describe(expr.left)} AND {describe(expr.right)})"
    if isinstance(expr, Or):
        return f"({describe(expr.left)} OR {describe(expr.right)})"
    return repr(expr)


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Print interpret results for sample agents against the mission filter."""
    print("Interpreter demo · tiny mission filter language")
    print("Name wall: Interpreter = evaluate sentences of language/AST")
    print()

    filt: Expression = build_sample_filter()
    print(f"filter AST: {describe(filt)}")
    print()

    agents: list[tuple[str, Context]] = [
        ("A1 night-scout", frozenset({"scout", "night"})),
        ("A2 day-medic", frozenset({"medic"})),
        ("A3 compromised scout", frozenset({"scout", "night", "compromised"})),
        ("A4 night-medic", frozenset({"medic", "night"})),
        ("A5 rifle only", frozenset({"rifle", "night"})),
    ]

    print("interpret(filter, agent_tags):")
    for name, tags in agents:
        ok = interpret(filt, tags)
        tag_s = ",".join(sorted(tags)) or "(none)"
        print(f"  {name:24} tags={{{tag_s}}} → {ok}")

    print()
    # Contrast: Literal + nested Not without any client type-switch on AST.
    always = interpret(Literal(True), frozenset())
    never = interpret(Not(Literal(True)), frozenset())
    print(f"  Literal(True)          → {always}")
    print(f"  Not(Literal(True))     → {never}")
    print()
    print("OK: interpreter demo (AST evaluate · mission filter)")


if __name__ == "__main__":
    main()
