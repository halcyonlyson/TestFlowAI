import { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { request } from "./api";
import { roles } from "./Auth";
import {
  Table,
  Loading,
  ErrorBox,
  Empty,
  Modal,
  code,
  date,
  label,
} from "./ui";

export function ProjectMembers({ project }) {
  const [members, setMembers] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [selected, select] = useState("");
  const [remove, confirm] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const path = "projects/" + project?.id + "/members";
  async function refresh() {
    setError("");
    try {
      const [users, rows] = await Promise.all([
        request("users"),
        request(path),
      ]);
      setAccounts(users);
      setMembers(rows);
    } catch (e) {
      setError(e.message);
    }
  }
  useEffect(() => {
    if (project) refresh();
  }, [path]);
  async function change(e) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      if (remove) await request(path + "/" + remove.user_id, "DELETE");
      else await request(path, "POST", { user_id: Number(selected) });
      confirm(null);
      select("");
      await refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  if (!project)
    return (
      <Empty
        title="No project selected"
        description="Create a project to assign members."
      />
    );
  if (!members)
    return error ? <ErrorBox message={error} retry={refresh} /> : <Loading />;
  const available = accounts.filter(
    (a) =>
      a.role !== "ADMIN" &&
      a.is_active &&
      !members.some((m) => m.user_id === a.id),
  );
  return (
    <>
      <div className="heading">
        <div>
          <h1>Project Members</h1>
          <p>{project.name} · Admins have access to every project.</p>
        </div>
      </div>
      <section>
        <form className="toolbar" onSubmit={change}>
          <select
            aria-label="Account"
            value={selected}
            required
            onChange={(e) => select(e.target.value)}
            disabled={busy}
          >
            <option value="">
              {available.length ? "Select an account" : "No eligible accounts"}
            </option>
            {available.map((a) => (
              <option key={a.id} value={a.id}>
                {a.username} · {roles[a.role]}
              </option>
            ))}
          </select>
          <button disabled={!selected || busy} className="primary">
            <UserPlus />
            Add member
          </button>
          <a className="relation ml-auto" href="#/accounts">
            Manage accounts
          </a>
        </form>
        {!remove && error && <ErrorBox message={error} retry={refresh} />}
        {members.length ? (
          <Table
            headers={["Member", "Global role", "Account", "Joined", "Actions"]}
            rows={members}
            render={(m) => [
              m.username,
              roles[m.role],
              m.is_active ? "Active" : "Disabled",
              date(m.created_at),
              <div className="actions">
                <button disabled={busy} onClick={() => confirm(m)}>
                  Remove
                </button>
              </div>,
            ]}
          />
        ) : (
          <Empty
            title="No members yet"
            description="Assign an active QA Lead or Tester to grant project access."
          />
        )}
      </section>
      {remove && (
        <Modal
          title="Remove membership"
          busy={busy}
          close={() => confirm(null)}
        >
          <form onSubmit={change}>
            <fieldset>
              <p>
                Remove {remove.username} from {project.name}? Previous reviews
                and executions stay in the project.
              </p>
            </fieldset>
            {error && <ErrorBox message={error} />}
            <footer>
              <button
                type="button"
                disabled={busy}
                onClick={() => confirm(null)}
              >
                Cancel
              </button>
              <button disabled={busy} className="danger">
                Remove member
              </button>
            </footer>
          </form>
        </Modal>
      )}
    </>
  );
}

function describe(metadata) {
  return (
    Object.entries(metadata)
      .map(([field, value]) => {
        if (value === true) return label(field);
        if (typeof value === "object")
          return (
            label(field) +
            ": " +
            (value.from ?? "—") +
            " → " +
            (value.to ?? "—")
          );
        return label(field) + ": " + value;
      })
      .join(" · ") || "—"
  );
}

export function AuditLog({ project, admin }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    resource_type: "",
    action: "",
    actor: "",
  });
  const [all, setAll] = useState(admin);
  const path =
    "audit-logs" + (all || !project ? "" : "?project_id=" + project.id);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setRows(null);
    setError("");
    request(path)
      .then((data) => {
        if (active) setRows(data);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [path, retry]);
  if (error)
    return <ErrorBox message={error} retry={() => setRetry(retry + 1)} />;
  if (!rows) return <Loading />;
  const filtered = rows.filter((row) =>
    Object.entries(filters).every(
      ([field, value]) => !value || row[field] === value,
    ),
  );
  return (
    <>
      <div className="heading">
        <div>
          <h1>Audit Log</h1>
          <p>
            {all
              ? "All projects and account activity"
              : project?.name + " · Project activity"}{" "}
            · Read only
          </p>
        </div>
      </div>
      <section>
        <div className="toolbar">
          {admin && project && (
            <select
              aria-label="Audit scope"
              value={all ? "all" : "project"}
              onChange={(e) => {
                setAll(e.target.value === "all");
                setFilters({ resource_type: "", action: "", actor: "" });
              }}
            >
              <option value="all">All activity</option>
              <option value="project">Selected project</option>
            </select>
          )}
          {Object.keys(filters).map((field) => (
            <select
              key={field}
              aria-label={label(field)}
              value={filters[field]}
              onChange={(e) =>
                setFilters({ ...filters, [field]: e.target.value })
              }
            >
              <option value="">{label(field)} · All</option>
              {[...new Set(rows.map((r) => r[field]).filter(Boolean))]
                .sort()
                .map((v) => (
                  <option value={v} key={v}>
                    {field === "actor" ? v : label(v)}
                  </option>
                ))}
            </select>
          ))}
          <span className="ml-auto">{filtered.length} events</span>
        </div>
        {filtered.length ? (
          <Table
            headers={[
              "Time",
              "Actor",
              "Project",
              "Action",
              "Resource",
              "Changes",
            ]}
            rows={filtered}
            render={(r) => [
              date(r.timestamp),
              r.actor || "Bootstrap",
              r.project_id ? code(0, r.project_id) : "—",
              label(r.action),
              label(r.resource_type) + " #" + r.resource_id,
              <div className="min-w-44 max-w-72 whitespace-normal text-left">
                {describe(r.metadata)}
              </div>,
            ]}
          />
        ) : (
          <Empty
            title="No matching activity"
            description="Events are recorded for changes made since the audit log was introduced."
          />
        )}
      </section>
    </>
  );
}
