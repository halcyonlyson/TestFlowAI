import { useEffect, useState } from "react";
import { request } from "./api";
import "./duplicates.css";

const fields = {
  title: "Title", description: "Description", preconditions: "Preconditions",
  test_steps: "Test steps", expected_result: "Expected result",
};
const states = { duplicate: "Marked duplicate", dismiss: "Dismissed", stale: "Review expired" };
const path = id => "test-cases/" + id + "/duplicates";
const percent = value => (value * 100).toFixed(2).replace(/\.00$/, "") + "%";

export async function duplicateWarning(rows) {
  try {
    const scans = await Promise.all(rows.map(row => request(path(row.id) + "?summary=true")));
    const flagged = scans.filter(scan => scan.warning);
    if (!flagged.length) return "";
    return " Possible duplicates for " + flagged.map(s => "#" + s.case_id).join(", ") + ". Review in case details.";
  } catch {
    return " Duplicate check unavailable. Scan again in case details.";
  }
}

function Value({ value }) {
  return Array.isArray(value)
    ? <ol>{value.map((step, i) => <li key={i}>{step}</li>)}</ol>
    : value || <span>None</span>;
}

function Comparison({ scan, match, manage, busy, act, assessment }) {
  const current = match.review?.state;
  return <div className="duplicate-comparison">
    <p><strong>{match.method === "exact" ? "Exact normalized match" : "TF-IDF / cosine"}</strong>
      {" / "}{percent(match.score)} lexical similarity. {match.reason}</p>
    <div className="duplicate-grid">
      <b>Current case #{scan.case_id}</b>
      <a href={"#/test-cases/" + match.case_id}>View case #{match.case_id}</a>
      {Object.entries(fields).map(([key, title]) => {
        const different = JSON.stringify(scan.content[key]) !== JSON.stringify(match.content[key]);
        return <div key={key} className={different ? "different" : ""}>
          {[scan.content, match.content].map((content, i) =>
            <div key={i}><small>{title}{different && " (differs)"}</small><Value value={content[key]} /></div>)}
        </div>;
      })}
    </div>
    {current && <p role="status">{states[current]}{current === "stale" && " after a case change. Review again."}</p>}
    {assessment && <p><strong>OpenAI assessment</strong> / {assessment.verdict.replaceAll("_", " ")}
      {" / "}{assessment.reason.replaceAll("_", " ")}. Advisory only.</p>}
    {manage ? <div className="actions">
      <button className="primary" disabled={busy || current === "duplicate"} onClick={() => act("duplicate")}>Mark as Duplicate</button>
      <button disabled={busy || current === "dismiss"} onClick={() => act("dismiss")}>Dismiss</button>
      {scan.semantic_available && <button disabled={busy} onClick={() => act("semantic")}>Assess with OpenAI</button>}
    </div> : <p>Only an admin or assigned QA lead can review these suggestions.</p>}
  </div>;
}

export default function Duplicates({ id, manage }) {
  const [threshold, setThreshold] = useState("75");
  const [scan, setScan] = useState(null);
  const [index, select] = useState(0);
  const [busy, setBusy] = useState(true);
  const [error, fail] = useState("");
  const [assessment, assess] = useState(null);
  const match = scan?.matches[index];

  useEffect(() => {
    let active = true;
    request(path(id)).then(result => { if (active) setScan(result); })
      .catch(e => { if (active) fail(e.message); })
      .finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [id]);

  async function act(action) {
    if (action === "semantic" && !window.confirm(
      "Send the five displayed fields of both cases to OpenAI? Confirm the data is public, approved for sharing and free of credentials. This may incur charges."
    )) return;
    fail("");
    setBusy(true);
    try {
      if (action === "scan") {
        setScan(null);
        assess(null);
        select(0);
        setScan(await request(path(id) + "?threshold=" + Number(threshold) / 100));
      } else {
        const base = path(id) + "/" + match.case_id;
        const revision = match.revision;
        if (action === "semantic") {
          assess(null);
          const data = await request(base + "/semantic", "POST", {revision, share_public_data: true});
          assess(data.assessment);
        } else {
          const review = await request(base + "/review", "POST", {
            revision, decision: action, previous_id: match.review?.id ?? null,
          });
          setScan({...scan, matches: scan.matches.map(m => m === match ? {...m, review} : m)});
        }
      }
    } catch (e) {
      if ([403, 404, 409].includes(e.status)) { setScan(null); assess(null); }
      fail(e.message);
    } finally { setBusy(false); }
  }

  return <section className="duplicates">
    <h2>Duplicate detection</h2>
    <div className="duplicate-body">
      <form className="actions" onSubmit={e => {e.preventDefault(); act("scan");}}>
        <label>Similarity threshold (%)
          <input type="number" min="0" max="100" step="0.01" required disabled={busy}
            value={threshold} onChange={e => setThreshold(e.target.value)} />
        </label>
        <button disabled={busy}>Scan</button>
      </form>
      <p>Lexical comparison only. Similar wording can hide different goals.
        {" "}Up to 100 recent cases in this project, 512 tokens per field for cosine, top 10 shown.</p>
      {busy && <p role="status">Working...</p>}
      {error && <p role="alert">{error}</p>}
      {scan && <>
        <p>{scan.total_matches} matches at {percent(scan.threshold)} or higher / {scan.scanned} compared.
          {scan.truncated && " Older cases were not scanned."}
          {!scan.semantic_available && " Offline mode. No semantic AI assessment."}</p>
        <div className="duplicate-list">
          {scan.matches.map((m, i) => <button key={m.case_id} disabled={busy}
            aria-pressed={i === index} onClick={() => {select(i); assess(null); fail("");}}>
            <strong>{percent(m.score)}</strong> #{m.case_id} {m.content.title}
            {m.review && " / " + states[m.review.state]}
          </button>)}
        </div>
        {match && <Comparison {...{scan, match, manage, busy, act, assessment}} />}
      </>}
    </div>
  </section>;
}
