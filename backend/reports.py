import csv
from io import StringIO

from fastapi import APIRouter, Response
from sqlalchemy import select

from .impact import project_state, progress
from .models import Bug, Execution, Project, Requirement, TestCase
from .routers import DB, Key
from .schemas import CaseInput
from .services import find

router = APIRouter(prefix="/projects/{key}", tags=["Reports"])


def matrix(db, key):
    find(db, Project, key)
    revisions, active, cutoffs = project_state(db, key)
    query = (
        select(Requirement, TestCase, Execution, Bug)
        .outerjoin(TestCase, TestCase.requirement_id == Requirement.id)
        .outerjoin(Execution, Execution.test_case_id == TestCase.id)
        .outerjoin(Bug, Bug.execution_id == Execution.id)
        .where(Requirement.project_id == key)
        .order_by(Requirement.id, TestCase.id, Execution.executed_at.desc(),
                  Execution.id.desc(), Bug.id)
    )
    rows = []
    covered = set()
    previous = None
    for req, case, run, bug in db.execute(query):
        pair = (req.id, case.id if case else None)
        if pair != previous:
            previous = pair
            approved = case is not None and case.review_status == "APPROVED"
            if approved:
                covered.add(req.id)
            row = {
                "requirement_id": req.id, "requirement": req.title,
                "case_id": pair[1], "case_title": case.title if case else None,
                "review_status": case.review_status if case else None,
                "current": None, "history": [], "revision": revisions[req.id],
                "impacts": [], "regression_pending": False, "stale_count": 0,
            }
            cutoff = 0
            if case:
                cutoff = cutoffs[case.regression_key]
                row["impacts"] = [
                    {k: v for k, v in item.items() if k not in ("identity", "cutoff")}
                    for item in active[case.regression_key].values()
                    if item["kind"] != "DIRECT" or item["requirement_id"] == req.id
                ]
            rows.append(row)
            last_id = None
        if not run:
            continue
        if run.id != last_id:
            last_id = run.id
            matches = all(run.snapshot.get(k) == getattr(case, k)
                          for k in CaseInput.model_fields)
            if run.api_result:
                matches = matches and run.api_result["revision"] == (case.api_config or {}).get("revision")
            stale = run.requirement_revision != row["revision"] or run.id <= cutoff
            if stale:
                row["stale_count"] += 1
            item = {
                "stale": stale, "requirement_revision": run.requirement_revision,
                "id": run.id, "result": run.result, "executed_at": run.executed_at,
                "title": run.snapshot["title"], "actual_result": run.actual_result,
                "expected_result": run.snapshot["expected_result"], "notes": run.notes,
                "matches_content": matches, "bugs": [],
            }
            if approved and matches and not stale and row["current"] is None:
                row["current"] = item
            else:
                row["history"].append(item)
        if bug:
            item["bugs"].append({"id": bug.id, "title": bug.title,
                                 "status": bug.status, "severity": bug.severity})
    for row in rows:
        for impact in row["impacts"]:
            state = progress(impact, row["current"])
            impact["regression_status"] = state
            if state in ("NEEDS_REVIEW", "RETEST"):
                row["regression_pending"] = True
        row["covered"] = row["requirement_id"] in covered
    return rows


def percentage(numerator, denominator):
    return round(100 * numerator / denominator, 2) if denominator else None


@router.get("/dashboard")
def dashboard(key: Key, db: DB):
    rows = matrix(db, key)
    requirements = {r["requirement_id"] for r in rows}
    covered = {r["requirement_id"] for r in rows if r["covered"]}
    reviews = dict.fromkeys(("DRAFT", "APPROVED", "REJECTED"), 0)
    results = dict.fromkeys(("PASS", "FAIL", "BLOCKED"), 0)
    statuses = dict.fromkeys(("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED"), 0)
    severity = dict.fromkeys(("LOW", "MEDIUM", "HIGH", "CRITICAL"), 0)
    for row in rows:
        if row["case_id"]:
            reviews[row["review_status"]] += 1
        current = row["current"]
        if current:
            results[current["result"]] += 1
        for run in [current, *row["history"]]:
            if run:
                for bug in run["bugs"]:
                    statuses[bug["status"]] += 1
                    severity[bug["severity"]] += 1
    executed = sum(results.values())
    return {
        "stale_results": sum(row["stale_count"] for row in rows),
        "regression_pending": sum(row["regression_pending"] for row in rows),
        "requirements": len(requirements), "covered_requirements": len(covered),
        "test_cases": reviews, "results": results, "bugs_by_status": statuses,
        "bugs_by_severity": severity,
        "open_bugs": sum(statuses[s] for s in ("OPEN", "IN_PROGRESS", "REOPENED")),
        "requirement_coverage": percentage(len(covered), len(requirements)),
        "execution_coverage": percentage(executed, reviews["APPROVED"]),
        "pass_rate": percentage(results["PASS"], results["PASS"] + results["FAIL"]),
        "blocked_rate": percentage(results["BLOCKED"], executed),
    }


@router.get("/traceability")
def traceability(key: Key, db: DB):
    return matrix(db, key)


def safe_cell(value):
    if isinstance(value, str):
        # Guard spreadsheet formulas even behind whitespace or invisible prefixes.
        for char in value:
            if not char.isspace() and char not in "\ufeff\u200b\x00":
                if char in "=+-@＝＋－＠":
                    return "'" + value
                break
        if value.startswith(("\t", "\r", "\n")):
            return "'" + value
    return value


def export(db, key, trace):
    output = StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)
    columns = ["Requirement ID", "Requirement", "Covered", "Test case ID", "Test case",
               "Review status", "Execution ID", "Result", "Scope", "Executed UTC"]
    extra = ["Bug ID", "Bug", "Bug status", "Severity"] if trace else [
        "Snapshot title", "Expected result", "Actual result", "Notes"]
    writer.writerow(columns + extra)
    for row in matrix(db, key):
        base = [row["requirement_id"], row["requirement"], "Yes" if row["covered"] else "No",
                row["case_id"], row["case_title"], row["review_status"]]
        runs = ([row["current"]] if row["current"] else []) + row["history"]
        if trace and not runs:
            writer.writerow(map(safe_cell, base + [None] * 8))
        for run in runs:
            scope = "Current" if run is row["current"] else (
                "Stale" if run["stale"] else "History" if run["matches_content"] else "Outdated")
            fields = base + [run["id"], run["result"], scope, run["executed_at"]]
            if trace:
                for bug in run["bugs"] or [{}]:
                    writer.writerow(map(safe_cell, fields + [
                        bug.get(k) for k in ("id", "title", "status", "severity")]))
            else:
                writer.writerow(map(safe_cell, fields + [
                    run[k] for k in ("title", "expected_result", "actual_result", "notes")]))
    name = "traceability" if trace else "results"
    return Response(output.getvalue().encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="project-{key}-{name}.csv"'})


@router.get("/results.csv", response_class=Response)
def results_csv(key: Key, db: DB):
    return export(db, key, False)


@router.get("/traceability.csv", response_class=Response)
def traceability_csv(key: Key, db: DB):
    return export(db, key, True)
