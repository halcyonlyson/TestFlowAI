import { useEffect, useState } from "react";
import { request } from "./api";
import "./apiTests.css";

const kinds = {
  status: "HTTP status equals",
  response_ms: "Response time at most (ms)",
  valid_json: "Valid JSON",
  field_equals: "JSON field equals",
  contains: "Response contains",
};
const rule = (kind) => ({
  kind, field: "", expected: { status: "200", response_ms: "1000", field_equals: "true" }[kind] ?? "",
});
const pretty = (value) => JSON.stringify(value, null, 2);

function useRemote(path) {
  const [data, setData] = useState(null);
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  useEffect(() => {
    let active = true;
    request(path).then(x => active && setData(x)).catch(e => active && fail(e.message));
    return () => { active = false; };
  }, [path]);
  async function perform(action) {
    wait(true);
    fail("");
    try { await action(); }
    catch (e) { fail(e instanceof SyntaxError ? "Invalid JSON. Check the request and assertion values." : e.message); }
    finally { wait(false); }
  }
  const status = error ? <p role="alert">{error}</p> : !data && <p>Loading configuration...</p>;
  return { data, busy, perform, status };
}

export function TargetEditor({ id }) {
  const path = "projects/" + id + "/api-targets";
  const { data, busy, perform, status } = useRemote(path);
  const [saved, setSaved] = useState(false);
  return <section>
    <h2>Allowed API endpoints</h2>
    <div className="api-panel">
      <p>Only add authorized public HTTPS endpoints. One exact host/path per line. No scheme, query or credentials.</p>
      {data && <form onSubmit={e => {
        e.preventDefault();
        const targets = e.currentTarget.elements.targets.value.split(/\s+/).filter(Boolean);
        perform(async () => { await request(path, "PUT", {targets}); setSaved(true); });
      }}>
        <textarea name="targets" aria-label="Allowed endpoints" placeholder="api.example.org/items"
          rows={3} defaultValue={data.targets.join("\n")} onChange={() => setSaved(false)} />
        <button disabled={busy}>{busy ? "Saving..." : "Save endpoints"}</button>
        {saved && <p role="status">Endpoints saved.</p>}
      </form>}
      {status}
    </div>
  </section>;
}

function initial({ config, targets }) {
  const c = config?.request;
  return {
    method: c?.method ?? "GET", target: c?.target ?? targets[0] ?? "",
    query: pretty(c?.query ?? {}), headers: pretty(c?.headers ?? {}),
    body: c?.body == null ? "" : pretty(c.body),
    assertions: c?.assertions.map(a => ({ ...a,
      expected: a.kind === "contains" ? a.expected : JSON.stringify(a.expected) }))
      ?? [rule("status")],
  };
}

