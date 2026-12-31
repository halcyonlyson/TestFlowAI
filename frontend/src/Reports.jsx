import { useEffect, useState } from "react";
import { Download, Search, ArrowRight } from "lucide-react";
import { paths, request } from "./api";
import { Badge, Table, code, date, Loading, ErrorBox, Empty } from "./ui";
import "./reports.css";

const total = (group) => Object.values(group).reduce((a, b) => a + b, 0);
const href = (i, id) => "#/" + paths[i] + "/" + id;

function Chart({ title, group, index }) {
  const sum = total(group);
  return (
    <section className="chart">
      <h2>
        <a href={"#/" + paths[index]}>
          {title} <ArrowRight />
        </a>
        <strong>{sum}</strong>
      </h2>
      <div>
        {Object.entries(group).map(([name, count]) => (
          <div key={name} className="bar">
            <Badge value={name} />
            <div>
              <span
                className={name}
                style={{ width: (sum ? (count / sum) * 100 : 0) + "%" }}
              />
            </div>
            <b>{count}</b>
          </div>
        ))}
      </div>
    </section>
  );
}

function Dashboard({ data: d, project }) {
  const { PASS, FAIL, BLOCKED } = d.results;
  const executed = total(d.results);
  const cards = [
    [
      "Requirement coverage",
      d.requirement_coverage,
      d.covered_requirements,
      d.requirements,
      "requirements covered",
    ],
    [
      "Execution coverage",
      d.execution_coverage,
      executed,
      d.test_cases.APPROVED,
      "approved cases run",
    ],
    ["Pass rate", d.pass_rate, PASS, PASS + FAIL, "decided results passed"],
    ["Blocked rate", d.blocked_rate, BLOCKED, executed, "runs blocked"],
  ];
  return (
    <>
      <div className="metrics">
        {cards.map(([name, value, num, den, caption]) => (
          <article key={name}>
            <h3>{name}</h3>
            <strong>{value === null ? "N/A" : value + "%"}</strong>
            <p>
              {num} / {den} {caption}
            </p>
          </article>
        ))}
      </div>
      <div className="report-summary">
        <a href="#/traceability">
          Requirements <b>{d.requirements}</b>
          <ArrowRight />
        </a>
        <a href="#/traceability">Stale results <b>{d.stale_results}</b></a>
        <a href={href(0, project.id)}>Regression pending <b>{d.regression_pending}</b></a>
        <a href="#/bugs" title="Open, in progress or reopened">
          Open bugs <b>{d.open_bugs}</b>
          <ArrowRight />
        </a>
      </div>
      <div className="charts">
        <Chart title="Test cases by review" group={d.test_cases} index={2} />
        <Chart title="Current results" group={d.results} index={3} />
        <Chart title="Bugs by status" group={d.bugs_by_status} index={4} />
        <Chart title="Bugs by severity" group={d.bugs_by_severity} index={4} />
      </div>
    </>
  );
}

function Run({ run }) {
  return (
    <div className="trace-run">
      <a className="relation" href={href(3, run.id)}>
        {code(3, run.id)} <Badge value={run.result} />
      </a>
      <small>v{run.requirement_revision} / {date(run.executed_at)}</small>
      {run.bugs.map((b) => (
        <a key={b.id} href={href(4, b.id)} title={b.title} className="relation">
          {code(4, b.id)} <Badge value={b.status} />
        </a>
      ))}
    </div>
  );
}

