import { RevisionHistory, RegressionPlan } from "./Regression";
import Duplicates, { duplicateWarning } from "./Duplicates";
import { ApiEditor, ApiOutcome, TargetEditor } from "./ApiTests";
import { useState, useEffect, useRef } from "react";
import {
  Layers,
  FolderKanban,
  FileText,
  ListChecks,
  PlayCircle,
  Bug,
  PanelLeft,
  ChevronRight,
  Plus,
  Sparkles,
  Search,
  RefreshCw,
  Pencil,
  Trash2,
  ArrowLeft,
  Check,
  FolderOpen,
  ChevronDown,
} from "lucide-react";
import { paths, loadWorkspace, scope, request } from "./api";
import {
  names,
  code,
  date,
  label,
  Badge,
  Table,
  Empty,
  Loading,
  ErrorBox,
  priority,
  severity,
  transitions,
} from "./ui";
import Editor from "./Editor";
import Evidence from "./Evidence";
import TestOperations from "./TestOperations";
import BugCollaboration from "./BugCollaboration";
import EnvironmentManager from "./EnvironmentManager";

import Reports from "./Reports";
import {
  LayoutDashboard,
  Network,
  Users,
  UserRoundPlus,
  History,
} from "lucide-react";
import { AccountMenu, useAuth } from "./Auth";
import { ProjectMembers, AuditLog } from "./WorkspaceAccess";
import Accounts from "./Accounts";