export function ApiEditor({ row, refresh }) {
  const base = "test-cases/" + row.id;
  const { data, perform, busy, status } = useRemote(base + "/api-config");
  const [draft, setDraft] = useState(null);
  const form = data && (draft ?? initial(data));
  const change = (key, value) => setDraft({ ...form, [key]: value });
  const rules = form?.assertions;
  const update = (i, item) => change("assertions", rules.map((a, n) => n === i ? item : a));
  const allowed = data?.targets.includes(form.target);
  const ready = allowed && !draft && data.config && row.review_status === "APPROVED";

  function save() {
    perform(async () => {
      const assertions = rules.map(({ kind, field, expected }) => ({
        kind, field, expected: kind === "valid_json" ? null : kind === "contains" ? expected : JSON.parse(expected)
      }));
      await request(base + "/api-config", "PUT", {
        ...form, assertions, headers: JSON.parse(form.headers), query: JSON.parse(form.query),
        body: form.body.trim() ? JSON.parse(form.body) : null,
      });
      await refresh();
    });
  }
  function run() {
    const write = form.method !== "GET";
    if (write && !window.confirm(form.method + " https://" + form.target +
      " may change target data. Send this approved request once?")) return;
    perform(async () => {
      const result = await request(base + "/api-run", "POST",
        { revision: data.config.revision, confirm_write: write });
      window.location.hash = "#/executions/" + result.id;
      await refresh();
    });
  }

  return <section>
    <h2>API test configuration</h2>
    <div className="api-panel">
      {data && !data.targets.length && <p>No endpoints allowed. An admin can add them in project details.</p>}
      {data && (data.targets.length > 0 || data.config) && <>
        <p>HTTPS only. Use public test data without credentials. Saving changes requires a new review.</p>
        {data.config && <small>Saved revision {data.config.revision.slice(0, 12)}</small>}
        <fieldset disabled={busy}>
          <div className="api-line">
            <label>Method<select value={form.method} onChange={e => change("method", e.target.value)}>
              {["GET","POST","PUT","PATCH","DELETE"].map(m => <option key={m}>{m}</option>)}
            </select></label>
            <label>Endpoint<select value={form.target} onChange={e => change("target", e.target.value)}>
              {!allowed && <option value={form.target}>Endpoint unavailable</option>}
              {data.targets.map(t => <option key={t} value={t}>https://{t}</option>)}
            </select></label>
          </div>
          <div className="api-line">
            {["headers","query"].map(k => <label key={k}>{k === "headers" ? "Headers" : "Query parameters"} (JSON)
              <textarea rows={3} value={form[k]} onChange={e => change(k, e.target.value)} />
            </label>)}
          </div>
          <p>Allowed headers: Accept, Accept-Language, Content-Type (application/json), X-Test-Id.</p>
          {(form.method !== "GET" || form.body) && <label>JSON body
            <textarea rows={4} value={form.body} onChange={e => change("body", e.target.value)} />
          </label>}
          <strong>Assertions</strong>
          {rules.map((a, i) => <div key={i} className="api-line">
            <select aria-label={"Assertion " + (i+1)} value={a.kind}
              onChange={e => update(i, rule(e.target.value))}>
              {Object.entries(kinds).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            {a.kind === "field_equals" && <input aria-label="JSON path" placeholder="items.0.id"
              value={a.field} onChange={e => update(i, {...a, field:e.target.value})} />}
            {a.kind !== "valid_json" && <input aria-label="Expected value" value={a.expected}
              placeholder={a.kind === "field_equals" ? 'JSON value, e.g. "ok"' : "Value"}
              onChange={e => update(i, {...a, expected:e.target.value})} />}
            <button disabled={rules.length === 1} onClick={() => change("assertions", rules.filter((_, n) => n !== i))}>Remove</button>
          </div>)}
          <div className="actions">
            <button disabled={rules.length >= 20} onClick={() => change("assertions", [...rules, rule("valid_json")])}>Add assertion</button>
            <button disabled={!allowed || (!draft && !!data.config)} onClick={save}>Save configuration</button>
            <button className="primary" disabled={!ready} onClick={run}>Run Test</button>
          </div>
          {!ready && <p>Run requires a saved, approved case with an allowed endpoint.</p>}
        </fieldset>
      </>}
      {busy && <p role="status">Processing request...</p>}
      {status}
    </div>
  </section>;
}

export function ApiOutcome({ result }) {
  return <section>
    <h2>API execution</h2>
    <div className="api-panel">
      <strong>{result.method} / HTTP {result.status ?? "unavailable"} / {result.duration_ms} ms</strong>
      <small>Configuration revision {result.revision.slice(0, 12)}</small>
      {result.error && <p role="alert">{result.error}</p>}
      {result.assertions.map((a, i) => <div className="api-line" key={i}>
        <span>{i + 1}. {kinds[a.kind]} {a.expected ?? ""}</span>
        <b className={a.passed ? "text-emerald-700" : "text-rose-700"}>
          {a.passed === null ? "Not evaluated" : a.passed ? "PASS" : "FAIL"}
        </b>
      </div>)}
    </div>
  </section>;
}