function Matrix({ rows }) {
  const [query, search] = useState("");
  const [filter, choose] = useState("");
  const matched = rows.filter((r) => {
    if (
      (filter === "covered" && !r.covered) ||
      (filter === "uncovered" && r.covered) ||
      (filter === "missing" && r.case_id)
    )
      return false;
    const terms = [
      r.requirement,
      code(1, r.requirement_id),
      r.case_title,
      r.review_status,
    ];
    if (r.case_id) terms.push(code(2, r.case_id));
    for (const run of [r.current, ...r.history]) {
      if (!run) continue;
      terms.push(code(3, run.id), run.result, run.title);
      for (const b of run.bugs) terms.push(code(4, b.id), b.title, b.status);
    }
    return terms.join(" ").toLowerCase().includes(query.trim().toLowerCase());
  });
  return (
    <section className="matrix">
      <div className="toolbar">
        <label className="search">
          <Search />
          <input
            aria-label="Search matrix"
            type="search"
            placeholder="Search IDs, titles or results…"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <select
          aria-label="Requirement coverage"
          value={filter}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All requirements</option>
          <option value="covered">Covered</option>
          <option value="uncovered">Not covered</option>
          <option value="missing">No test cases</option>
        </select>
        <span className="ml-auto text-slate-500">{matched.length} rows</span>
      </div>
      {matched.length ? (
        <Table
          headers={[
            "Requirement",
            "Test case",
            "Review",
            "Current run & bugs",
            "History & bugs",
          ]}
          rows={matched.map((r) => ({
            ...r,
            id: r.requirement_id + "-" + r.case_id,
          }))}
          render={(r) => [
            <a className="record" href={href(1, r.requirement_id)}>
              <small>
                {code(1, r.requirement_id)} ·{" "}
                {r.covered ? "Covered" : "Not covered"}
              </small>
              {r.requirement} (v{r.revision})
            </a>,
            r.case_id ? (
              <a className="record" href={href(2, r.case_id)}>
                <small>{code(2, r.case_id)}</small>
                {r.case_title}
                {r.regression_pending && <small>Regression pending</small>}
                {r.stale_count > 0 && <small>{r.stale_count} stale</small>}
              </a>
            ) : (
              "No test cases"
            ),
            r.review_status ? <Badge value={r.review_status} /> : "—",
            r.current ? (
              <Run run={r.current} />
            ) : r.review_status === "APPROVED" ? (
              "Not run"
            ) : (
              "—"
            ),
            r.history.length ? (
              <details>
                <summary>
                  {r.history.length} previous{" "}
                  {r.history.some((x) => !x.matches_content) && "· Outdated"}
                </summary>
                {r.history.map((x) => (
                  <div key={x.id}>
                    <small>
                      {x.stale ? "Stale result" : x.matches_content ? "History" : "Outdated content"}
                    </small>
                    <Run run={x} />
                  </div>
                ))}
              </details>
            ) : (
              "—"
            ),
          ]}
        />
      ) : (
        <Empty
          title={rows.length ? "No matching records" : "No requirements yet"}
          description={
            rows.length
              ? "Try another search or coverage filter."
              : "Add a requirement to start tracing coverage."
          }
        />
      )}
    </section>
  );
}

export default function Reports({ page, project }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [attempt, retry] = useState(0);
  const base = "projects/" + project?.id + "/";
  const dashboard = page === "dashboard";
  useEffect(() => {
    if (!project) return;
    let active = true;
    setError("");
    request(base + page)
      .then((value) => {
        if (active) setData(value);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [base, page, attempt, project]);
  async function download() {
    if (pending) return;
    setPending(true);
    setError("");
    const file = dashboard ? "results.csv" : "traceability.csv";
    try {
      const url = URL.createObjectURL(await request(base + file));
      const a = document.createElement("a");
      a.download = "project-" + project.id + "-" + file;
      a.href = url;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(false);
    }
  }
  if (!project)
    return (
      <Empty
        title="No projects yet"
        description="Create a project to view its reports."
        action="Go to projects"
        onClick={() => (location.hash = "#/projects")}
      />
    );
  if (!data)
    return error ? (
      <ErrorBox message={error} retry={() => retry(attempt + 1)} />
    ) : (
      <Loading />
    );
  return (
    <>
      <div className="heading">
        <div>
          <h1>{dashboard ? "Dashboard" : "Traceability matrix"}</h1>
          <p>
            {dashboard
              ? "Results use the latest matching run per approved case. Bugs include all runs."
              : "Coverage requires an approved case. Expand history to inspect earlier runs and bugs."}
          </p>
        </div>
        <button className="primary" disabled={pending} onClick={download}>
          <Download />
          {pending ? "Downloading…" : dashboard ? "Results CSV" : "Matrix CSV"}
        </button>
      </div>
      {error && <ErrorBox message={error} />}
      {dashboard ? <Dashboard data={data} project={project} /> : <Matrix rows={data} />}
    </>
  );
}
