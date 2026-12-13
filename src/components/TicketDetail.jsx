import { useCallback, useEffect, useState } from "react";
import { api, fmt, label, STATUSES, PRIORITIES, CATEGORIES } from "./ticketApi";
import AdminPicker from "./AdminPicker";

function Files({ items }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="fb-files">
      {items.map((a) =>
        a.is_image ? (
          <a key={a.id} href={a.url} target="_blank" rel="noreferrer">
            <img src={a.url} alt={a.name} />
          </a>
        ) : (
          <a key={a.id} className="fb-file" href={a.url}>
            {a.name}
          </a>
        )
      )}
    </div>
  );
}

function TicketDetail({ slug, id, admins, onBack }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [body, setBody] = useState("");
  const [files, setFiles] = useState([]);
  const [fileKey, setFileKey] = useState(0);
  const [canned, setCanned] = useState([]);
  const [picking, setPicking] = useState(false);
  const [tagText, setTagText] = useState("");
  const [busy, setBusy] = useState(false);

  const base = `/clubs/${slug}/tickets/${id}/`;

  const load = useCallback(async () => {
    try {
      setData(await api(base));
    } catch (e) {
      setError(e.message);
    }
  }, [base]);

  useEffect(() => {
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [load]);

  const isAdmin = data && data.is_admin;

  useEffect(() => {
    if (!isAdmin) return;
    api(`/clubs/${slug}/tickets/canned/`).then(setCanned).catch(() => {});
  }, [isAdmin, slug]);

  const patch = async (changes) => {
    setError("");
    try {
      setData(await api(base, { method: "PATCH", json: changes }));
    } catch (e) {
      setError(e.message);
    }
  };

  const reply = async (e) => {
    e.preventDefault();
    if (!body.trim() && files.length === 0) return;
    const form = new FormData();
    form.append("body", body);
    files.forEach((f) => form.append("files", f));
    setBusy(true);
    setError("");
    try {
      await api(`${base}reply/`, { method: "POST", form });
      setBody("");
      setFiles([]);
      setFileKey((k) => k + 1);
      await load();
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  };

  const saveCanned = async () => {
    const title = window.prompt("Name for this saved reply?");
    if (!title || !body.trim()) return;
    try {
      await api(`/clubs/${slug}/tickets/canned/`, { method: "POST", json: { title, body } });
      setCanned(await api(`/clubs/${slug}/tickets/canned/`));
    } catch (err) {
      setError(err.message);
    }
  };

  const removeCanned = async (cid) => {
    await api(`/clubs/${slug}/tickets/canned/${cid}/`, { method: "DELETE" });
    setCanned((c) => c.filter((x) => x.id !== cid));
  };

  if (!data) {
    return (
      <div className="fb-panel">
        <button type="button" className="fb-btn fb-btn--ghost" onClick={onBack}>Back</button>
        <p className="fb-hint">{error || "Loading..."}</p>
      </div>
    );
  }

  const t = data.ticket;
  const closedForMember = !isAdmin && (t.status === "closed" || t.status === "rejected");

  return (
    <div className="fb-panel">
      <div className="fb-row fb-row--between">
        <button type="button" className="fb-btn fb-btn--ghost" onClick={onBack}>Back</button>
        <span className={`fb-status fb-status--${t.status}`}>{label(STATUSES, t.status)}</span>
      </div>

      <h3 className="fb-title">#{t.id} {t.title}</h3>
      <p className="fb-hint">
        By {t.creator} - {fmt(t.created_at)} - {label(CATEGORIES, t.category)} -{" "}
        <span className={`fb-pri fb-pri--${t.priority}`}>{label(PRIORITIES, t.priority)}</span>
        {t.overdue && <span className="fb-overdue"> OVERDUE</span>}
      </p>
      <p className="fb-hint">
        Assigned: {t.assignees.length ? t.assignees.map((a) => a.name).join(", ") : "nobody yet"}
        {t.tags.length > 0 && <> - Tags: {t.tags.join(", ")}</>}
      </p>

      {isAdmin && (
        <div className="fb-admin">
          <label>
            Status
            <select value={t.status} onChange={(e) => patch({ status: e.target.value })}>
              {STATUSES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label>
            Priority
            <select value={t.priority} onChange={(e) => patch({ priority: e.target.value })}>
              {PRIORITIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label>
            Category
            <select value={t.category} onChange={(e) => patch({ category: e.target.value })}>
              {CATEGORIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <button type="button" className="fb-btn fb-btn--ghost" onClick={() => setPicking(true)}>
            Assign
          </button>
          <form
            className="fb-inline"
            onSubmit={(e) => {
              e.preventDefault();
              if (!tagText.trim()) return;
              patch({ tags: [...t.tags, tagText.trim()] });
              setTagText("");
            }}
          >
            <input value={tagText} onChange={(e) => setTagText(e.target.value)} placeholder="add tag" />
          </form>
          {t.tags.length > 0 && (
            <button
              type="button"
              className="fb-btn fb-btn--ghost"
              onClick={() => patch({ tags: [] })}
            >
              Clear tags
            </button>
          )}
        </div>
      )}

      {!isAdmin && (t.status === "resolved" || t.status === "closed") && (
        <div className="fb-row">
          <button type="button" className="fb-btn" onClick={() => patch({ status: "reopened" })}>
            Reopen
          </button>
          {t.status === "resolved" && (
            <button type="button" className="fb-btn fb-btn--ghost" onClick={() => patch({ status: "closed" })}>
              Close ticket
            </button>
          )}
        </div>
      )}

      <div className="fb-thread">
        <div className="fb-msg fb-msg--first">
          <strong>{t.creator}</strong> <span>{fmt(t.created_at)}</span>
          <p>{t.description}</p>
          <Files items={t.attachments} />
        </div>
        {t.messages.map((m) =>
          m.kind === "event" ? (
            <div key={m.id} className="fb-event">{m.body} - {m.author}, {fmt(m.created_at)}</div>
          ) : (
            <div key={m.id} className={`fb-msg ${m.author_is_admin ? "fb-msg--admin" : ""}`}>
              <strong>{m.author}</strong>
              {m.author_is_admin && <em className="fb-badge">Admin</em>}
              <span>{fmt(m.created_at)}</span>
              {m.body && <p>{m.body}</p>}
              <Files items={m.attachments} />
            </div>
          )
        )}
      </div>

      {error && <p className="fb-error">{error}</p>}

      {closedForMember ? (
        <p className="fb-hint">This ticket is {t.status}. Reopen it to reply.</p>
      ) : (
        <form className="fb-reply" onSubmit={reply}>
          {isAdmin && (
            <div className="fb-row">
              <select
                value=""
                onChange={(e) => {
                  const c = canned.find((x) => String(x.id) === e.target.value);
                  if (c) setBody((b) => (b ? b + "\n" : "") + c.body);
                }}
              >
                <option value="">Saved replies...</option>
                {canned.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
              </select>
              <button type="button" className="fb-btn fb-btn--ghost" onClick={saveCanned}>
                Save text as reply
              </button>
            </div>
          )}
          {isAdmin && canned.length > 0 && (
            <div className="fb-canned">
              {canned.map((c) => (
                <span key={c.id} className="fb-chip">
                  {c.title}
                  <button type="button" onClick={() => removeCanned(c.id)} aria-label="Delete saved reply">x</button>
                </span>
              ))}
            </div>
          )}
          <textarea
            rows={3}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Write a reply..."
            maxLength={4000}
          />
          <div className="fb-row">
            <input
              key={fileKey}
              type="file"
              multiple
              onChange={(e) => setFiles(Array.from(e.target.files).slice(0, 5))}
            />
            <button type="submit" className="fb-btn" disabled={busy}>Send</button>
          </div>
        </form>
      )}

      {picking && (
        <AdminPicker
          admins={admins}
          value={t.assignees.map((a) => a.id)}
          min={0}
          max={5}
          onCancel={() => setPicking(false)}
          onDone={(ids) => {
            setPicking(false);
            patch({ assignees: ids });
          }}
        />
      )}
    </div>
  );
}

export default TicketDetail;
