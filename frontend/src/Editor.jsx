import { useState } from "react";
import {
  Modal,
  ErrorBox,
  priority,
  severity,
  transitions,
  names,
  label,
  code,
} from "./ui";
import { paths } from "./api";
import { useAuth } from "./Auth";

const titles = {
  generate: "Generate test cases",
  status: "Update status",
  approve: "Approve test case",
  reject: "Reject test case",
};
const verbs = {
  generate: "Generate",
  status: "Update status",
  approve: "Approve",
  reject: "Reject",
  delete: "Delete",
};
export default function Editor({
  dialog,
  lists,
  project,
  close,
  save,
  busy,
  error,
}) {
  const { type: i, row: r = {}, action, parent } = dialog;
  const editing = action === "edit";
  const { user } = useAuth();
  const title = titles[action] || label(action) + " " + names[i].toLowerCase();
  const [validation, setValidation] = useState("");
  const [execution, setExecution] = useState(
    r.execution_id || parent?.id || "",
  );
  const failed = lists[3].filter((x) => x.result === "FAIL");
  const source = failed.find((x) => x.id === Number(execution));
  function field(
    key,
    text,
    kind = "text",
    value = r[key],
    required = true,
    max = 2000,
  ) {
    const props = {
      name: key,
      defaultValue: Array.isArray(value) ? value.join("\n") : (value ?? ""),
      required,
    };
    return (
      <label>
        {text}
        {!required && " (optional)"}
        {Array.isArray(kind) ? (
          <select {...props}>
            <option disabled value="">
              Select…
            </option>
            {kind.map((v) => (
              <option key={v} value={v}>
                {label(v)}
              </option>
            ))}
          </select>
        ) : kind === "area" ? (
          <textarea {...props} maxLength={max} rows={3} />
        ) : (
          <input {...props} maxLength={max} type={kind} />
        )}
      </label>
    );
  }
  function relation(key, index, items, value) {
    return (
      <label>
        {names[index]}
        <select
          required
          name={key}
          defaultValue={value || ""}
          onChange={
            key === "execution_id"
              ? (e) => setExecution(e.target.value)
              : undefined
          }
        >
          <option value="" disabled>
            Select…
          </option>
          {items.map((x) => (
            <option key={x.id} value={x.id}>
              {code(index, x.id)} · {x.title || x.snapshot.title}
            </option>
          ))}
        </select>
      </label>
    );
  }
  function fields() {
    if (action === "delete")
      return (
        <p>
          Delete {code(i, r.id)} · {r.title || r.name}? This action cannot be
          undone.
        </p>
      );
    if (action === "approve" || action === "reject")
      return (
        <p>
          {label(action)} “{r.title}”?{" "}
          {action === "approve"
            ? "This will enable manual execution."
            : "Edit the test case to submit it for review again."}
        </p>
      );
    if (action === "status")
      return field(
        "status",
        "New status",
        transitions[r.status].filter(
          (status) => user.role !== "TESTER" || status !== "CLOSED",
        ),
        "",
      );
    if (action === "generate")
      return (
        <>
          {relation("requirement_id", 1, lists[1], parent?.id)}
          <label>
            Number of test cases
            <input
              name="count"
              type="number"
              defaultValue="3"
              min="1"
              max="5"
              required
            />
          </label>
          <p>
            The configured AI provider will generate up to five drafts. Review
            each before execution.
          </p>
        </>
      );
    if (i === 3)
      return (
        <>
          {relation(
            "test_case_id",
            2,
            lists[2].filter((x) => x.review_status === "APPROVED"),
            parent?.id,
          )}
          {field("result", "Result", ["PASS", "FAIL", "BLOCKED"])}
          {field("actual_result", "Actual result", "area")}
          {field("notes", "Notes", "area", "", false)}
          <p>This execution and its snapshot will be permanent.</p>
        </>
      );
    return (
      <>
        {i === 2 &&
          relation(
            "requirement_id",
            1,
            lists[1],
            r.requirement_id || parent?.id,
          )}
        {i === 4 && relation("execution_id", 3, failed, execution)}
        {field(
          i === 0 ? "name" : "title",
          i === 0 ? "Project name" : "Title",
          "text",
          undefined,
          true,
          200,
        )}
        {field(
          "description",
          "Description",
          "area",
          undefined,
          i === 4,
          i < 2 ? 10000 : 2000,
        )}
        {i === 2 &&
          field("preconditions", "Preconditions", "area", undefined, false)}
        {i >= 2 && (
          <>
            <div key={execution} className="grid gap-4">
              {field(
                i === 2 ? "test_steps" : "steps_to_reproduce",
                i === 2
                  ? "Test steps (one per line)"
                  : "Steps to reproduce (one per line)",
                "area",
                r.test_steps ||
                  r.steps_to_reproduce ||
                  source?.snapshot.test_steps,
                true,
                10019,
              )}
              {field(
                "expected_result",
                "Expected result",
                "area",
                r.expected_result || source?.snapshot.expected_result,
              )}
              {i === 4 &&
                field(
                  "actual_result",
                  "Actual result",
                  "area",
                  r.actual_result || source?.actual_result,
                )}
            </div>
            <div className="grid grid-cols-2 gap-4">
              {field("priority", "Priority", priority, r.priority || "MEDIUM")}
              {i === 2
                ? field(
                    "test_type",
                    "Test type",
                    "text",
                    r.test_type || "Functional",
                    true,
                    200,
                  )
                : field(
                    "severity",
                    "Severity",
                    severity,
                    r.severity || "MEDIUM",
                  )}
            </div>
            {i === 2 && editing && (
              <p>Content changes return the test case to Draft.</p>
            )}
          </>
        )}
      </>
    );
  }
  function submit(e) {
    e.preventDefault();
    if (busy) return;
    const data = Object.fromEntries(new FormData(e.currentTarget));
    for (const [key, value] of Object.entries(data)) {
      data[key] = value.trim();
      if (!data[key] && e.currentTarget.elements.namedItem(key).required)
        return setValidation("Required fields cannot contain only spaces.");
      if (key.endsWith("_id") || key === "count") data[key] = Number(value);
      if (["test_steps", "steps_to_reproduce"].includes(key)) {
        const steps = value
          .split("\n")
          .map((x) => x.trim())
          .filter(Boolean);
        if (steps.length > 20 || steps.some((s) => s.length > 500))
          return setValidation(
            "Enter at most 20 steps of up to 500 characters each.",
          );
        data[key] = steps;
      }
    }
    setValidation("");
    const path = paths[i] + (r.id ? "/" + r.id : "");
    if (action === "generate")
      return save(
        "requirements/" + data.requirement_id + "/generate-test-cases",
        "POST",
        { count: data.count },
      );
    if (action === "status") return save(path + "/status", "PATCH", data);
    if (action === "delete") return save(path, "DELETE");
    if (["approve", "reject"].includes(action))
      return save(path + "/" + action, "POST");
    if (i === 1) data.project_id = project;
    save(path, editing ? "PUT" : "POST", data);
  }
  return (
    <Modal title={title} busy={busy} close={close}>
      <form onSubmit={submit}>
        <fieldset disabled={busy}>{fields()}</fieldset>
        {(validation || error) && <ErrorBox message={validation || error} />}
        <footer>
          <button type="button" disabled={busy} onClick={close}>
            Cancel
          </button>
          <button
            className={action === "delete" ? "danger" : "primary"}
            disabled={busy}
          >
            {busy
              ? "Working…"
              : verbs[action] ||
                (editing
                  ? "Save changes"
                  : i === 3
                    ? "Record execution"
                    : "Create " + names[i].toLowerCase())}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
