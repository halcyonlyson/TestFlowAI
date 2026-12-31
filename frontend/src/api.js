const base = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const paths = [
  "projects",
  "requirements",
  "test-cases",
  "executions",
  "bugs",
];

export async function request(path, method = "GET", data) {
  let response;
  try {
    response = await fetch(base + "/" + path, {
      method,
      headers: data ? { "Content-Type": "application/json" } : {},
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
  if (!response.ok)
    throw new Error(
      typeof result?.detail === "string"
        ? result.detail
        : "Request failed (" + response.status + ").",
    );
  if (!result) throw new Error("Unexpected response from the API.");
  return result;
}

export async function loadWorkspace() {
  const lists = await Promise.all(paths.map((path) => request(path)));
  if (!lists.every(Array.isArray)) throw new Error("Unexpected list response.");
  return lists;
}

// The API exposes global lists. Scope each level through its parent.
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