const pages = ["Projects", "Requirements", "Test Cases", "Executions", "Bugs"];
const reports = {
  dashboard: ["Dashboard", LayoutDashboard],
  traceability: ["Traceability", Network],
  accounts: ["Accounts", Users],
  members: ["Project Members", UserRoundPlus],
  audit: ["Audit Log", History],
  suites: ["Test Suites", ListChecks],
  runs: ["Test Runs", PlayCircle],
  environments: ["Environments", FolderKanban],
};
const icons = [FolderKanban, FileText, ListChecks, PlayCircle, Bug];
const parents = [
  "",
  "project_id",
  "requirement_id",
  "test_case_id",
  "execution_id",
];
const descriptions = [
  "Manage your testing projects and choose a workspace.",
  "Define the behavior your test cases should cover.",
  "Design, generate and review test cases.",
  "Record manual results and inspect previous runs.",
  "Track defects reported from failed executions.",
];
const headers = [
  ["Project", "Description", "Actions"],
  ["Requirement", "Description", "Actions"],
  ["Test case", "Requirement", "Priority", "Source", "Review", "Actions"],
  ["Execution", "Test case", "Result", "Executed", "Actions"],
  ["Bug", "Execution", "Severity", "Priority", "Status", "Actions"],
];
const filters = [
  {},
  {},
  {
    review_status: ["DRAFT", "APPROVED", "REJECTED"],
    priority,
    source: ["AI", "MANUAL"],
  },
  { result: ["PASS", "FAIL", "BLOCKED"] },
  { status: Object.keys(transitions), severity },
];
const href = (i, id) => "#/" + paths[i] + (id ? "/" + id : "");
const go = (i, id) => {
  window.location.hash = href(i, id);
};
const title = (r) => r.name || r.title || r.snapshot?.title;
const badgeKeys = [
  "review_status",
  "source",
  "priority",
  "status",
  "severity",
  "result",
];
function Fields({ row }) {
  return (
    <dl>
      {Object.entries(row).map(([key, value]) => {
        if (key === "id" || key === "snapshot" || key === "api_result" || key.endsWith("_id"))
          return null;
        return (
          <div key={key}>
            <dt>{label(key)}</dt>
            <dd>
              {badgeKeys.includes(key) ? (
                <Badge value={value} />
              ) : Array.isArray(value) ? (
                <ol>
                  {value.map((step, n) => (
                    <li key={n}>{step}</li>
                  ))}
                </ol>
              ) : key.endsWith("_at") ? (
                date(value)
              ) : (
                value || "—"
              )}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

export default function App() {
  const { user } = useAuth();
  const admin = user.role === "ADMIN";
  const manage = admin || user.role === "QA_LEAD";
  const allowed = (slug) =>
    slug === "accounts" || slug === "members"
      ? admin
      : slug === "audit"
        ? manage
        : true;
  const [hash, setHash] = useState(location.hash);
  const [, path, key] = hash.split("/");
  const report = Object.hasOwn(reports, path) ? reports[path] : null;
  const i = Math.max(0, paths.indexOf(path));
  const [selected, select] = useState(Number(localStorage.getItem("project")));
  const [data, setData] = useState([[], [], [], [], []]);
  const projectIds = useRef("");
  const refreshId = useRef(0);
  const [loading, setLoading] = useState(true);
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [dialog, show] = useState(null);
  const [error, setError] = useState("");
  const [menu, setMenu] = useState(false);
  const [query, search] = useState("");
  const [filter, setFilter] = useState({});
  const [notice, notify] = useState("");
  function reset() {
    search("");
    setFilter({});
    setMenu(false);
  }
  function choose(id) {
    select(id);
    localStorage.setItem("project", id);
    reset();
  }
  async function refresh() {
    const id = ++refreshId.current;
    setLoading(true);
    setFailure("");
    try {
      const next = await loadWorkspace();
      if (id !== refreshId.current) return;
      projectIds.current = next[0].map((p) => p.id).join();
      setData(next);
    } catch (e) {
      if (id !== refreshId.current) return;
      projectIds.current = "";
      setData([[], [], [], [], []]);
      setFailure(e.message);
    } finally {
      if (id === refreshId.current) setLoading(false);
    }
  }
  useEffect(() => {
    refresh();
    function changed() {
      setHash(location.hash);
      reset();
      if (!admin && !lock.current) refresh();
      window.scrollTo(0, 0);
    }
    async function checkMemberships() {
      if (admin || lock.current) return;
      try {
        const projects = await request("projects");
        if (projectIds.current === projects.map((p) => p.id).join()) return;
      } catch {
        // Reload through the normal error and session handling path.
      }
      show(null);
      refresh();
    }
    window.addEventListener("hashchange", changed);
    window.addEventListener("focus", checkMemberships);
    return () => {
      window.removeEventListener("hashchange", changed);
      window.removeEventListener("focus", checkMemberships);
    };
  }, []);
  useEffect(() => {
    if (notice) {
      const t = setTimeout(() => notify(""), 3200);
      return () => clearTimeout(t);
    }
  }, [notice]);
  const project =
    data[0].find((p) => p.id === (!i && key ? Number(key) : selected)) ||
    data[0][0];
  const lists = scope(data, project?.id);
  const rows = lists[i];
  const row = rows.find((x) => x.id === Number(key));
  function open(type, action = "new", row, parent) {
    setError("");
    show({ type, action, row, parent });
  }
  async function save(path, method, body) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await request(path, method, body);
      const { type, action } = dialog;
      show(null);
      reset();
      if (type === 0 && result) choose(result.id);
      const warning = action === "generate"
        ? await duplicateWarning(result)
        : type === 2 && ["new", "edit"].includes(action)
          ? await duplicateWarning([result]) : "";
      if (action === "generate") {
        go(2);
        notify(result.length + " draft test cases generated" + warning);
      } else {
        go(type, result?.id);
        notify(names[type] + (result ? " saved" : " deleted") + warning);
      }
      await refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function link(type, id) {
    const target = lists[type].find((item) => item.id === id);
    return (
      <a
        className="relation"
        href={href(type, id)}
        title={target && title(target)}
      >
        {code(type, id)}
      </a>
    );
  }
  function tools(r, detail = false) {
    const approved = r.review_status === "APPROVED";
    return (
      <div className="actions">
        {i === 0 && (
          <button
            onClick={() => {
              choose(r.id);
              go(1);
            }}
          >
            <FolderOpen />
            Open
          </button>
        )}
        {i === 1 && (
          <button onClick={() => open(2, "generate", undefined, r)}>
            <Sparkles />
            Generate
          </button>
        )}
        {i === 2 && approved && (
          <button
            className="primary"
            onClick={() => open(3, "new", undefined, r)}
          >
            Execute
          </button>
        )}
        {manage && detail && i === 2 && r.review_status === "DRAFT" && (
          <>
            <button className="primary" onClick={() => open(i, "approve", r)}>
              <Check />
              Approve
            </button>
            <button onClick={() => open(i, "reject", r)}>Reject</button>
          </>
        )}
        {manage && !detail && i === 2 && r.review_status === "DRAFT" && (
          <button onClick={() => go(i, r.id)}>Review</button>
        )}
        {i === 3 && r.result === "FAIL" && (
          <button onClick={() => open(4, "new", undefined, r)}>
            <Bug />
            Report bug
          </button>
        )}
        {i === 3 && !detail && (
          <button onClick={() => go(3, r.id)}>Snapshot</button>
        )}
        {i === 4 && (
          <button onClick={() => open(4, "status", r)}>Update status</button>
        )}
        {i !== 3 && (manage || i === 2 || i === 4) && (
          <>
            <button
              aria-label="Edit"
              title="Edit"
              onClick={() => open(i, "edit", r)}
            >
              <Pencil />
              {detail && "Edit"}
            </button>
            {manage && (i !== 0 || admin) && (
              <button
                aria-label="Delete"
                title="Delete"
                onClick={() => open(i, "delete", r)}
              >
                <Trash2 />
              </button>
            )}
          </>
        )}
      </div>
    );
  }
  function cells(r) {
    const first = (
      <a
        className="record"
        href={href(i, r.id)}
        onClick={() => {
          if (!i) choose(r.id);
        }}
      >
        <small>{code(i, r.id)}</small>
        {title(r)}
      </a>
    );
    const parent = i > 0 && link(i - 1, r[parents[i]]);
    let middle = [<span className="summary">{r.description || "—"}</span>];
    if (i === 2)
      middle = [
        parent,
        <Badge value={r.priority} />,
        <Badge value={r.source} />,
        <Badge value={r.review_status} />,
      ];
    if (i === 3)
      middle = [parent, <Badge value={r.result} />, date(r.executed_at)];
    if (i === 4)
      middle = [
        parent,
        <Badge value={r.severity} />,
        <Badge value={r.priority} />,
        <Badge value={r.status} />,
      ];
    return [first, ...middle, tools(r)];
  }
  const canAdd = [
    admin,
    manage && !!project,
    !!lists[1].length,
    lists[2].some((x) => x.review_status === "APPROVED"),
    lists[3].some((x) => x.result === "FAIL"),
  ][i];
  const addTitle =
    i === 3 ? "Record execution" : "New " + names[i].toLowerCase();
  const filtered = rows.filter(
    (r) =>
      [code(i, r.id), title(r), r.description, r.test_type]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()) &&
      Object.entries(filter).every(([k, v]) => !v || r[k] === v),
  );
  function list() {
    const missing = [
      "",
      manage
        ? "Create a project first."
        : "Ask your QA lead to add a requirement.",
      "Add a requirement before creating test cases.",
      "Approve a test case before recording an execution.",
      "Only failed executions can be linked to a bug.",
    ];
    return (
      <>
        <div className="heading">
          <div>
            <h1>{pages[i]}</h1>
            <p>{descriptions[i]}</p>
          </div>
          <div className="actions">
            {i === 2 && canAdd && (
              <button onClick={() => open(2, "generate")}>
                <Sparkles />
                Generate with AI
              </button>
            )}
            {canAdd && (
              <button className="primary" onClick={() => open(i)}>
                <Plus />
                {addTitle}
              </button>
            )}
          </div>
        </div>
        <section>
          <div className="toolbar">
            <label className="search">
              <Search />
              <input
                type="search"
                aria-label="Search"
                placeholder={"Search " + pages[i].toLowerCase() + "…"}
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            {Object.entries(filters[i]).map(([k, options]) => (
              <select
                aria-label={label(k)}
                key={k}
                value={filter[k] || ""}
                onChange={(e) => setFilter({ ...filter, [k]: e.target.value })}
              >
                <option value="">{label(k)} · All</option>
                {options.map((v) => (
                  <option key={v} value={v}>
                    {label(v)}
                  </option>
                ))}
              </select>
            ))}
            <span className="ml-auto text-slate-500">
              {filtered.length}{" "}
              {filtered.length === 1
                ? names[i].toLowerCase()
                : pages[i].toLowerCase()}
            </span>
          </div>
          {filtered.length ? (
            <Table headers={headers[i]} rows={filtered} render={cells} />
          ) : rows.length ? (
            <Empty
              title="No matching records"
              description="Try another search or filter."
              action="Clear filters"
              onClick={reset}
            />
          ) : (
            <Empty
              title={"No " + pages[i].toLowerCase() + " yet"}
              description={
                canAdd
                  ? [
                      "Create your first project to start organizing requirements and tests.",
                      "Add the first requirement for this project.",
                      "Create a test case manually or generate drafts with AI.",
                      "Record the first manual test result.",
                      "Report a defect from a failed execution.",
                    ][i]
                  : missing[i]
              }
              action={
                canAdd
                  ? i === 3
                    ? addTitle
                    : "Create " + names[i].toLowerCase()
                  : "Go to " + pages[i - 1].toLowerCase()
              }
              onClick={() => (canAdd ? open(i) : go(i - 1))}
            />
          )}
        </section>
      </>
    );
  }
  function detail(r) {
    if (!r)
      return (
        <Empty
          title="Record unavailable"
          description="Check the selected project or return to the list."
          action={"Back to " + pages[i]}
          onClick={() => go(i)}
        />
      );
    const children = lists[i + 1]?.filter((x) => x[parents[i + 1]] === r.id);
    return (
      <>
        <a className="back" href={href(i)}>
          <ArrowLeft />
          {pages[i]}
        </a>
        <div className="heading">
          <div>
            <small>{code(i, r.id)}</small>
            <h1>{title(r)}</h1>
          </div>
          {tools(r, true)}
        </div>
        <section>
          <h2>{names[i]} details</h2>
          {i > 0 && (
            <div className="parent">
              {names[i - 1]} {link(i - 1, r[parents[i]])}
            </div>
          )}
          <Fields row={r} />
        </section>
        {i === 1 && <RevisionHistory key={"history-" + r.id} id={r.id} />}
        {i <= 2 && <RegressionPlan key={i + "-" + r.id} project={i === 0 ? r.id : project.id}
          requirement={i === 1 ? r.id : null} caseId={i === 2 ? r.id : null} manage={manage} />}
        {i === 0 && admin && <TargetEditor key={r.id} id={r.id} />}
        {i === 2 && <Duplicates key={"duplicates-" + r.id} id={r.id} manage={manage} />}
        {i === 2 && <ApiEditor key={r.id} row={r} refresh={refresh} />}
        {r.api_result && <ApiOutcome result={r.api_result} />}
        {i === 4 && <Evidence key={`evidence-${r.id}`} bug={r} canDelete={manage} />}
        {i === 4 && <BugCollaboration key={`collaboration-${r.id}`} bug={r} manage={manage} project={project} />}
        {r.snapshot && (
          <section>
            <h2>Test case snapshot</h2>
            <Fields row={r.snapshot} />
          </section>
        )}
        {children && (
          <section>
            <h2>{i === 2 ? "Execution history" : pages[i + 1]}</h2>
            {!children.length && (
              <p className="p-5">No linked {pages[i + 1].toLowerCase()} yet.</p>
            )}
            {children.map((x) => (
              <a
                key={x.id}
                className="child"
                href={href(i + 1, x.id)}
                onClick={() => {
                  if (!i) choose(r.id);
                }}
              >
                {i === 2 && (x.api_result ? "API · " : "Manual · ")}{code(i + 1, x.id)} · {i === 2 ? date(x.executed_at) : title(x)}{" "}
                {i > 0 && (
                  <Badge value={x.review_status || x.result || x.status} />
                )}
                <ChevronRight />
              </a>
            ))}
          </section>
        )}
      </>
    );
  }
  const Icon = report?.[1] || icons[i];
  return (
    <div className="min-h-screen">
      {menu && (
        <button
          className="shade"
          aria-label="Close menu"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={menu ? "shown" : ""}>
        <div className="brand">
          <span>
            <Layers />
          </span>
          TestFlow <b>AI</b>
        </div>
        <div className="navlabel">Workspace</div>
        <nav>
          {Object.entries(reports)
            .filter(([slug]) => allowed(slug))
            .map(([slug, [name, Glyph]]) => (
              <a
                key={slug}
                href={"#/" + slug}
                aria-current={path === slug ? "page" : undefined}
                onClick={reset}
              >
                <Glyph />
                {name}
              </a>
            ))}
          {pages.map((name, n) => {
            const Glyph = icons[n];
            return (
              <a
                key={name}
                href={href(n)}
                aria-current={!report && i === n ? "page" : undefined}
                onClick={reset}
              >
                <Glyph />
                {name}
              </a>
            );
          })}
        </nav>
        <AccountMenu />
      </aside>
      <div className="workspace">
        <header className="top">
          <button
            className="burger"
            aria-label="Menu"
            onClick={() => setMenu(true)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">
            Workspace
            <ChevronRight />
          </span>
          <Icon />
          {report?.[0] || pages[i]}
          <label className="selector">
            <FolderKanban />
            <select
              aria-label="Active project"
              disabled={!project || loading}
              value={project?.id || ""}
              onChange={(e) => {
                choose(Number(e.target.value));
                if (!report) go(i);
              }}
            >
              {!project && <option value="">No project selected</option>}
              {data[0].map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <ChevronDown />
          </label>
          <button
            title="Refresh"
            aria-label="Refresh"
            disabled={loading}
            onClick={refresh}
          >
            <RefreshCw />
          </button>
        </header>
        <main>
          {loading ? (
            <Loading />
          ) : failure ? (
            <ErrorBox message={failure} retry={refresh} />
          ) : !allowed(path) ? (
            <ErrorBox message="Your role does not allow access to this page." />
          ) : path === "members" ? (
            <ProjectMembers key={project?.id} project={project} />
          ) : path === "audit" ? (
            <AuditLog key={project?.id} project={project} admin={admin} />
          ) : path === "suites" || path === "runs" ? (
            <TestOperations key={path + project?.id} project={project} cases={data[2]} mode={path} manage={manage} />
          ) : path === "environments" ? (
            <EnvironmentManager key={project?.id} project={project} manage={manage} />
          ) : path === "accounts" ? (
            <Accounts />
          ) : report ? (
            <Reports key={path + project?.id} page={path} project={project} />
          ) : key ? (
            detail(row)
          ) : (
            list()
          )}
        </main>
      </div>
      {dialog && (
        <Editor
          {...{ dialog, lists, project: project?.id, save, busy, error }}
          close={() => show(null)}
        />
      )}
      {notice && (
        <div role="status" className="toast">
          <Check />
          {notice}
        </div>
      )}
    </div>
  );
}
