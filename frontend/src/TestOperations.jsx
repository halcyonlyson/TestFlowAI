import { useEffect, useState } from "react";
import { request } from "./api";
import { ErrorBox, Loading, Badge, code } from "./ui";

export default function TestOperations({ project, cases, mode, manage }) {
  const [rows, setRows] = useState(null); const [error, setError] = useState("");
  const [suites, setSuites] = useState([]);
  const [members, setMembers] = useState([]);
  const [environments, setEnvironments] = useState([]);
  const [selectedCases, setSelectedCases] = useState([]);
  const [selectedEnvironment, setSelectedEnvironment] = useState("");
  const [name, setName] = useState(""); const [selected, setSelected] = useState("");
  async function load() { try { setError(""); const path = mode === "runs" && !manage ? "test-runs/assigned" : `${mode === "suites" ? "test-suites" : "test-runs"}?project_id=${project.id}`; setRows(await request(path)); } catch (e) { setError(e.message); } }
  useEffect(() => { load(); if (mode === "runs") { request(`test-suites?project_id=${project.id}`).then(setSuites).catch(() => {}); request(`environments?project_id=${project.id}`).then(setEnvironments).catch(() => {}); if (manage) request(`projects/${project.id}/members`).then(setMembers).catch(() => {}); } }, [project.id, mode]);
  async function create() {
    try { setError(""); const body = mode === "suites" ? { project_id: project.id, name } : { project_id: project.id, name, suite_id: Number(selected) || null, environment_id: Number(selectedEnvironment) || null, test_case_ids: selected ? [] : selectedCases.map(Number) };
      await request(mode === "suites" ? "test-suites" : "test-runs", "POST", body); setName(""); await load();
    } catch (e) { setError(e.message); }
  }
  async function addCase(suite) { try { await request(`test-suites/${suite.id}/cases`, "POST", { test_case_id: Number(selected) }); await load(); } catch (e) { setError(e.message); } }
  async function status(run, value) { try { await request(`test-runs/${run.id}/status`, "PATCH", { status: value }); await load(); } catch (e) { setError(e.message); } }
  async function result(run, item, value) { try { await request(`test-runs/${run.id}/cases/${item.id}`, "PATCH", { result: value, actual_result: value === "PASS" ? "Observed expected result" : "Observed issue" }); await load(); } catch (e) { setError(e.message); } }
  async function assign(run, item, userId) { try { await request(`test-runs/${run.id}/cases/${item.id}/assignment`, "PATCH", { user_id: userId ? Number(userId) : null }); await load(); } catch (e) { setError(e.message); } }
  if (!rows) return <Loading />;
  return <section><div className="heading"><div><h1>{mode === "suites" ? "Test Suites" : "Test Runs"}</h1><p>{mode === "suites" ? "Group approved test cases by project." : "Run a snapshot of a suite and track each result."}</p></div>
    <div className="actions"><input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} />{mode === "runs" && <><select value={selected} onChange={(e) => { setSelected(e.target.value); if (e.target.value) setSelectedCases([]); }}><option value="">Select suite (optional)</option>{suites.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select><select value={selectedCases} multiple disabled={!!selected} onChange={(e) => setSelectedCases([...e.target.selectedOptions].map((x) => x.value))}>{cases.filter((c) => c.review_status === "APPROVED").map((c) => <option key={c.id} value={c.id}>{code(2, c.id)} · {c.title}</option>)}</select><select value={selectedEnvironment || ""} onChange={(e) => setSelectedEnvironment(e.target.value)}><option value="">No environment</option>{environments.filter((x) => x.active).map((x) => <option key={x.id} value={x.id}>{x.name} · {x.version}</option>)}</select></>}<button className="primary" disabled={!name || (mode === "runs" && !selected && !selectedCases.length)} onClick={create}>Create</button></div></div>
    {error && <ErrorBox message={error} />}
    {!rows.length ? <p className="p-5">No {mode === "suites" ? "test suites" : "test runs"} yet.</p> : <div className="stack">{rows.map((row) => <article className="card" key={row.id}><div className="heading"><div><h2>{row.name}</h2><small>{code(mode === "suites" ? 2 : 3, row.id)}</small></div>{mode === "runs" && <Badge value={row.status} />}</div>
      {mode === "suites" ? <><p>{row.case_ids.length} cases</p>{manage && <><select value={selected} onChange={(e) => setSelected(e.target.value)}><option value="">Add approved case</option>{cases.filter((c) => c.review_status === "APPROVED" && !row.case_ids.includes(c.id)).map((c) => <option key={c.id} value={c.id}>{code(2, c.id)} · {c.title}</option>)}</select><button disabled={!selected} onClick={() => addCase(row)}>Add case</button></>}</> : <><p>{row.environment_snapshot ? `Environment: ${row.environment_snapshot.name} · ${row.environment_snapshot.version}` : "No environment selected"}</p>{row.status === "PLANNED" && <button onClick={() => status(row, "RUNNING")}>Start run</button>} {row.cases.map((item) => <div className="child" key={item.id}><span>{code(2, item.test_case_id)}</span><Badge value={item.result} />{item.assigned_to && <small>Assigned to {item.assigned_to}</small>}{manage && item.result === "NOT_RUN" && <select value={item.assigned_to_id || ""} onChange={(e) => assign(row, item, e.target.value)}><option value="">Unassigned</option>{members.filter((m) => m.role === "TESTER").map((m) => <option key={m.user_id} value={m.user_id}>{m.username}</option>)}</select>}{item.result === "NOT_RUN" && row.status === "RUNNING" && <><button onClick={() => result(row, item, "PASS")}>PASS</button><button onClick={() => result(row, item, "FAIL")}>FAIL</button><button onClick={() => result(row, item, "BLOCKED")}>BLOCKED</button></>}</div>)}</>}</article>)}</div>}
  </section>;
}
