export const STATUSES = [
  ["open", "Open"],
  ["in_review", "In Review"],
  ["in_progress", "In Progress"],
  ["resolved", "Resolved"],
  ["closed", "Closed"],
  ["rejected", "Rejected"],
  ["reopened", "Reopened"]
];
export const PRIORITIES = [
  ["low", "Low"],
  ["medium", "Medium"],
  ["high", "High"],
  ["urgent", "Urgent"]
];
export const CATEGORIES = [
  ["bug", "Bug / problem"],
  ["suggestion", "Suggestion"],
  ["event", "Event issue"],
  ["membership", "Membership"],
  ["other", "Other"]
];

export const label = (list, key) => (list.find(([k]) => k === key) || [key, key])[1];

function getCookie(name) {
  const row = document.cookie.split("; ").find((r) => r.startsWith(name + "="));
  return row ? decodeURIComponent(row.split("=")[1]) : "";
}

function errorText(data, status) {
  if (Array.isArray(data)) return data.join(" ");
  if (data && data.detail) return String(data.detail);
  if (status === 401 || status === 403) return "Please log in (or you do not have access).";
  if (status === 404) return "Not found.";
  return "Something went wrong.";
}

// json -> sent as JSON, form -> sent as FormData (for files)
export async function api(path, { method = "GET", json, form } = {}) {
  const headers = {};
  let body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    body = form;
  }
  if (method !== "GET") headers["X-CSRFToken"] = getCookie("csrftoken");

  const res = await fetch(`/api${path}`, {
    method,
    credentials: "same-origin",
    headers,
    body
  });
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* empty body */
  }
  if (!res.ok) {
    const err = new Error(errorText(data, res.status));
    err.status = res.status;
    throw err;
  }
  return data;
}

export const fmt = (iso) => (iso ? new Date(iso).toLocaleString() : "");
