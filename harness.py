"""HORUS — Agent harness for Physical-Engineering's Last Exam.

Honest minimal harness: plan -> symbolic/numeric calculation with
sympy when available -> unit/consistency verification -> answer with
evidence. No fabricated metrics: every result carries the steps that
produced it, and unsupported problems return an explicit limitation.
"""
from __future__ import annotations

import json
import math
import re
import time
from dataclasses import dataclass, field, asdict

try:
    import sympy as sp
    HAS_SYMPY = True
except Exception:  # pragma: no cover
    sp = None
    HAS_SYMPY = False

# SI base-dimension vectors: (L, M, T, I, Theta, N, J)
UNITS = {
    "m": (1, 0, 0, 0, 0, 0, 0), "km": (1, 0, 0, 0, 0, 0, 0),
    "cm": (1, 0, 0, 0, 0, 0, 0), "mm": (1, 0, 0, 0, 0, 0, 0),
    "kg": (0, 1, 0, 0, 0, 0, 0), "g": (0, 1, 0, 0, 0, 0, 0),
    "s": (0, 0, 1, 0, 0, 0, 0), "min": (0, 0, 1, 0, 0, 0, 0),
    "h": (0, 0, 1, 0, 0, 0, 0),
    "A": (0, 0, 0, 1, 0, 0, 0), "K": (0, 0, 0, 0, 1, 0, 0),
    "mol": (0, 0, 0, 0, 0, 1, 0), "cd": (0, 0, 0, 0, 0, 0, 1),
    "N": (1, 1, -2, 0, 0, 0, 0), "J": (2, 1, -2, 0, 0, 0, 0),
    "W": (2, 1, -3, 0, 0, 0, 0), "Pa": (-1, 1, -2, 0, 0, 0, 0),
    "Hz": (0, 0, -1, 0, 0, 0, 0), "V": (2, 1, -3, -1, 0, 0, 0),
    "ohm": (2, 1, -3, -2, 0, 0, 0),
}
SCALE = {"km": 1e3, "cm": 1e-2, "mm": 1e-3, "g": 1e-3, "min": 60.0, "h": 3600.0}


def parse_unit(expr: str):
    """Return (dimension vector, scale to SI) for e.g. 'kg*m/s^2'."""
    dim = [0] * 7
    scale = 1.0
    expr = expr.strip().replace(" ", "")
    if not expr or expr in ("1", "-"):
        return tuple(dim), scale
    for part in re.split(r"(?=[*/])", expr):
        sign = 1
        if part.startswith("*"):
            part = part[1:]
        elif part.startswith("/"):
            sign, part = -1, part[1:]
        m = re.fullmatch(r"([A-Za-z]+)(?:\^(-?\d+))?", part)
        if not m or m.group(1) not in UNITS:
            raise ValueError(f"unknown unit: {part!r}")
        unit, power = m.group(1), int(m.group(2) or 1) * sign
        for i in range(7):
            dim[i] += UNITS[unit][i] * power
        scale *= SCALE.get(unit, 1.0) ** power
    return tuple(dim), scale


@dataclass
class Step:
    stage: str
    detail: str
    ok: bool = True


@dataclass
class Result:
    problem: str
    answer: str | None
    value_si: float | None
    unit: str | None
    steps: list = field(default_factory=list)
    verified: bool = False
    limitation: str | None = None
    elapsed_s: float = 0.0

    def to_dict(self):
        return asdict(self)


