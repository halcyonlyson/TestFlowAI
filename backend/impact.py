"""Requirement impact uses only business text and project relationships."""
from collections import Counter, defaultdict
import re
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select

from .models import Requirement, TestCase, utc_now
from .similarity import cosine, normalize

MAX_INDIRECT = 100
MAX_SUGGESTIONS = 10
STOP = set("the a an in on and of to is for must should be with or from".split())


def baseline(requirement):
    return requirement.revisions or [{
        "number": 1, "actor_id": None, "timestamp": None, "before": None,
        "after": {"title": requirement.title, "description": requirement.description},
        "plan": [],
    }]


def words(text):
    return [w for w in re.findall(r"\w+", normalize(text)) if w not in STOP]


def changes(before, after):
    parts = []
    for field in ("title", "description"):
        if before[field] == after[field]:
            continue
        old, new = words(before[field]), words(after[field])
        for source, target in ((old, new), (new, old)):
            delta = Counter(source) - Counter(target)
            indices = [i for i, w in enumerate(source) if w in delta]
            if indices:
                nearby = sorted({n for i in indices for n in range(max(0, i-4), min(len(source), i+5))})
                parts.append(" ".join(source[n] for n in nearby))
            elif old != new:
                parts.append(" ".join(source))
    return parts


def overlap(parts, case):
    fields = [case.title, case.description, case.preconditions, *case.test_steps, case.expected_result]
    candidates = [" ".join(words(v)) for v in fields if v]
    return round(max((cosine([part], [field]) for part in parts for field in candidates
                      if set(part.split()).intersection(field.split())),
                     default=0), 4)


def proposal(case, direct, score=None):
    if direct:
        risk = "HIGH" if case.priority == "HIGH" else "MEDIUM"
        reason = f"Direct requirement link. Case priority: {case.priority}."
    else:
        risk = "HIGH" if score >= .65 and case.priority == "HIGH" else (
            "MEDIUM" if score >= .35 else "LOW")
        reason = f"Changed wording overlaps case content (cosine {score:.4f}). Priority: {case.priority}."
    return {"id": uuid4().hex, "case_id": case.id, "identity": case.regression_key,
            "kind": "DIRECT" if direct else "POTENTIAL", "risk": risk, "reason": reason,
            "priority": case.priority, "score": score, "review_status": "PENDING"}


def build_plan(db, req, before, after):
    direct = db.scalars(select(TestCase).where(TestCase.requirement_id == req.id)
                        .order_by(TestCase.id)).all()
    plan = [proposal(case, True) for case in direct]
    parts = changes(before, after)
    if parts:
        query = (select(TestCase).join(Requirement, Requirement.id == TestCase.requirement_id)
                 .where(Requirement.project_id == req.project_id, Requirement.id != req.id)
                 .order_by(TestCase.id.desc()).limit(MAX_INDIRECT))
        ranked = [(overlap(parts, case), case) for case in db.scalars(query)]
        ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
        plan.extend(proposal(case, False, score) for score, case in ranked[:MAX_SUGGESTIONS]
                    if score >= .18)
    return plan


def revise(db, req, data):
    after = {"title": data.title, "description": data.description}
    history = []
    if req.id is not None:
        if req.project_id != data.project_id:
            if req.revision > 1:
                raise HTTPException(409, "Cannot move requirement history across projects")
            # Legacy admin move of a requirement without downstream history.
        else:
            history = baseline(req)
            if history[-1]["after"] == after:
                return
    before = history[-1]["after"] if history else None
    req.revisions = [*history, {
        "number": len(history)+1, "before": before, "after": after,
        "actor_id": db.info["actor"].id, "timestamp": utc_now(),
        "plan": build_plan(db, req, before, after) if before else [],
    }]


def project_state(db, project_id):
    revisions, active = {}, defaultdict(dict)
    cutoff = defaultdict(int)
    for req_id, history in db.execute(select(Requirement.id, Requirement.revisions)
                                      .where(Requirement.project_id == project_id)):
        revisions[req_id] = len(history or []) or 1
        for entry in history or []:
            for item in entry["plan"]:
                identity = item["identity"]
                # A later change to the same requirement supersedes a repeated suggestion.
                active[identity][req_id] = dict(item, requirement_id=req_id, revision=entry["number"])
                cutoff[identity] = max(cutoff[identity], item.get("cutoff", 0))
    return revisions, active, cutoff


def progress(item, current):
    if item["review_status"] == "EXCLUDED":
        return "EXCLUDED"
    if item["review_status"] == "PENDING":
        return "NEEDS_REVIEW"
    if current and current["result"] != "BLOCKED":
        return "COMPLETED"
    return "RETEST"
