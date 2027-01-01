import { useEffect, useState } from "react";
import { fetchEvidence, request, uploadEvidence } from "./api";
import { ErrorBox, Loading, date } from "./ui";

export default function Evidence({ bug, canDelete, refreshKey = 0 }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [urls, setUrls] = useState({});
  async function load() {
    try { setError(""); setRows(await request(`bugs/${bug.id}/evidence`)); }
    catch (e) { setError(e.message); }
  }
  useEffect(() => { load(); }, [bug.id, refreshKey]);
  useEffect(() => {
    if (!rows) return;
    let alive = true;
    Promise.all(rows.map(async (row) => [row.id, await fetchEvidence(bug.id, row.id)]))
      .then((entries) => { if (alive) setUrls(Object.fromEntries(entries)); })
      .catch((e) => { if (alive) setError(e.message); });
    return () => { alive = false; };
  }, [rows, bug.id]);
  async function choose(event) {
    const file = event.target.files[0]; event.target.value = "";
    if (!file) return;
    setBusy(true); setError("");
    try { await uploadEvidence(bug.id, file); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  async function remove(id) {
    if (!confirm("Delete this evidence?")) return;
    setBusy(true); setError("");
    try { await request(`bugs/${bug.id}/evidence/${id}`, "DELETE"); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  return <section>
    <div className="heading"><div><h2>Bug evidence</h2><p>Images and videos uploaded to this project bug.</p></div>
      <label className="button primary">{busy ? "Uploading…" : "Upload image or video"}
        <input hidden type="file" accept="image/jpeg,image/png,image/gif,image/webp,video/mp4,video/webm" disabled={busy} onChange={choose} />
      </label>
    </div>
    {error && <ErrorBox message={error} />}
    {rows === null ? <Loading /> : !rows.length ? <p className="p-5">No evidence uploaded yet.</p> :
      <div className="evidence-grid">{rows.map((row) => { const href = urls[row.id];
        return <article className="evidence-card" key={row.id}>
          {href && (row.media_type.startsWith("image/") ? <img src={href} alt={row.original_filename} /> : <video controls src={href} />)}
          <div><strong>{row.original_filename}</strong><small>{Math.ceil(row.size_bytes / 1024)} KB · {date(row.uploaded_at)} · {row.uploaded_by}</small></div>
          <div className="actions"><a className="button" href={href} download={row.original_filename}>Download</a>{canDelete && <button onClick={() => remove(row.id)} disabled={busy}>Delete</button>}</div>
        </article>;
      })}</div>}
  </section>;
}