class HorusHarness:
    """Plan, calculate, verify. Deterministic core; an LLM (declared in
    submission.yaml) is used only upstream to translate a free-text
    problem into the structured form consumed here, so every numeric
    claim is reproducible without a model call."""

    def solve_expression(self, problem: str, expression: str,
                         variables: dict, expected_unit: str) -> Result:
        """Evaluate `expression` with `variables` = {name: (value, unit)}.

        Verifies that the dimensional analysis of the expression matches
        `expected_unit` before trusting the number.
        """
        t0 = time.time()
        steps = [Step("plan", f"expression={expression!r} expected_unit={expected_unit!r}")]
        try:
            exp_dim, exp_scale = parse_unit(expected_unit)
            # Dimensional check: substitute each variable's dimension.
            dim = [0] * 7
            values_si = {}
            for name, (value, unit) in variables.items():
                d, s = parse_unit(unit)
                values_si[name] = value * s
                steps.append(Step("units", f"{name}={value} {unit} -> {values_si[name]} SI, dim={d}"))
            if HAS_SYMPY:
                syms = {n: sp.symbols(n) for n in variables}
                expr = sp.sympify(expression, locals=syms)
                # dimension of expression via exponent bookkeeping
                dim = self._expr_dim(expr, variables)
                value = float(expr.subs({syms[n]: values_si[n] for n in variables}).evalf())
                steps.append(Step("calculate", f"sympy: {expr} = {value} (SI)"))
            else:
                value = float(eval(expression, {"__builtins__": {}},
                                   {**values_si, "sqrt": math.sqrt, "pi": math.pi}))
                steps.append(Step("calculate", f"python eval = {value} (SI); sympy unavailable"))
                dim = None
            verified = dim is not None and tuple(dim) == exp_dim
            steps.append(Step("verify",
                              f"expression dim={dim} vs expected dim={exp_dim} -> {'MATCH' if verified else 'MISMATCH'}",
                              ok=verified))
            shown = value / exp_scale
            return Result(problem, f"{shown:.6g} {expected_unit}" if verified else None, value,
                          expected_unit, steps, verified,
                          None if verified else "dimensional mismatch; number not trusted",
                          time.time() - t0)
        except Exception as e:
            steps.append(Step("error", f"{type(e).__name__}: {e}", ok=False))
            return Result(problem, None, None, expected_unit, steps, False,
                          f"could not solve: {e}", time.time() - t0)

    def _expr_dim(self, expr, variables):
        dims = {n: parse_unit(u)[0] for n, (_, u) in variables.items()}
        def dim_of(e):
            if e.is_Symbol:
                return list(dims[str(e)])
            if e.is_number:
                return [0] * 7
            if e.is_Add:
                ds = [dim_of(a) for a in e.args]
                if any(d != ds[0] for d in ds):
                    raise ValueError(f"adding incompatible dimensions {ds}")
                return ds[0]
            if e.is_Mul:
                out = [0] * 7
                for a in e.args:
                    d = dim_of(a)
                    out = [out[i] + d[i] for i in range(7)]
                return out
            if e.is_Pow:
                base, exp = e.args
                if not exp.is_number:
                    raise ValueError("non-numeric exponent dimension")
                return [d * float(exp) for d in dim_of(base)]
            if e.func.__name__ in ("sqrt",):
                return [d / 2 for d in dim_of(e.args[0])]
            raise ValueError(f"dimension unknown for {e.func.__name__}")
        return dim_of(expr)

    def solve(self, payload: dict) -> dict:
        """Structured entry point used by serve.py."""
        if payload.get("expression"):
            r = self.solve_expression(payload.get("problem", ""),
                                      payload["expression"],
                                      {k: tuple(v) for k, v in payload.get("variables", {}).items()},
                                      payload.get("expected_unit", "1"))
            return r.to_dict()
        return Result(payload.get("problem", ""), None, None, None,
                      [Step("plan", "no structured expression supplied", ok=False)],
                      False,
                      "free-text translation to a structured expression is done by the declared model upstream; harness core needs expression+variables+expected_unit").to_dict()


if __name__ == "__main__":
    h = HorusHarness()
    demo = h.solve({"problem": "Kinetic energy of 2 kg at 3 m/s",
                    "expression": "0.5*m*v**2",
                    "variables": {"m": [2, "kg"], "v": [3, "m/s"]},
                    "expected_unit": "J"})
    print(json.dumps(demo, indent=2))
