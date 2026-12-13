import { useState } from "react";

// Popup list of club admins. The user ticks min..max of them.
function AdminPicker({ admins, value, min = 0, max = 2, onDone, onCancel }) {
  const [picked, setPicked] = useState(value);

  const toggle = (id) =>
    setPicked((p) => {
      if (p.includes(id)) return p.filter((x) => x !== id);
      if (p.length >= max) return p;
      return [...p, id];
    });

  const ok = picked.length >= min && picked.length <= max;

  return (
    <div className="fb-pop__backdrop" onClick={onCancel}>
      <div className="fb-pop" onClick={(e) => e.stopPropagation()}>
        <h4>Tag club admins</h4>
        <p className="fb-hint">
          Choose {min === max ? min : `${min} to ${max}`} admin{max > 1 ? "s" : ""}.
        </p>
        <ul>
          {admins.map((a) => (
            <li key={a.id}>
              <label>
                <input
                  type="checkbox"
                  checked={picked.includes(a.id)}
                  onChange={() => toggle(a.id)}
                />
                {a.name}
              </label>
            </li>
          ))}
          {admins.length === 0 && <li className="fb-hint">This club has no admins yet.</li>}
        </ul>
        <div className="fb-row">
          <button type="button" className="fb-btn fb-btn--ghost" onClick={onCancel}>
            Cancel
          </button>
          <button type="button" className="fb-btn" disabled={!ok} onClick={() => onDone(picked)}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
}

export default AdminPicker;
