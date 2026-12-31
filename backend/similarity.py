"""Bounded lexical comparisons. IDF is local to the pair, independent of project churn."""
import math
import re
import unicodedata
from collections import Counter
from itertools import islice

from pydantic import BaseModel, ConfigDict, Field

from .schemas import Label, Step

WEIGHTS = {"title": 30, "description": 10, "preconditions": 5,
           "test_steps": 25, "expected_result": 30}
TOKEN_LIMIT = 512
TOKEN = re.compile(r"\w+|[^\w\s]")


class Text(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid", strict=True)
    title: Label
    description: str = Field(max_length=2000)
    preconditions: str = Field(max_length=2000)
    test_steps: list[Step] = Field(min_length=1, max_length=20)
    expected_result: str = Field(min_length=1, max_length=2000)


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def prepare(case):
    fields = {}
    for key in WEIGHTS:
        value = getattr(case, key)
        parts = value if isinstance(value, list) else [value]
        fields[key] = tuple(normalize(x) for x in parts)
    return fields


def terms(parts):
    tokens = [m.group() for m in islice(TOKEN.finditer("\n".join(parts)), TOKEN_LIMIT)]
    counts = Counter(tokens)
    counts.update(zip(tokens, tokens[1:]))
    return counts


def cosine(left, right):
    a, b = terms(left), terms(right)
    if not a or not b:
        return 0.0

    # Smoothed idf = 1 + log((N + 1)/(df + 1)), N = 2.
    def vector(counts, other):
        return {k: (1 + math.log(v)) * (1 if k in other else 1 + math.log(3 / 2))
                for k, v in counts.items()}

    x, y = vector(a, b), vector(b, a)
    dot = sum(v * y.get(k, 0) for k, v in x.items())
    return dot / (math.hypot(*x.values()) * math.hypot(*y.values()))


def compare(a, b):
    active = [k for k in WEIGHTS if any(a[k]) or any(b[k])]
    if not active:
        return None
    if a == b:
        return dict(method="exact", score=1.0, reason="All five normalized fields match.")
    scores = {k: 1.0 if a[k] == b[k] else cosine(a[k], b[k]) for k in active}
    score = sum(WEIGHTS[k] * scores[k] for k in active) / sum(WEIGHTS[k] for k in active)
    if score <= 0:
        return None
    closest = max(active, key=scores.get).replace("_", " ")
    reason = f"Strongest overlap: {closest}."
    if a["expected_result"] != b["expected_result"]:
        reason += " Expected results differ. Check whether the objectives conflict."
    if a["title"] != b["title"]:
        reason += " Titles differ."
    return dict(method="tfidf_cosine", score=min(0.9999, round(score, 4)), reason=reason)
