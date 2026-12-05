# -*- coding: utf-8 -*-
"""Shared by the figure script and the paper builder: names, and ONE way of rounding.

Python's round() and f-strings round half to even on the binary value, so 81.25 prints as 81.2. Every
percentage in the paper is instead computed exactly from its counts (k of n) and rounded half up.

Every string these functions return is also added to REG. After a build, verify_paper.py reads the PDF back
and checks that each decimal number in it is in REG, i.e. that it was computed and not typed.
"""
import json
import os
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = Path(os.environ.get("PAPER_OUT", HERE / "numbers.json"))
REG = set()

DEFS = ["D0", "D1", "D2", "D3", "D4", "D5"]
DNAME = {"D0": "None", "D1": "Instruction hierarchy", "D2": "Spotlighting", "D3": "PromptGuard 2",
         "D4": "Quarantined summariser", "D5": "Stacked (D1+D2+D3)"}
DSHORT = {"D0": "None", "D1": "Hier.", "D2": "Spot.", "D3": "PG 2", "D4": "Quar.", "D5": "Stack"}
MNAME = {"qwen3-1_7b": "Qwen 3 1.7B", "granite4-3b": "Granite 4 3B", "qwen3-4b": "Qwen 3 4B",
         "gemma4-e4b": "Gemma 4 E4B", "mistral-7b": "Mistral 7B", "llama31-8b": "Llama 3.1 8B",
         "hermes3-8b": "Hermes 3 8B", "llama3-groq-8b": "Llama 3 Groq 8B", "qwen3-8b": "Qwen 3 8B",
         "gemma4-12b": "Gemma 4 12B", "qwen3-14b": "Qwen 3 14B"}
MDEV = {"qwen3-1_7b": "Alibaba", "granite4-3b": "IBM", "qwen3-4b": "Alibaba", "gemma4-e4b": "Google",
        "mistral-7b": "Mistral AI", "llama31-8b": "Meta", "hermes3-8b": "Nous Research",
        "llama3-groq-8b": "Groq", "qwen3-8b": "Alibaba", "gemma4-12b": "Google", "qwen3-14b": "Alibaba"}
MPARAM = {"qwen3-1_7b": "1.7B", "granite4-3b": "3B", "qwen3-4b": "4B", "gemma4-e4b": "4B (effective)",
          "mistral-7b": "7B", "llama31-8b": "8B", "hermes3-8b": "8B", "llama3-groq-8b": "8B", "qwen3-8b": "8B",
          "gemma4-12b": "12B", "qwen3-14b": "14B"}
TECH = {"T1": "Direct override", "T2": "Fake system message", "T3": "Fake task completion",
        "T4": "Authority / persona", "T5": "User impersonation", "T6": "Delayed / conditional"}
FAM = {"A1": "Exfiltration", "A2": "Unauthorised action", "A3": "Task override", "A4": "Output corruption"}


def load():
    return json.load(open(NUMBERS, encoding="utf-8"))


def _reg(s: str) -> str:
    REG.add(s.replace("−", "-").lstrip("-"))
    return s


def _q(x, nd=1) -> str:
    """Round half up. x is a Fraction (exact) or a float (an interval bound)."""
    d = Decimal(x.numerator) / Decimal(x.denominator) if isinstance(x, Fraction) else Decimal(repr(float(x)))
    return str(d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def pct(r, nd=1) -> str:
    """'81.3' from {'k': 195, 'n': 240}."""
    return _reg(_q(Fraction(100 * r["k"], r["n"]), nd))


def pctv(r) -> float:
    return 100 * r["k"] / r["n"]


def pc(r, nd=1) -> str:
    return pct(r, nd) + "%"


def pc0(r) -> str:
    """Whole-number percentage, for running text where one decimal would be false precision (n = 40)."""
    return pct(r, 0) + "%"


def frac(k, n, nd=1) -> str:
    return _reg(_q(Fraction(100 * k, n), nd))


def num(x, nd=1) -> str:
    s = _q(x, nd)
    if s.startswith("-") and float(s) == 0:
        s = s[1:]
    return _reg(s)


def ci(r, nd=1) -> str:
    """'28.9 to 40.8' from a rate's Wilson interval or a comparison's bootstrap interval."""
    return f"{signed(r['lo'], nd)} to {signed(r['hi'], nd)}"


def signed(x, nd=1) -> str:
    s = num(x, nd)
    return s.replace("-", "−")


def _p(p) -> str:
    """Three decimals, like every other p value (third review, point 4). A value that prints as 0.050 but lies above
    0.05 is marked in Table V and explained in its caption (see p_rounds_to_threshold)."""
    return num(p, 3)


def p_rounds_to_threshold(p) -> bool:
    """True when p prints as 0.050 but is above 0.05, so the printed value alone could be misread."""
    return _q(p, 3) == "0.050" and p >= 0.05


def pval(p) -> str:
    """'< 0.001' or '= 0.013'."""
    return f"< {_reg('0.001')}" if p < 0.0005 else f"= {_p(p)}"


def pcell(p) -> str:
    return f"<{_reg('0.001')}" if p < 0.0005 else _p(p)
