const base = (
  import.meta.env.VITE_API_BASE_URL ||
  `${location.protocol}//${location.hostname}:8000`
).replace(/\/+$/, "");

export const paths = [
  "projects",
  "requirements",
  "test-cases",
  "executions",
  "bugs",
];

let csrf = "";
export function setCsrf(token) {
  csrf = token;
}

export const apiBase = base;

export async function uploadEvidence(bugId, file, token = csrf) {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(base + `/bugs/${bugId}/evidence`, {
    method: "POST", credentials: "include", headers: { "X-CSRF-Token": token },
    body: form, signal: AbortSignal.timeout(75000),
  });
  const result = await response.json().catch(() => null);
  if (!response.ok) throw new Error(result?.detail || `Upload failed (${response.status}).`);
  return result;
}

export async function fetchEvidence(bugId, evidenceId) {
  const response = await fetch(base + `/bugs/${bugId}/evidence/${evidenceId}`, {
    credentials: "include", signal: AbortSignal.timeout(75000),
  });
  if (!response.ok) throw new Error(`Evidence download failed (${response.status}).`);
  return URL.createObjectURL(await response.blob());
}

export async function request(path, method = "GET", data, token = csrf) {
  let response;
  try {
    response = await fetch(base + "/" + path, {
      method,
      credentials: "include",
      headers: {
        ...(data ? { "Content-Type": "application/json" } : {}),
        ...(method !== "GET" ? { "X-CSRF-Token": token } : {}),
      },
      body: data ? JSON.stringify(data) : undefined,
      signal: AbortSignal.timeout(75000),
    });
  } catch (e) {
    throw new Error(
      e.name === "TimeoutError"
        ? "Request timed out. Refresh before retrying."
        : "Cannot reach the API. Check your connection and backend server.",
    );
  }
  if (response.status === 204) return;
  if (response.ok && path.endsWith(".csv")) {
    if (!response.headers.get("content-type")?.startsWith("text/csv"))
      throw new Error("Expected a CSV file.");
    return response.blob();
  }
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    if (
      response.status === 401 &&
      !["auth/login", "auth/me"].includes(path) &&
      token === csrf
    )
      window.dispatchEvent(new Event("session-ended"));
    const error = new Error(
      typeof result?.detail === "string"
        ? result.detail
        : "Request failed (" + response.status + ").",
    );
    error.status = response.status;
    throw error;
  }
  if (!result) throw new Error("Unexpected response from the API.");
  return result;
}

export async function loadWorkspace() {
  const lists = await Promise.all(paths.map((path) => request(path)));
  if (!lists.every(Array.isArray)) throw new Error("Unexpected list response.");
  return lists;
}

// Narrow the authorized lists to the selected project.
export function scope(lists, project) {
  const result = [lists[0]];
  const keys = [
    "",
    "project_id",
    "requirement_id",
    "test_case_id",
    "execution_id",
  ];
  let ids = new Set([project]);
  for (let i = 1; i < lists.length; i++) {
    const rows = lists[i].filter((row) => ids.has(row[keys[i]]));
    result.push(rows);
    ids = new Set(rows.map((row) => row.id));
  }
  return result;
}
