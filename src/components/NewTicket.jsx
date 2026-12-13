import { useState } from "react";
import { api, CATEGORIES, PRIORITIES } from "./ticketApi";
import AdminPicker from "./AdminPicker";

function NewTicket({ slug, admins, onCancel, onCreated }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("other");
  const [priority, setPriority] = useState("medium");
  const [files, setFiles] = useState([]);
  const [tagged, setTagged] = useState([]);
  const [picking, setPicking] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const needAdmins = admins.length > 0;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (needAdmins && tagged.length < 1) {
      setError("Tag at least one admin.");
      return;
    }
    const form = new FormData();
    form.append("title", title);
    form.append("description", description);
    form.append("category", category);
    form.append("priority", priority);
    tagged.forEach((id) => form.append("assignees", id));
    files.forEach((f) => form.append("files", f));
    setBusy(true);
    try {
      const res = await api(`/clubs/${slug}/tickets/`, { method: "POST", form });
      onCreated(res.id);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form className="fb-form" onSubmit={submit}>
      <h3>Raise a feedback ticket</h3>
      <p className="fb-hint">Only you and this club's admins can see it.</p>

      <label>
        Title
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={150} required />
      </label>

      <label>
        Description
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={5}
          maxLength={4000}
          required
        />
      </label>

      <div className="fb-row">
        <label>
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </select>
        </label>
        <label>
          Priority
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            {PRIORITIES.map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </select>
        </label>
      </div>

      <label>
        Attachments (max 5 files, 10 MB each)
        <input
          type="file"
          multiple
          onChange={(e) => setFiles(Array.from(e.target.files).slice(0, 5))}
        />
      </label>

      <div className="fb-tagged">
        <button type="button" className="fb-btn fb-btn--ghost" onClick={() => setPicking(true)}>
          Tag admins {needAdmins ? "(1-2 required)" : ""}
        </button>
        {tagged.map((id) => (
          <span key={id} className="fb-chip">
            {(admins.find((a) => a.id === id) || {}).name}
          </span>
        ))}
      </div>

      {error && <p className="fb-error">{error}</p>}

      <div className="fb-row">
        <button type="button" className="fb-btn fb-btn--ghost" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit" className="fb-btn" disabled={busy}>
          {busy ? "Sending..." : "Submit ticket"}
        </button>
      </div>

      {picking && (
        <AdminPicker
          admins={admins}
          value={tagged}
          min={needAdmins ? 1 : 0}
          max={2}
          onCancel={() => setPicking(false)}
          onDone={(ids) => {
            setTagged(ids);
            setPicking(false);
          }}
        />
      )}
    </form>
  );
}

export default NewTicket;
