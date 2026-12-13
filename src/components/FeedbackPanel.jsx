import { useCallback, useEffect, useState } from "react";
import { api, fmt, label, STATUSES, PRIORITIES, CATEGORIES } from "./ticketApi";
import NewTicket from "./NewTicket";
import TicketDetail from "./TicketDetail";
import "./feedback.css";

const EMPTY = { q: "", status: "", category: "", priority: "", assignee: "", tag: "", from: "", to: "", overdue: "" };

function FeedbackPanel({ slug }) {
  const [view, setView] = useState("list"); // "list" | "new" | ticket id (number)
  const [tickets, setTickets] = useState([]);
  const [isAdmin, setIsAdmin] = useState(false);
  const [stats, setStats] = useState(null);
  const [admins, setAdmins] = useState([]);
  const [filters, setFilters] = useState(EMPTY);
  const [selected, setSelected] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/csrf/", { credentials: "same-origin" }).catch(() => {});
    api(`/clubs/${slug}/admins/`).then(setAdmins).catch(() => {});
  }, [slug]);

  const load = useCallback(async () => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => v && params.set(k, v));
    try {
      const res = await api(`/clubs/${slug}/tickets/?${params}`);
      setTickets(res.results);
      setIsAdmin(res.is_admin);
      setError("");
      if (res.is_admin) setStats(await api(`/clubs/${slug}/tickets/stats/`));
    } catch (e) {
      setError(e.status === 401 || e.status === 403 ? "Log in to use feedback." : e.message);
    }
  }, [slug, filters]);

  useEffect(() => {
    if (view !== "list") return undefined;
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, [load, view]);

  const setF = (key) => (e) => setFilters((f) => ({ ...f, [key]: e.target.value }));
  const toggle = (id) =>
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  const bulk = async (e) => {
    const [action, value] = e.target.value.split(":");
    e.target.value = "";
    if (!action || selected.length === 0) return;
    try {
      await api(`/clubs/${slug}/tickets/bulk/`, {
        method: "POST",
        json: { ids: selected, action, value: action === "assign" ? [Number(value)] : value }
      });
      setSelected([]);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (view === "new") {
    return (
      <div className="fb-panel">
        <NewTicket
          slug={slug}
          admins={admins}
          onCancel={() => setView("list")}
          onCreated={(id) => setView(id)}
        />
      </div>
    );
  }

  if (typeof view === "number") {
    return <TicketDetail slug={slug} id={view} admins={admins} onBack={() => setView("list")} />;
  }

  return (
    <div className="fb-panel">
      <div className="fb-row fb-row--between">
        <strong>{isAdmin ? "Feedback dashboard" : "My feedback tickets"}</strong>
        <button type="button" className="fb-btn" onClick={() => setView("new")}>
          + New ticket
        </button>
      </div>

      {error && <p className="fb-error">{error}</p>}

      {isAdmin && stats && (
        <div className="fb-stats">
          <div><b>{stats.open}</b><span>Open</span></div>
          <div><b>{stats.resolved}</b><span>Resolved</span></div>
          <div className={stats.overdue ? "is-bad" : ""}><b>{stats.overdue}</b><span>Overdue</span></div>
          <div><b>{stats.total}</b><span>Total</span></div>
        </div>
      )}

      <div className="fb-filters">
        <input placeholder="Search..." value={filters.q} onChange={setF("q")} />
        <select value={filters.status} onChange={setF("status")}>
          <option value="">Any status</option>
          {STATUSES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select value={filters.category} onChange={setF("category")}>
          <option value="">Any category</option>
          {CATEGORIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select value={filters.priority} onChange={setF("priority")}>
          <option value="">Any priority</option>
          {PRIORITIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        {isAdmin && (
          <>
            <select value={filters.assignee} onChange={setF("assignee")}>
              <option value="">Any assignee</option>
              <option value="none">Unassigned</option>
              {admins.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            <select value={filters.tag} onChange={setF("tag")}>
              <option value="">Any tag</option>
              {(stats ? stats.tags : []).map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <label className="fb-check">
              <input
                type="checkbox"
                checked={filters.overdue === "1"}
                onChange={(e) => setFilters((f) => ({ ...f, overdue: e.target.checked ? "1" : "" }))}
              />
              Overdue only
            </label>
          </>
        )}
        <input type="date" value={filters.from} onChange={setF("from")} title="From date" />
        <input type="date" value={filters.to} onChange={setF("to")} title="To date" />
        <button type="button" className="fb-btn fb-btn--ghost" onClick={() => setFilters(EMPTY)}>
          Clear
        </button>
      </div>

      {isAdmin && selected.length > 0 && (
        <div className="fb-bulk">
          <span>{selected.length} selected</span>
          <select defaultValue="" onChange={bulk}>
            <option value="">Bulk action...</option>
            <optgroup label="Assign to">
              {admins.map((a) => <option key={a.id} value={`assign:${a.id}`}>{a.name}</option>)}
            </optgroup>
            <optgroup label="Set priority">
              {PRIORITIES.map(([k, v]) => <option key={k} value={`priority:${k}`}>{v}</option>)}
            </optgroup>
            <optgroup label="Set status">
              {STATUSES.map(([k, v]) => <option key={k} value={`status:${k}`}>{v}</option>)}
            </optgroup>
            <option value="close:">Close tickets</option>
          </select>
        </div>
      )}

      <ul className="fb-list">
        {tickets.map((t) => (
          <li key={t.id} className={t.overdue ? "is-overdue" : ""}>
            {isAdmin && (
              <input
                type="checkbox"
                checked={selected.includes(t.id)}
                onChange={() => toggle(t.id)}
                aria-label={`Select ticket ${t.id}`}
              />
            )}
            <button type="button" className="fb-list__main" onClick={() => setView(t.id)}>
              <span className="fb-list__top">
                <b>#{t.id} {t.title}</b>
                <span className={`fb-status fb-status--${t.status}`}>{label(STATUSES, t.status)}</span>
              </span>
              <span className="fb-hint">
                {label(CATEGORIES, t.category)} -{" "}
                <span className={`fb-pri fb-pri--${t.priority}`}>{label(PRIORITIES, t.priority)}</span>
                {isAdmin && <> - by {t.creator}</>}
                {t.assignees.length > 0 && <> - {t.assignees.map((a) => a.name).join(", ")}</>}
                {" - "}{fmt(t.updated_at)}
                {t.overdue && <span className="fb-overdue"> OVERDUE</span>}
              </span>
              {t.tags.length > 0 && (
                <span className="fb-tags">{t.tags.map((x) => <i key={x}>{x}</i>)}</span>
              )}
            </button>
          </li>
        ))}
        {tickets.length === 0 && !error && <li className="fb-hint">No tickets found.</li>}
      </ul>
    </div>
  );
}

export default FeedbackPanel;
