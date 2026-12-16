import { useCallback, useEffect, useState } from "react";
import { MdClose, MdTravelExplore, MdImageNotSupported } from "react-icons/md";
import { api } from "./ticketApi";
import "./foundx.css";

const dateLabel = (iso) =>
  iso
    ? new Date(iso).toLocaleDateString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "numeric",
        month: "short",
        year: "numeric"
      })
    : "";

const ACTION = { found: "This is mine", lost: "I found this" };
const WHO = { claim: "says it's theirs", found: "says they found it" };

function Card({ item, me, reload }) {
  const [more, setMore] = useState(false);
  const [imgBad, setImgBad] = useState(false);
  const [open, setOpen] = useState(false); // responses list
  const [form, setForm] = useState(false); // respond form
  const [rows, setRows] = useState(null);
  const [note, setNote] = useState("");
  const [err, setErr] = useState("");

  const loadRows = useCallback(async () => {
    try {
      const res = await api(`/foundx/items/${item.id}/claims/`);
      setRows(res.results);
    } catch (e) {
      setErr(e.message);
    }
  }, [item.id]);

  useEffect(() => {
    if (open) loadRows();
  }, [open, loadRows]);

  const send = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      await api(`/foundx/items/${item.id}/claims/`, { method: "POST", json: { note } });
      setForm(false);
      setNote("");
      setOpen(true);
      await loadRows();
      reload();
    } catch (ex) {
      setErr(ex.message);
    }
  };

  const withdraw = async () => {
    try {
      await api(`/foundx/items/${item.id}/claims/`, { method: "DELETE" });
      await loadRows();
      reload();
    } catch (ex) {
      setErr(ex.message);
    }
  };

  const setStatus = async (status) => {
    try {
      await api(`/foundx/items/${item.id}/`, { method: "PATCH", json: { status } });
      reload();
    } catch (ex) {
      setErr(ex.message);
    }
  };

  const returned = item.status === "returned";
  const long = (item.description || "").length > 140;

  return (
    <article className={`fx-card ${returned ? "fx-card--done" : ""}`}>
      <div className="fx-photo">
        {item.image_url && !imgBad ? (
          <img src={item.image_url} alt={item.title} loading="lazy" onError={() => setImgBad(true)} />
        ) : (
          <div className="fx-photo__none">
            <MdImageNotSupported size={34} />
            <span>No photo</span>
          </div>
        )}
        <span className={`fx-kind fx-kind--${item.kind}`}>{item.kind === "lost" ? "LOST" : "FOUND"}</span>
        {returned && <span className="fx-returned">RETURNED</span>}
      </div>

      <div className="fx-body">
        <span className="fx-date">{dateLabel(item.date)}</span>
        <h4 className="fx-title">{item.title}</h4>
        {item.description && (
          <p className={`fx-desc ${more ? "" : "fx-desc--clamp"}`}>{item.description}</p>
        )}
        {long && (
          <button type="button" className="fx-link" onClick={() => setMore(!more)}>
            {more ? "Show less" : "Read more"}
          </button>
        )}

        <div className="fx-actions">
          {!returned &&
            (me.authenticated ? (
              !item.my_claim && (
                <button type="button" className="fx-btn fx-btn--main" onClick={() => setForm(!form)}>
                  {ACTION[item.kind]}
                </button>
              )
            ) : (
              <a className="fx-btn fx-btn--main" href="/admin/login/?next=/">
                Log in to respond
              </a>
            ))}
          <button type="button" className="fx-btn" onClick={() => setOpen(!open)}>
            {item.claim_count} {item.claim_count === 1 ? "response" : "responses"}
          </button>
          {me.staff && (
            <button type="button" className="fx-btn" onClick={() => setStatus(returned ? "open" : "returned")}>
              {returned ? "Reopen" : "Mark returned"}
            </button>
          )}
        </div>

        {form && (
          <form className="fx-form" onSubmit={send}>
            <input
              value={note}
              maxLength={200}
              onChange={(e) => setNote(e.target.value)}
              placeholder={
                item.kind === "found"
                  ? "Proof it's yours (colour, marks, what's inside)..."
                  : "Where is it now? How can they reach you?"
              }
            />
            <button type="submit" className="fx-btn fx-btn--main">Send</button>
          </form>
        )}

        {err && <p className="fx-err">{err}</p>}

        {open && (
          <ul className="fx-claims">
            {rows === null && <li>Loading...</li>}
            {rows && rows.length === 0 && <li>No one has responded yet.</li>}
            {rows &&
              rows.map((c) => (
                <li key={c.id}>
                  <strong>{c.name}</strong> {WHO[c.kind]}
                  <span className="fx-claims__date"> · {dateLabel(c.created_at)}</span>
                  {c.note && <div className="fx-claims__note">"{c.note}"</div>}
                  {c.mine && (
                    <button type="button" className="fx-link" onClick={withdraw}>
                      Withdraw
                    </button>
                  )}
                </li>
              ))}
          </ul>
        )}
      </div>
    </article>
  );
}

function FoundX({ onClose }) {
  const [data, setData] = useState(null);
  const [me, setMe] = useState({ authenticated: false, staff: false });
  const [filter, setFilter] = useState("all"); // all | found | lost
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    try {
      setData(await api("/foundx/items/?days=60"));
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    fetch("/api/csrf/", { credentials: "same-origin" }).catch(() => {});
    api("/me/").then((m) => setMe({ authenticated: m.authenticated, staff: Boolean(m.staff) })).catch(() => {});
    reload();
  }, [reload]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const all = data ? data.results : [];
  const shown = all.filter((i) => filter === "all" || i.kind === filter);

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="FoundX">
      <div className="fc-card fx-wrap" onClick={(e) => e.stopPropagation()}>
        <div className="fc-top">
          <h2 className="fc-title fx-heading">
            <MdTravelExplore size={26} /> FoundX
          </h2>
          <button type="button" className="fc-close" onClick={onClose} aria-label="Close">
            <MdClose size={20} />
          </button>
        </div>

        <section className="fc-updates fx-panel">
          <div className="fc-updates__head">
            <div className="fc-tabs">
              {[
                ["all", "All"],
                ["found", "Found"],
                ["lost", "Lost"]
              ].map(([k, label]) => (
                <button key={k} type="button" className={filter === k ? "is-on" : ""} onClick={() => setFilter(k)}>
                  {label}
                </button>
              ))}
            </div>
            <span className="fc-badge">{shown.length} ITEMS · LAST 60 DAYS</span>
          </div>

          {error && <p className="fx-err">{error}</p>}

          <div className="fx-scroll">
            {data && shown.length === 0 && !error && (
              <p className="fx-empty">Nothing listed yet. Items appear here when lost_found@iitj.ac.in posts them.</p>
            )}
            <div className="fx-grid">
              {shown.map((i) => (
                <Card key={i.id} item={i} me={me} reload={reload} />
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default FoundX;
