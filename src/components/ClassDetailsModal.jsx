import { useEffect, useState } from "react";
import { MdClose, MdPublic, MdArrowOutward, MdArrowUpward } from "react-icons/md";
import { buildFallbackUpdates } from "../data/classes";
import "./classDetailsModal.css";
import ClubChat from "./ClubChat";
import FeedbackPanel from "./FeedbackPanel";
// Put each society's website here (leave out a class to hide its link)
const WEBSITES = {
  "Robotics Society": "https://www.iitj.ac.in",
  Gymkhana: "https://www.iitj.ac.in",
  RAID: "https://www.iitj.ac.in",
  "Ignus Dharohar": "https://www.iitj.ac.in",
  "Prometeo Dharohar": "https://www.iitj.ac.in",
  "TEDx Dharohar": "https://www.iitj.ac.in",
  "SWC Dharohar": "https://www.iitj.ac.in",
  "DevlUp Labs": "https://www.iitj.ac.in"
};

const SLUGS = {
  "Robotics Society": "robotics",
  "Ignus Dharohar": "ignus",
  "Prometeo Dharohar": "prometeo",
  "TEDx Dharohar": "tedx",
  RAID: "raid",
  "DevlUp Labs": "devlup",
  "SWC Dharohar": "swc",
  Gymkhana: "gymkhana"
};

function ClassDetailsModal({ classItem, onClose }) {
  const [logoError, setLogoError] = useState(false);
  const [question, setQuestion] = useState("");
  const [activeId, setActiveId] = useState(null);
  const [tab, setTab] = useState("updates");

  const slug = SLUGS[classItem.title];
  const logoSrc = (classItem.logo || classItem.avatar || "").trim();
  const showLogo = Boolean(logoSrc) && !logoError;
  const initial = (classItem.title || "?").trim().charAt(0).toUpperCase();
  const website = WEBSITES[classItem.title];

  const updates =
    Array.isArray(classItem.updates) && classItem.updates.length > 0
      ? classItem.updates
      : buildFallbackUpdates(classItem.title);

  useEffect(() => setLogoError(false), [logoSrc]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const handleAsk = (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    // TODO: connect to a chatbot / API here
    setQuestion("");
  };

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true">
      <div className="fc-card" onClick={(e) => e.stopPropagation()}>
        <div className="fc-top">
          <h2 className="fc-title">{classItem.title}</h2>
          <button type="button" className="fc-close" onClick={onClose} aria-label="Close">
            <MdClose size={20} />
          </button>
        </div>

        <div
          className="fc-banner"
          style={
            classItem.banner
              ? {
                  backgroundImage: `url(${classItem.banner})`,
                  backgroundPosition: classItem.bannerPosition || "center"
                }
              : { backgroundColor: classItem.color }
          }
        />

        <div className="fc-grid">
          {/* LEFT: updates */}
          <section className="fc-updates">
            <div className="fc-updates__head">
              <div className="fc-tabs">
                <button
                  type="button"
                  className={tab === "updates" ? "is-on" : ""}
                  onClick={() => setTab("updates")}
                >
                  Latest updates
                </button>
                {slug && (
                  <><button
                    type="button"
                    className={tab === "chat" ? "is-on" : ""}
                    onClick={() => setTab("chat")}
                  >
                    Community chat
                  </button><button
                    type="button"
                    className={tab === "feedback" ? "is-on" : ""}
                    onClick={() => setTab("feedback")}
                  >
                      Feedback
                    </button></>
                )}
              </div>
              {tab === "updates" && <span className="fc-badge">{updates.length} NEW</span>}
            </div>

            {tab === "chat" && slug ? (
  <ClubChat slug={slug} />
) : tab === "feedback" && slug ? (
  <FeedbackPanel slug={slug} />
) : (
  <>
                <ul className="fc-updates__list">
                  {updates.map((u, i) => (
                    <li
                      key={u.id}
                      className={`fc-item ${
                        (activeId ?? updates[0].id) === u.id ? "fc-item--active" : ""
                      }`}
                      onMouseEnter={() => setActiveId(u.id)}
                    >
                      <div className="fc-item__row">
                        <span className="fc-item__tag">
                          {u.category || ["WHAT'S NEW", "COMMUNITY", "GET STARTED"][i % 3]}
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
                    </li>
                  ))}
                </ul>

                <form className="fc-ask" onSubmit={handleAsk}>
                  <input
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder={`Ask a question about ${classItem.title}...`}
                  />
                  <button type="submit" aria-label="Send">
                    <MdArrowUpward size={20} />
                  </button>
                </form>
              </>
            )}
          </section>

          {/* RIGHT: quick links + owner */}
          <aside className="fc-side">
            <p className="fc-side__label">QUICK LINKS</p>
            {website && (
              <a className="fc-link" href={website} target="_blank" rel="noreferrer">
                <MdPublic size={26} />
                <span className="fc-link__text">
                  <strong>Website</strong>
                  <small>Visit official site</small>
                </span>
                <MdArrowOutward size={18} />
              </a>
            )}

            <div className="fc-person">
              <div
                className="fc-person__avatar"
                style={{ backgroundColor: showLogo ? "#fff" : classItem.color }}
              >
                {showLogo ? (
                  <img
                    src={logoSrc}
                    alt={classItem.title}
                    className={classItem.avatarFit === "contain" ? "is-contain" : ""}
                    onError={() => setLogoError(true)}
                  />
                ) : (
                  <span>{initial}</span>
                )}
              </div>
              <strong>{classItem.owner || classItem.title}</strong>
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}

export default ClassDetailsModal;