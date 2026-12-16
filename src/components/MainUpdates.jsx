import { useEffect, useState } from "react";
import { MdClose, MdArrowForward } from "react-icons/md";
import { MAIN_UPDATES } from "../data/mainUpdates";
import "./mainUpdates.css";

// Opens right after login, before the club cards.
function MainUpdates({ onClose }) {
  const [activeId, setActiveId] = useState(MAIN_UPDATES[0].id);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="mu-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Latest updates">
      <div className="mu-card" onClick={(e) => e.stopPropagation()}>
        <div className="mu-top">
          <h2 className="mu-title">IITJ Dharohar: latest updates</h2>
          <button type="button" className="mu-close" onClick={onClose} aria-label="Close">
            <MdClose size={20} />
          </button>
        </div>

        <section className="mu-panel">
          <div className="mu-panel__head">
            <h3>What's new across campus</h3>
            <span className="mu-badge">{MAIN_UPDATES.length} UPDATES</span>
          </div>

          <ul className="mu-list">
            {MAIN_UPDATES.map((u) => (
              <li
                key={u.id}
                className={`mu-item ${activeId === u.id ? "mu-item--active" : ""}`}
                onMouseEnter={() => setActiveId(u.id)}
              >
                <div className="mu-item__row">
                  <span className="mu-item__tag">{u.category}</span>
                  <span className="mu-item__time">{u.date}</span>
                </div>
                <h4 className="mu-item__title">{u.title}</h4>
                <p className="mu-item__text">{u.text}</p>
              </li>
            ))}
          </ul>
        </section>

        <div className="mu-foot">
          <button type="button" className="mu-go" onClick={onClose}>
            Continue to my clubs <MdArrowForward size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}

export default MainUpdates;
