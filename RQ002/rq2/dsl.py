"""The rule language: parsing, limits, canonical forms, random generation.

Semantics are defined in docs/SIMULATOR_SPEC.md section 6. A rule is a nested tuple:

    ('age',)                 feature
    (3.0,)                   constant
    ('+', left, right)       binary operator: + - * / < > min max
    ('if', cond, a, b)       conditional, true when cond > 0
"""
from __future__ import annotations

import math
import random
import re
from typing import Iterator

FEATURES = ("age", "res", "hits", "size", "gap")
BINARY = ("+", "-", "*", "/", "<", ">", "min", "max")
MAX_NODES = 31
MAX_CONST = 1e9

Node = tuple


class RuleError(ValueError):
    """The text is not a valid rule."""


# ------------------------------------------------------------------ parsing
_TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?)|([A-Za-z_]\w*)|(.))", re.S)


def _tokens(text: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        num, name, sym = m.groups()
        if num is not None:
            out.append(("num", num))
        elif name is not None:
            out.append(("name", name))
        elif sym in "+-*/<>(),":
            out.append(("sym", sym))
        else:
            raise RuleError(f"unexpected character {sym!r}")
        pos = m.end()
    return out


class _Parser:
    """Precedence, loosest first: comparison (at most one), + -, * /, unary minus."""

    def __init__(self, text: str, names: tuple[str, ...]):
        self.toks = _tokens(text)
        self.names = names
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else ("end", "")

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def expect(self, sym: str):
        t = self.take()
        if t != ("sym", sym):
            raise RuleError(f"expected {sym!r}, found {t[1] or 'end of rule'!r}")

    def comparison(self) -> Node:
        left = self.sum()
        if self.peek() in (("sym", "<"), ("sym", ">")):
            op = self.take()[1]
            left = (op, left, self.sum())
            if self.peek() in (("sym", "<"), ("sym", ">")):
                raise RuleError("comparisons cannot be chained; use parentheses")
        return left

    def sum(self) -> Node:
        left = self.product()
        while self.peek() in (("sym", "+"), ("sym", "-")):
            op = self.take()[1]
            left = (op, left, self.product())
        return left

    def product(self) -> Node:
        left = self.unary()
        while self.peek() in (("sym", "*"), ("sym", "/")):
            op = self.take()[1]
            left = (op, left, self.unary())
        return left

    def unary(self) -> Node:
        if self.peek() == ("sym", "-"):
            self.take()
            inner = self.unary()
            if len(inner) == 1 and isinstance(inner[0], float):
                return (0.0 - inner[0],)
            return ("-", (0.0,), inner)
        return self.atom()

    def atom(self) -> Node:
        kind, val = self.take()
        if kind == "num":
            return (float(val),)
        if kind == "name":
            if val in self.names:
                return (val,)
            arity = {"min": 2, "max": 2, "if": 3}.get(val)
            if arity is None:
                raise RuleError(f"unknown name {val!r}")
            self.expect("(")
            args = [self.comparison()]
            while self.peek() == ("sym", ","):
                self.take()
                args.append(self.comparison())
            self.expect(")")
            if len(args) != arity:
                raise RuleError(f"{val} takes {arity} arguments, found {len(args)}")
            return (val, *args)
        if (kind, val) == ("sym", "("):
            inner = self.comparison()
            self.expect(")")
            return inner
        raise RuleError(f"unexpected {val or 'end of rule'!r}")


def parse(text: str, names: tuple[str, ...] = FEATURES) -> Node:
    """Parse and validate. Raises RuleError when the text is not a legal rule."""
    if not isinstance(text, str):
        raise RuleError("rule must be text")
    p = _Parser(text, names)
    node = p.comparison()
    if p.i != len(p.toks):
        raise RuleError(f"trailing input at {p.peek()[1]!r}")
    validate(node)
    return node


def validate(node: Node) -> None:
    n = size(node)
    if n > MAX_NODES:
        raise RuleError(f"{n} nodes, limit {MAX_NODES}")
    for sub in walk(node):
        if len(sub) == 1 and isinstance(sub[0], float):
            if not math.isfinite(sub[0]) or abs(sub[0]) > MAX_CONST:
                raise RuleError(f"constant out of range: {sub[0]}")


# ------------------------------------------------------------------ views
def walk(node: Node) -> Iterator[Node]:
    yield node
    for c in node[1:]:
        yield from walk(c)


def size(node: Node) -> int:
    return 1 + sum(size(c) for c in node[1:])


def depth(node: Node) -> int:
    return 1 + max((depth(c) for c in node[1:]), default=0)


def features(node: Node) -> set[str]:
    return {s[0] for s in walk(node) if len(s) == 1 and isinstance(s[0], str)}


def state_bytes(node: Node) -> int:
    """Per-object history the rule must store, in bytes (docs/MEMORY.md)."""
    f = features(node)
    return 4 * (bool(f & {"age", "gap"}) + ("res" in f) + ("hits" in f) + ("gap" in f))


def _num(x: float) -> str:
    return str(int(x)) if x == int(x) and abs(x) < 1e16 else repr(x)


_PREC = {"<": 1, ">": 1, "+": 2, "-": 2, "*": 3, "/": 3}


def show(node: Node, outer: int = 0, right: bool = False) -> str:
    """Infix text that parses back to the same tree."""
    op = node[0]
    if len(node) == 1:
        if isinstance(op, float):
            s = _num(op)
            return f"({s})" if s.startswith("-") and outer else s
        return op
    if op in ("min", "max", "if"):
        return f"{op}({', '.join(show(c) for c in node[1:])})"
    p = _PREC[op]
    s = f"{show(node[1], p)} {op} {show(node[2], p, True)}"
    needs = p < outer or (p == outer and (right or p == 1))
    return f"({s})" if needs else s


def rpn(node: Node) -> str:
    """Reverse Polish form understood by the native engine."""
    if len(node) == 1:
        return repr(node[0]) if isinstance(node[0], float) else node[0]
    return " ".join([*(rpn(c) for c in node[1:]), node[0]])


def from_rpn(text: str, names: tuple[str, ...] = FEATURES) -> Node:
    """The inverse of `rpn`."""
    stack: list[Node] = []
    for tok in text.split():
        n = 3 if tok == "if" else 2 if tok in BINARY else 0
        if n:
            stack[-n:] = [(tok, *stack[-n:])]
        else:
            stack.append((tok,) if tok in names else (float(tok),))
    node, = stack
    return node


# ------------------------------------------------------------------ reference evaluation
def evaluate(node: Node, f: dict[str, float]) -> float:
    op = node[0]
    if len(node) == 1:
        return op if isinstance(op, float) else float(f[op])
    if op == "if":
        c, a, b = (evaluate(x, f) for x in node[1:])
        return a if c > 0 else b
    a, b = evaluate(node[1], f), evaluate(node[2], f)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a if b == 0 else a / b
    if op == "<":
        return 1.0 if a < b else 0.0
    if op == ">":
        return 1.0 if a > b else 0.0
    if op == "min":
        return b if b < a else a
    if op == "max":
        return b if a < b else a
    raise AssertionError(op)


# ------------------------------------------------------------------ random generation
def random_constant(rng: random.Random) -> Node:
    """Log-uniform magnitude from 2^-6 to 2^20, rounded to three digits; 0, 1 and 2 are common."""
    if rng.random() < 0.3:
        return (float(rng.choice((0, 1, 2))),)
    return (float(f"{2 ** rng.uniform(-6, 20):.3g}"),)


FUNCTIONS = BINARY + ("if",)
N_TERMINALS = len(FEATURES) + 1  # the features and one ephemeral random constant
P_TERMINAL = N_TERMINALS / (N_TERMINALS + len(FUNCTIONS))  # Koza's uniform choice over all primitives


def random_terminal(rng: random.Random, names: tuple[str, ...] = FEATURES) -> Node:
    return random_constant(rng) if rng.randrange(len(names) + 1) == 0 else (rng.choice(names),)


def random_tree(rng: random.Random, max_depth: int, full: bool, names: tuple[str, ...] = FEATURES) -> Node:
    """Koza's full and grow methods. Depth 1 is a single terminal."""
    if max_depth <= 1 or (not full and rng.random() < P_TERMINAL):
        return random_terminal(rng, names)
    op = rng.choice(FUNCTIONS)
    arity = 3 if op == "if" else 2
    return (op, *(random_tree(rng, max_depth - 1, full, names) for _ in range(arity)))


def random_rule(rng: random.Random, depths: tuple[int, int] = (2, 5)) -> Node:
    """Ramped half-and-half, resampled until it respects the node limit and uses a feature."""
    while True:
        t = random_tree(rng, rng.randint(*depths), rng.random() < 0.5)
        if size(t) <= MAX_NODES and features(t):
            return t


def paths(node: Node, here: tuple[int, ...] = ()) -> Iterator[tuple[int, ...]]:
    yield here
    for i, c in enumerate(node[1:], 1):
        yield from paths(c, here + (i,))


def get(node: Node, path: tuple[int, ...]) -> Node:
    for i in path:
        node = node[i]
    return node


def put(node: Node, path: tuple[int, ...], new: Node) -> Node:
    if not path:
        return new
    i = path[0]
    return (*node[:i], put(node[i], path[1:], new), *node[i + 1:])
