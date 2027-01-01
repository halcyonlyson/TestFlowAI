import { useEffect, useState } from "react";
import { request } from "./api";
import { ErrorBox, Loading, date } from "./ui";

export default function BugCollaboration({ bug, manage, project }) {
  const [comments, setComments] = useState(null); const [members, setMembers] = useState([]);
  const [content, setContent] = useState(""); const [assigned, setAssigned] = useState(bug.assigned_to_id || "");
  const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  async function load() { try { setComments(await request(`bugs/${bug.id}/comments`)); } catch (e) { setError(e.message); } }
  useEffect(() => { load(); if (manage) request(`projects/${project.id}/members`).then(setMembers).catch((e) => setError(e.message)); }, [bug.id, project.id]);
  async function comment(event) { event.preventDefault(); setBusy(true); setError(""); try { await request(`bugs/${bug.id}/comments`, "POST", { content }); setContent(""); await load(); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  async function assign(value) { setBusy(true); setError(""); try { await request(`bugs/${bug.id}/assignment`, "PATCH", { user_id: value ? Number(value) : null }); setAssigned(value); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  return <>
    <section><div className="heading"><div><h2>Bug assignment</h2><p>{bug.assigned_to ? `Assigned to ${bug.assigned_to}` : "Unassigned"}{bug.assigned_at ? ` · ${date(bug.assigned_at)}` : ""}</p></div>{manage && <select value={assigned} disabled={busy} onChange={(e) => assign(e.target.value)}><option value="">Unassigned</option>{members.filter((m) => m.role === "TESTER").map((m) => <option key={m.user_id} value={m.user_id}>{m.username}</option>)}</select>}</div></section>
    <section><div className="heading"><div><h2>Comments</h2><p>Project members can add comments. They are shown oldest first.</p></div></div>{error && <ErrorBox message={error} />}{comments === null ? <Loading /> : comments.map((item) => <article className="card" key={item.id}><strong>{item.author_username}</strong><small> · {date(item.created_at)}</small><p>{item.content}</p></article>)}<form onSubmit={comment} className="stack"><textarea required maxLength={2000} minLength={1} value={content} onChange={(e) => setContent(e.target.value)} placeholder="Add a comment" rows={3} /><button className="primary" disabled={busy || !content.trim()}>{busy ? "Sending…" : "Add comment"}</button></form></section>
  </>;
}
