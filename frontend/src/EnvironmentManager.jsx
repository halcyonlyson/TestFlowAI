import { useEffect, useState } from "react";
import { request } from "./api";
import { ErrorBox, Loading, Badge } from "./ui";

export default function EnvironmentManager({ project, manage }) {
  const [rows, setRows] = useState(null); const [error, setError] = useState("");
  const [name, setName] = useState(""); const [kind, setKind] = useState("TEST"); const [url, setUrl] = useState(""); const [version, setVersion] = useState("");
  async function load() { try { setRows(await request(`environments?project_id=${project.id}`)); } catch (e) { setError(e.message); } }
  useEffect(() => { load(); }, [project.id]);
  async function create() { try { setError(""); await request("environments", "POST", { project_id: project.id, name, kind, base_url: url, version }); setName(""); setUrl(""); setVersion(""); await load(); } catch (e) { setError(e.message); } }
  async function health(id) { try { setError(""); const result = await request(`environments/${id}/health`, "POST"); setError(result.ok ? "Health check passed" : `Health check failed: ${result.error || "status mismatch"}`); } catch (e) { setError(e.message); } }
  if (!rows) return <Loading />;
  return <section><div className="heading"><div><h1>Environments</h1><p>Manage project targets without storing credentials.</p></div></div>{error && <ErrorBox message={error} />}{manage && <div className="card actions"><input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} /><select value={kind} onChange={(e) => setKind(e.target.value)}>{["DEV", "TEST", "STAGING", "PROD"].map((x) => <option key={x}>{x}</option>)}</select><input placeholder="https://example.org" value={url} onChange={(e) => setUrl(e.target.value)} /><input placeholder="Version" value={version} onChange={(e) => setVersion(e.target.value)} /><button className="primary" disabled={!name || !url || !version} onClick={create}>Create</button></div>}{rows.map((row) => <article className="card" key={row.id}><div className="heading"><div><h2>{row.name}</h2><p>{row.base_url} · {row.version}</p></div><Badge value={row.active ? row.kind : "INACTIVE"} /></div><p>{row.description || "No description"}</p><button onClick={() => health(row.id)} disabled={!row.active}>Health check</button></article>)}</section>;
}
