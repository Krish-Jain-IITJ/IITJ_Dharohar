import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./ticketApi";
import UpdateForm from "./UpdateForm";
import "./updatesPanel.css";

const CATEGORY = {
  event: "EVENT",
  deadline: "DEADLINE",
  recruitment: "RECRUITMENT",
  announcement: "ANNOUNCEMENT",
  result: "RESULT",
  opportunity: "OPPORTUNITY"
};

// "16 Dec 2026" - the date the email was sent
const dateLabel = (iso) =>
  iso
    ? new Date(iso).toLocaleDateString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "numeric",
        month: "short",
        year: "numeric"
      })
    : "";

const when = (iso) =>
  new Date(iso).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit"
  });

function readSeen(key) {
  try {
    return Number(localStorage.getItem(key)) || 0;
  } catch {
    return 0;
  }
}

function UpdatesPanel({ slug, fallback, onNewCount }) {
  const [view, setView] = useState("published"); // published | draft | rejected
  const [data, setData] = useState(null);
  const [editing, setEditing] = useState(null); // null | "new" | an update
  const [error, setError] = useState("");
  const [activeId, setActiveId] = useState(null);
  const counted = useRef(false);
  const seenKey = `fc-seen-${slug}`;
  const seenAtOpen = useRef(readSeen(seenKey)); // read once, before any cleanup runs

  const load = useCallback(async () => {
    try {
      // published = everything from the last 30 days, newest first (at least one, however old)
      const q = view === "published" ? "status=published&days=30&keep_latest=1" : `status=${view}`;
      const res = await api(`/clubs/${slug}/updates/?${q}`);
      setData(res);
      setError("");
      if (view === "published" && !counted.current) {
        counted.current = true;
        const fresh = res.results.filter(
          (u) => Date.parse(u.published_at) > seenAtOpen.current
        ).length;
        onNewCount(res.results.length ? fresh : null);
      }
    } catch (e) {
      setError(e.message);
    }
  }, [slug, view, onNewCount]);

  useEffect(() => {
    fetch("/api/csrf/", { credentials: "same-origin" }).catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // remember when the visitor last looked, for the NEW badge
  useEffect(
    () => () => {
      try {
        localStorage.setItem(seenKey, String(Date.now()));
      } catch {
        /* storage blocked */
      }
    },
    [seenKey]
  );

  const act = async (u, changes) => {
    try {
      await api(`/clubs/${slug}/updates/${u.id}/`, { method: "PATCH", json: changes });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const remove = async (u) => {
    if (!window.confirm(`Delete "${u.title}"?`)) return;
    try {
      await api(`/clubs/${slug}/updates/${u.id}/`, { method: "DELETE" });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const isAdmin = Boolean(data && data.is_admin);

  if (editing) {
    return (
      <UpdateForm
        slug={slug}
        initial={editing === "new" ? null : editing}
        onCancel={() => setEditing(null)}
        onSaved={() => {
          setEditing(null);
          load();
        }}
      />
    );
  }

  const real = data ? data.results : [];
  const useFallback = view === "published" && data && real.length === 0 && !isAdmin;

  const items = useFallback
    ? fallback.map((f) => ({ ...f, fake: true }))
    : real.map((u) => ({
        id: u.id,
        category: CATEGORY[u.category],
        time: dateLabel(u.date || u.published_at || u.created_at),
        title: u.title,
        text: u.summary,
        raw: u
      }));

  return (
    <>
      {isAdmin && (
        <div className="fc-upd-bar">
          {[
            ["published", "Published"],
            ["draft", `Review (${data.draft_count})`],
            ["rejected", "Rejected"]
          ].map(([k, label]) => (
            <button key={k} type="button" className={view === k ? "is-on" : ""} onClick={() => setView(k)}>
              {label}
            </button>
          ))}
          <button type="button" className="fc-upd-add" onClick={() => setEditing("new")}>
            + Add update
          </button>
        </div>
      )}

      {error && <p className="fc-upd-error">{error}</p>}

      <ul className="fc-updates__list">
        {items.map((u, i) => {
          const r = u.raw;
          return (
            <li
              key={u.id}
              className={`fc-item ${(activeId ?? items[0].id) === u.id ? "fc-item--active" : ""}`}
              onMouseEnter={() => setActiveId(u.id)}
            >
              <div className="fc-item__row">
                <span className="fc-item__tag">
                  {u.category || ["WHAT'S NEW", "COMMUNITY", "GET STARTED"][i % 3]}
                  {r && r.pinned ? " - PINNED" : ""}
                  {r && r.audience === "members" ? " - MEMBERS" : ""}
                </span>
                <span className="fc-item__time">{u.time}</span>
              </div>
              {u.title ? (
                <>
                  <h4 className="fc-item__title">{u.title}</h4>
                  <p className="fc-item__text">{u.text}</p>
                </>
              ) : (
                <h4 className="fc-item__title">{u.text}</h4>
              )}

              {r && (r.event_at || r.deadline_at || r.venue) && (
                <p className="fc-upd-meta">
                  {r.event_at && <span>Event: {when(r.event_at)}</span>}
                  {r.deadline_at && <span>Deadline: {when(r.deadline_at)}</span>}
                  {r.venue && <span>Venue: {r.venue}</span>}
                </p>
              )}
              {r && r.source_subject && isAdmin && (
                <p className="fc-upd-meta"><span>From email: {r.source_subject}</span></p>
              )}

              {r && isAdmin && (
                <div className="fc-upd-actions">
                  {r.status !== "published" && (
                    <button type="button" onClick={() => act(r, { status: "published" })}>Publish</button>
                  )}
                  {r.status === "draft" && (
                    <button type="button" onClick={() => act(r, { status: "rejected" })}>Reject</button>
                  )}
                  {r.status === "published" && (
                    <button type="button" onClick={() => act(r, { status: "draft" })}>Unpublish</button>
                  )}
                  <button type="button" onClick={() => act(r, { pinned: !r.pinned })}>
                    {r.pinned ? "Unpin" : "Pin"}
                  </button>
                  <button type="button" onClick={() => setEditing(r)}>Edit</button>
                  <button type="button" onClick={() => remove(r)}>Delete</button>
                </div>
              )}
            </li>
          );
        })}
        {!useFallback && items.length === 0 && !error && (
          <li className="fc-item">
            <h4 className="fc-item__title">
              {view === "draft" ? "Nothing waiting for review." : "No updates here yet."}
            </h4>
          </li>
        )}
      </ul>
    </>
  );
}

export default UpdatesPanel;
