"""Bounded exact polynomial checks; no execution, symbolic string parsing or proof claims."""
from fractions import Fraction
import re

MAX_TERMS = 128
MAX_DEGREE = 12
MAX_NODES = 128
NUMBER = re.compile(r"[+-]?(?:[0-9]{1,18}(?:\.[0-9]{1,12})?|[0-9]{1,18}/[1-9][0-9]{0,17})\Z")
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,23}\Z")


def rational(value):
    if not isinstance(value, str) or not NUMBER.fullmatch(value):
        raise ValueError("use bounded exact decimal or rational strings")
    return Fraction(value)


def bounded(p):
    p = {k: v for k, v in p.items() if v}
    if len(p) > MAX_TERMS or any(sum(k) > MAX_DEGREE or max(v.numerator.bit_length(),
            v.denominator.bit_length()) > 512 for k, v in p.items()):
        raise ValueError("polynomial complexity limit")
    return p


def add(a, b, sign=1):
    p = dict(a)
    for k, v in b.items():
        p[k] = p.get(k, 0) + sign * v
    return bounded(p)


def mul(a, b):
    p = {}
    for j, x in a.items():
        for k, y in b.items():
            key = tuple(u+v for u, v in zip(j, k))
            if sum(key) > MAX_DEGREE:
                raise ValueError("degree limit")
            p[key] = p.get(key, 0) + x*y
    return bounded(p)


def evaluate(spec):
    """AST: {'const':'2'}, {'var':'x'}, {'op':'add|sub|mul|pow','args':[...]}.
    pow's second operand is an integer 0..12. Domains are exact closed intervals.
    Identity is global over the rationals for the submitted polynomial, not the paper.
    """
    variables = spec["variables"]
    if not isinstance(variables, list) or not 1 <= len(variables) <= 6 or any(
            not isinstance(v,str) or not NAME.fullmatch(v) for v in variables) or len(set(variables)) != len(variables):
        raise ValueError("invalid variables")
    zero = (0,) * len(variables)
    count = 0

    def parse(node, depth=0):
        nonlocal count
        count += 1
        if count > MAX_NODES or depth > 16 or not isinstance(node, dict):
            raise ValueError("expression complexity/type limit")
        if set(node) == {"const"}:
            return bounded({zero: rational(node["const"])})
        if set(node) == {"var"} and node["var"] in variables:
            return {tuple(int(v == node["var"]) for v in variables): Fraction(1)}
        if set(node) != {"op", "args"} or not isinstance(node["args"], list) or len(node["args"]) != 2:
            raise ValueError("unsupported expression")
        op, (left, right) = node["op"], node["args"]
        a = parse(left, depth+1)
        if op == "pow":
            if type(right) is not int or not 0 <= right <= MAX_DEGREE:
                raise ValueError("unsupported exponent")
            p = {zero: Fraction(1)}
            for _ in range(right):
                p = mul(p, a)
            return p
        b = parse(right, depth+1)
        if op in ("add", "sub"):
            return add(a, b, -1 if op == "sub" else 1)
        if op == "mul":
            return mul(a, b)
        raise ValueError("unsupported operator")

    difference = add(parse(spec["lhs"]), parse(spec["rhs"]), -1)
    relation = spec["relation"]
    if relation not in ("eq", "le", "ge", "lt", "gt"):
        raise ValueError("unsupported relation")
    domain = spec["domain"]
    if not isinstance(domain, dict) or set(domain) != set(variables):
        raise ValueError("explicit domain required")
    intervals = {}
    for k, interval in domain.items():
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError("closed interval required")
        lo, hi = map(rational, interval)
        if lo > hi:
            raise ValueError("empty domain")
        intervals[k] = lo, hi
    points = spec.get("points", [])
    if not isinstance(points, list) or len(points) > 32:
        raise ValueError("point limit")
    witness = None
    for point in points:
        if not isinstance(point, dict) or set(point) != set(variables):
            raise ValueError("complete point required")
        values = [rational(point[v]) for v in variables]
        if any(not intervals[v][0] <= x <= intervals[v][1] for v,x in zip(variables,values)):
            raise ValueError("point outside declared domain")
        delta = Fraction(0)
        for powers, coefficient in difference.items():
            term = coefficient
            for power, val in zip(powers, values):
                term *= val ** power
            delta += term
        ok = {"eq": delta == 0, "le": delta <= 0, "ge": delta >= 0,
              "lt": delta < 0, "gt": delta > 0}[relation]
        if not ok and witness is None:
            witness = {"point": point, "lhs_minus_rhs": str(delta)}
    scope = "Exact submitted polynomial AST and declared domain; transcription and scientific assumptions require review."
    if witness:
        return {"verdict": "counterexample", "witness": witness, "scope": scope}
    if relation in ("eq", "le", "ge") and not difference:
        return {"verdict": "polynomial_identity", "scope": scope}
    return {"verdict": "unverified", "scope": scope}
