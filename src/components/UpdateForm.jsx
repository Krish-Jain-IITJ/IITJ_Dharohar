import { useState } from "react";
import { api } from "./ticketApi";

export const UPDATE_CATEGORIES = [
  ["announcement", "Announcement"],
  ["event", "Event"],
  ["deadline", "Deadline"],
  ["recruitment", "Recruitment"],
  ["result", "Result"],
  ["opportunity", "Opportunity"]
];

// India has no daylight saving, so a fixed +05:30 shift is exact.
const toInput = (iso) =>
  iso ? new Date(new Date(iso).getTime() + 330 * 60000).toISOString().slice(0, 16) : "";

function UpdateForm({ slug, initial, onCancel, onSaved }) {
  const editing = Boolean(initial);
  const [title, setTitle] = useState(initial ? initial.title : "");
  const [summary, setSummary] = useState(initial ? initial.summary : "");
  const [category, setCategory] = useState(initial ? initial.category : "announcement");
  const [audience, setAudience] = useState(initial ? initial.audience : "public");
  const [eventAt, setEventAt] = useState(toInput(initial && initial.event_at));
  const [deadlineAt, setDeadlineAt] = useState(toInput(initial && initial.deadline_at));
  const [venue, setVenue] = useState(initial ? initial.venue : "");
  const [pinned, setPinned] = useState(initial ? initial.pinned : false);
  const [publishNow, setPublishNow] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    const json = {
      title,
      summary,
      category,
      audience,
      venue,
      pinned,
      event_at: eventAt || null,
      deadline_at: deadlineAt || null
    };
    try {
      if (editing) {
        await api(`/clubs/${slug}/updates/${initial.id}/`, { method: "PATCH", json });
      } else {
        json.status = publishNow ? "published" : "draft";
        await api(`/clubs/${slug}/updates/`, { method: "POST", json });
      }
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form className="fc-upd-form" onSubmit={submit}>
      <h4>{editing ? "Edit update" : "Add an update"}</h4>
      {editing && initial.source_subject && (
        <p className="fc-upd-hint">From email: {initial.source_subject}</p>
      )}

      <label>
        Title
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={150} required />
      </label>
      <label>
        Summary
        <textarea value={summary} onChange={(e) => setSummary(e.target.value)} rows={4} maxLength={1000} required />
      </label>

      <div className="fc-upd-row">
        <label>
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {UPDATE_CATEGORIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>
          Who can see it
          <select value={audience} onChange={(e) => setAudience(e.target.value)}>
            <option value="public">Everyone</option>
            <option value="members">Club members only</option>
          </select>
        </label>
      </div>

      <div className="fc-upd-row">
        <label>
          Event date (IST)
          <input type="datetime-local" value={eventAt} onChange={(e) => setEventAt(e.target.value)} />
        </label>
        <label>
          Deadline (IST)
          <input type="datetime-local" value={deadlineAt} onChange={(e) => setDeadlineAt(e.target.value)} />
        </label>
      </div>

      <label>
        Venue
        <input value={venue} onChange={(e) => setVenue(e.target.value)} maxLength={120} />
      </label>

      <div className="fc-upd-row">
        <label className="fc-upd-check">
          <input type="checkbox" checked={pinned} onChange={(e) => setPinned(e.target.checked)} />
          Pin to top
        </label>
        {!editing && (
          <label className="fc-upd-check">
            <input type="checkbox" checked={publishNow} onChange={(e) => setPublishNow(e.target.checked)} />
            Publish now (untick to save as draft)
          </label>
        )}
      </div>

      <p className="fc-upd-hint">It disappears automatically a day after the event or deadline.</p>
      {error && <p className="fc-upd-error">{error}</p>}

      <div className="fc-upd-row">
        <button type="button" className="fc-upd-btn fc-upd-btn--ghost" onClick={onCancel}>Cancel</button>
        <button type="submit" className="fc-upd-btn" disabled={busy}>{busy ? "Saving..." : "Save"}</button>
      </div>
    </form>
  );
}

export default UpdateForm;
