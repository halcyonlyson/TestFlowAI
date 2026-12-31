import { useEffect, useState } from "react";
import { request } from "./api";
import { date } from "./ui";
import "./regression.css";

function useList(path) {
  const [rows, setRows] = useState(null);
  const [error, fail] = useState("");
  const [version, retry] = useState(0);
  useEffect(() => {
    let active = true;
    fail("");
    setRows(null);
    request(path).then(data => active && setRows(data)).catch(e => active && fail(e.message));
    return () => { active = false; };
  }, [path, version]);
  const reload = () => retry(v => v + 1);
  return { rows, reload, status: error
    ? <p role="alert">{error} <button onClick={reload}>Reload</button></p>
    : !rows && <p>Loading...</p> };
}

export function RevisionHistory({ id }) {
  const { rows, status } = useList("requirements/" + id + "/revisions");
  const [index, pick] = useState(0);
  const revision = rows?.[index];
  return <section className="regression">
    <h2>Requirement revision history</h2>
    <div className="reg-body">
      {status}
      {revision && <>
        <label>Revision <select value={index} onChange={e => pick(Number(e.target.value))}>
          {rows.map((r, i) => <option key={r.number} value={i}>
            v{r.number} / {r.timestamp ? date(r.timestamp) : "Imported baseline"}
          </option>)}
        </select></label>
        <p>{revision.actor_id ? "Actor #" + revision.actor_id : "Original actor unavailable"}
          {" / "}{revision.proposals} proposals</p>
        <div className="reg-compare">
          {["before", "after"].map(side => <div key={side}>
            <small>{side === "before" ? "Before" : "After"}</small>
            <strong>{revision[side]?.title || "No prior version"}</strong>
            <p>{revision[side]?.description}</p>
          </div>)}
        </div>
      </>}
    </div>
  </section>;
}

const filters = {
  risk: ["HIGH", "MEDIUM", "LOW"],
  review_status: ["PENDING", "CONFIRMED", "EXCLUDED"],
  regression_status: ["NEEDS_REVIEW", "RETEST", "COMPLETED", "EXCLUDED"],
};
const label = text => text.replaceAll("_", " ").toLowerCase();

export function RegressionPlan({ project, requirement, caseId, manage }) {
  const { rows, reload, status } = useList("projects/" + project + "/regression-plan");
  const [filter, setFilter] = useState({});
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  const [answers, setAnswers] = useState({});
  const scoped = rows?.filter(r => (!requirement || r.requirement_id === requirement)
    && (!caseId || r.case_id === caseId));
  const items = scoped?.filter(r => Object.entries(filter).every(([k,v]) => !v || r[k] === v));

  async function act(row, action) {
    const ai = action === "semantic";
    if (ai && !window.confirm("Share this requirement's before and after text and the case with OpenAI? Confirm all data is public and authorized. Charges may apply.")) return;
    const url = "requirements/" + row.requirement_id + "/regression/" + row.case_id;
    wait(true);
    fail("");
    try {
      const result = await request(url + (ai ? "/semantic" : "/review"), "POST", {
        proposal_id: row.id, ...(ai ? {share_public_data:true} : {decision:action}),
      });
      if (ai) setAnswers({...answers, [row.id]: result.assessment});
      else { setAnswers({}); reload(); }
    } catch (e) {
      fail(e.message);
      if ([403,404,409].includes(e.status)) { setAnswers({}); reload(); }
    } finally { wait(false); }
  }

  return <section className="regression">
    <h2>Regression plan</h2>
    <div className="reg-body">
      {status}
      {error && <p role="alert">{error}</p>}
      {rows && !scoped.length && <p>No impacted cases for this selection.</p>}
      {!!scoped?.length && <>
        <p>Direct links and potential lexical matches. Risk ranks review priority, not probability.
          Confirmation does not start a test. Excluding a case does not restore stale results.</p>
        <div className="actions">
          {Object.entries(filters).map(([key, choices]) => <label key={key}>
            {key === "risk" ? "Risk level" : label(key)}
            <select value={filter[key] || ""} onChange={e => setFilter({...filter, [key]:e.target.value})}>
              <option value="">All</option>
              {choices.map(v => <option key={v} value={v}>{label(v)}</option>)}
            </select>
          </label>)}
        </div>
        <p>{items.length} of {scoped.length} proposals</p>
        {items.map(row => <article key={row.id} className="reg-item">
          <div className="actions">
            <b data-risk={row.risk}>{row.risk}</b>
            <a href={"#/test-cases/" + row.case_id}>#{row.case_id} {row.case_title}</a>
            <a href={"#/requirements/" + row.requirement_id}>Requirement #{row.requirement_id} / v{row.revision}</a>
            {row.execution_id && <a href={"#/executions/" + row.execution_id}>Execution #{row.execution_id}</a>}
          </div>
          <p>{row.kind} / {row.reason}</p>
          <p>Case {label(row.case_status)} / Plan {label(row.review_status)} / <strong>{label(row.regression_status)}</strong></p>
          {answers[row.id] && <p>OpenAI advisory / {label(answers[row.id].impact)} / {label(answers[row.id].reason)}</p>}
          {manage && row.review_status === "PENDING" && <div className="actions">
            <button disabled={busy} className="primary" onClick={() => act(row, "CONFIRMED")}>Confirm</button>
            <button disabled={busy} onClick={() => act(row, "EXCLUDED")}>Exclude</button>
            {row.semantic_available && <button disabled={busy} onClick={() => act(row, "semantic")}>Assess with OpenAI</button>}
          </div>}
        </article>)}
      </>}
      {busy && <p role="status">Processing...</p>}
    </div>
  </section>;
}
